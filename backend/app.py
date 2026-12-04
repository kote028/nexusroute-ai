import asyncio
import hashlib
import hmac
import json
import os
import tempfile
import time
import uuid
from typing import Literal
from dataclasses import asdict
from fastapi import FastAPI,Header,HTTPException,Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from .limits import BodyLimit
from .reliability import Executor, Operation, CircuitBreaker
from .ledger import Ledger,BudgetError,Conflict
from .providers import MODELS,MockProvider,route
from .compute import Candidate,adaptive_sample

class Message(BaseModel):
    role: Literal['system','user','assistant']
    content: str=Field(max_length=16000)
class Completion(BaseModel):
    messages: list[Message]=Field(min_length=1,max_length=32)
    model: Literal['auto','mock-small','mock-strong']='auto'
    routing_mode: Literal['balanced','minimum_cost','maximum_quality']='balanced'
    max_tokens: int=Field(default=256,ge=1,le=2048)
    budget_microusd: int=Field(default=10000,ge=0,le=1000000)
    stream: bool=False
    compute_mode: Literal['single','adaptive']='single'
    candidate_budget_microusd: int=Field(default=0,ge=0,le=100000)
    max_candidates: int=Field(default=3,ge=1,le=8)
    response_format: dict | None = None

def create_app(db_path=None,keys=None):
    app=FastAPI(title='NexusRoute AI',version='0.1.0')
    app.add_middleware(BodyLimit)
    ledger=Ledger(db_path or os.getenv('NEXUS_DB','nexusroute.sqlite3'))
    # Production requires explicit key configuration. Demo is offline-only.
    keys=keys if keys is not None else json.loads(os.getenv('NEXUS_API_KEYS','{"demo-key":"demo"}'))
    hashes={hashlib.sha256(k.encode()).hexdigest():v for k,v in keys.items()}
    for tenant in hashes.values(): ledger.provision(tenant)
    app.state.ledger=ledger
    breaker=CircuitBreaker()
    executor=Executor(max_calls=2,deadline_seconds=5)
    async def auth(authorization: str=Header(default='')):
        if not authorization.startswith('Bearer '): raise HTTPException(401,'Bearer authentication required')
        candidate=hashlib.sha256(authorization.removeprefix('Bearer ').encode()).hexdigest()
        for digest,tenant in hashes.items():
            if hmac.compare_digest(candidate,digest): return tenant
        raise HTTPException(401,'Invalid API key')
    @app.get('/health')
    async def health(): return {'status':'ok','mode':'offline-mock'}
    @app.get('/ready')
    async def ready():
        try:
            with ledger.connect() as db: db.execute('SELECT 1 FROM accounts LIMIT 1')
        except Exception: raise HTTPException(503,'Accounting unavailable')
        return {'status':'ready'}
    @app.get('/v1/models')
    async def models(tenant=Depends(auth)): return {'object':'list','data':[asdict(m) for m in MODELS.values()]}
    @app.get('/api/budget')
    async def budget(tenant=Depends(auth)): return ledger.summary(tenant)
    @app.get('/api/overview')
    async def overview(tenant=Depends(auth)):
        return {**ledger.summary(tenant),'providers':[{'id':'deterministic-mock','status':'healthy'}],'mode':'offline-mock'}
    @app.post('/v1/chat/completions')
    async def chat(body:Completion,tenant=Depends(auth),idempotency_key:str=Header(default='')):
        if body.response_format is not None and body.response_format.get('type') != 'json_object':
            raise HTTPException(400, 'Only json_object response format is supported')
        prompt='\n'.join(m.content for m in body.messages)
        input_tokens=len(prompt.encode()) # conservative mock accounting units, not tokenizer estimates
        model,metadata=route(prompt,body.model,body.routing_mode)
        if input_tokens+body.max_tokens>model.context_window: raise HTTPException(400,'Context window exceeded')
        if body.compute_mode == 'adaptive' and body.candidate_budget_microusd <= 0:
            raise HTTPException(400, 'Adaptive compute requires a positive candidate budget')
        per_candidate_max=(input_tokens+body.max_tokens)*model.price_per_token
        estimate=per_candidate_max
        if body.compute_mode == 'adaptive':
            if body.candidate_budget_microusd < per_candidate_max:
                raise HTTPException(402, 'Candidate budget cannot reserve one maximum-cost call')
            estimate=min(body.candidate_budget_microusd, per_candidate_max*body.max_candidates)
        if estimate>body.budget_microusd: raise HTTPException(402,'Request budget exceeded')
        fingerprint=hashlib.sha256(body.model_dump_json().encode()).hexdigest()
        try: rid,cached=ledger.reserve(tenant,idempotency_key or str(uuid.uuid4()),fingerprint,estimate)
        except BudgetError as e: raise HTTPException(402,str(e))
        except Conflict as e: raise HTTPException(409,str(e))
        if cached: result=json.loads(cached)
        else:
            try:
                if body.compute_mode == 'adaptive':
                    aggregate_output=0
                    calls=0
                    async def sample_candidate():
                        nonlocal calls, aggregate_output
                        calls+=1
                        text=await Executor(max_calls=1,deadline_seconds=5).run([Operation('deterministic-mock', lambda: MockProvider().complete(prompt,body.max_tokens), breaker, timeout=2, mock=True, retry_safe=True)])
                        aggregate_output+=len(text.split())
                        price=model.price_per_token
                        return Candidate(text, max(1,(input_tokens+len(text.split()))*price))
                    def verify_arithmetic(text):
                        try:
                            import re
                            m=re.fullmatch(r'\s*(\d+)\s*([+*-])\s*(\d+)\s*',prompt)
                            if not m:return False
                            a,op,b=m.groups(); expected=str({'+':lambda:int(a)+int(b),'-':lambda:int(a)-int(b),'*':lambda:int(a)*int(b)}[op]())
                            return text.strip()==expected
                        except Exception:return False
                    result_compute=await adaptive_sample(sample_candidate,verify_arithmetic,budget_microusd=estimate,max_candidate_cost_microusd=per_candidate_max,max_candidates=body.max_candidates,deadline_seconds=5)
                    answer=result_compute.answer
                    metadata.update(compute_mode='adaptive',candidate_count=result_compute.candidates,candidate_spend_microusd=result_compute.spent_microusd,verification=result_compute.verifier,early_stop=result_compute.stopped_early)
                else:
                    answer=await executor.run([Operation('deterministic-mock', lambda: MockProvider().complete(prompt,body.max_tokens), breaker, timeout=2, mock=True, retry_safe=True)])
                if body.response_format is not None:
                    # Explicit mock JSON envelope, not provider-native schema generation.
                    answer=json.dumps({'answer': answer},separators=(',', ':'))
                    metadata['structured_output']='mock-json-envelope'
                output_tokens=len(answer.split())
                actual=(input_tokens+output_tokens)*model.price_per_token
                if body.compute_mode == 'adaptive':
                    actual = metadata['candidate_spend_microusd']
                    input_tokens *= calls
                    output_tokens = aggregate_output
                metadata.update(estimated_cost_microusd=estimate,actual_cost_microusd=actual)
                result={'id':'chatcmpl-'+rid,'object':'chat.completion','created':int(time.time()),'model':model.id,'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':input_tokens,'completion_tokens':output_tokens,'total_tokens':input_tokens+output_tokens},'routing':metadata}
                ledger.finish(rid,actual,json.dumps(result))
            except BaseException:
                ledger.finish(rid,0)
                raise
        if not body.stream: return result
        async def events():
            # Mock completes and reconciles before transport; delivery cancellation does not refund compute.
            for word in result['choices'][0]['message']['content'].split():
                yield 'data: '+json.dumps({'id':result['id'],'object':'chat.completion.chunk','model':result['model'],'choices':[{'index':0,'delta':{'content':word+' '},'finish_reason':None}]})+'\n\n'
                await asyncio.sleep(0)
            yield 'data: '+json.dumps({'id':result['id'],'choices':[{'index':0,'delta':{},'finish_reason':'stop'}],'usage':result['usage'],'routing':result['routing']})+'\n\n'
            yield 'data: [DONE]\n\n'
        return StreamingResponse(events(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
    return app
app=create_app()

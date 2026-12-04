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
        prompt='\n'.join(m.content for m in body.messages)
        input_tokens=len(prompt.encode()) # conservative mock accounting units, not tokenizer estimates
        model,metadata=route(prompt,body.model,body.routing_mode)
        if input_tokens+body.max_tokens>model.context_window: raise HTTPException(400,'Context window exceeded')
        estimate=(input_tokens+body.max_tokens)*model.price_per_token
        if estimate>body.budget_microusd: raise HTTPException(402,'Request budget exceeded')
        fingerprint=hashlib.sha256(body.model_dump_json().encode()).hexdigest()
        try: rid,cached=ledger.reserve(tenant,idempotency_key or str(uuid.uuid4()),fingerprint,estimate)
        except BudgetError as e: raise HTTPException(402,str(e))
        except Conflict as e: raise HTTPException(409,str(e))
        if cached: result=json.loads(cached)
        else:
            try:
                answer=await executor.run([Operation('deterministic-mock', lambda: MockProvider().complete(prompt,body.max_tokens), breaker, timeout=2, mock=True, retry_safe=True)])
                output_tokens=len(answer.split())
                actual=(input_tokens+output_tokens)*model.price_per_token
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

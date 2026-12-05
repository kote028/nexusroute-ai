import asyncio
from contextlib import AsyncExitStack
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
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel,Field
from .limits import BodyLimit
from .reliability import Executor, Operation, CircuitBreaker, TransientError
from .ledger import Ledger,BudgetError,Conflict
from .providers import MODELS,MockProvider,route
from .compute import Candidate,adaptive_sample
from .provider_health import ProviderHealth
from .registry import ModelRegistry
from .local_gateway import create_local_router
from .optimization_api import create_optimization_router
from .cache import CacheBusy, ExactCache, response_key
from .cache_flight import CacheFlights
from .semantic import semantic_prompt
from .telemetry import MetricsRegistry, MetricsMiddleware, CONTENT_TYPE
from .rate_limit import RateLimitUnavailable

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
    cache: bool = False
    semantic_cache: bool = False

def create_app(db_path=None,keys=None,registry=None,limiter=None,ledger=None,*,mock_factory=MockProvider,breaker=None):
    registry=registry or ModelRegistry.load()
    app=FastAPI(title='NexusRoute AI',version='0.1.0')
    app.add_middleware(BodyLimit)
    metrics=MetricsRegistry()
    app.add_middleware(MetricsMiddleware,registry=metrics)
    if ledger is None and db_path is None and os.getenv('NEXUS_POSTGRES_DSN'):
        from .postgres_ledger import PostgresLedger
        ledger=PostgresLedger(os.environ['NEXUS_POSTGRES_DSN'])
    if ledger is None:
        ledger=Ledger(db_path or os.getenv('NEXUS_DB','nexusroute.sqlite3'))
    # Production requires explicit key configuration. Demo is offline-only.
    keys=keys if keys is not None else json.loads(os.getenv('NEXUS_API_KEYS','{"demo-key":"demo"}'))
    hashes={hashlib.sha256(k.encode()).hexdigest():v for k,v in keys.items()}
    for tenant in hashes.values(): ledger.provision(tenant)
    app.state.ledger=ledger
    app.state.cache=ExactCache(ttl_seconds=float(os.getenv('NEXUS_CACHE_TTL_SECONDS', '60')))
    app.state.cache_flights=CacheFlights()
    cache_epochs={tenant:0 for tenant in hashes.values()}
    health_state=ProviderHealth()
    breaker=breaker or CircuitBreaker()
    executor=Executor(max_calls=2,deadline_seconds=5)
    async def auth(authorization: str=Header(default='')):
        if not authorization.startswith('Bearer '): raise HTTPException(401,'Bearer authentication required')
        candidate=hashlib.sha256(authorization.removeprefix('Bearer ').encode()).hexdigest()
        for digest,tenant in hashes.items():
            if hmac.compare_digest(candidate,digest):
                if limiter is not None:
                    try: allowed=await limiter.allow(tenant)
                    except RateLimitUnavailable: raise HTTPException(503,'Rate limiting unavailable') from None
                    if not allowed: raise HTTPException(429,'Rate limit exceeded')
                return tenant
        raise HTTPException(401,'Invalid API key')
    app.include_router(create_local_router(auth=auth, registry=registry, ledger=ledger))
    app.include_router(create_optimization_router(auth=auth, registry=registry, ledger=ledger))
    @app.delete('/api/cache')
    async def invalidate_cache(tenant=Depends(auth)):
        app.state.cache.invalidate_tenant(tenant)
        cache_epochs[tenant]+=1
        return {'invalidated':True}
    @app.get('/metrics')
    async def metrics_endpoint(authorization: str=Header(default='')):
        token=os.getenv('NEXUS_METRICS_TOKEN','')
        if not token or not hmac.compare_digest(authorization, 'Bearer '+token):
            raise HTTPException(403,'Metrics administrator credential required')
        return Response(metrics.render()+app.state.cache.prometheus(),media_type=CONTENT_TYPE)
    @app.get('/health')
    async def health(): return {'status':'ok','mode':'offline-mock'}
    @app.get('/ready')
    async def ready():
        try:
            ledger.ready()
        except Exception: raise HTTPException(503,'Accounting unavailable')
        return {'status':'ready'}
    @app.get('/v1/models')
    async def models(tenant=Depends(auth)): return {'object':'list','data':[{**m.as_dict(),'dispatch_enabled':m.available and ((m.provider in ('mock','deterministic-mock') and m.id in MODELS) or (m.provider=='ollama' and m.input_price_microusd_per_million==0 and m.output_price_microusd_per_million==0)), 'completion_endpoint':'/v1/local/chat/completions' if m.provider=='ollama' else '/v1/chat/completions'} for m in registry.list()]}
    @app.get('/api/budget')
    async def budget(tenant=Depends(auth)): return {**ledger.summary(tenant),'quotas':ledger.quota_summary(tenant)}
    @app.get('/api/benchmarks/http-load')
    async def http_load_report(tenant=Depends(auth)):
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / 'experiments/load/http/report.json'
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError):
            raise HTTPException(503, 'Recorded load report unavailable') from None
    @app.get('/api/overview')
    async def overview(tenant=Depends(auth)):
        return {**ledger.summary(tenant),'providers':[{**health_state.snapshot('deterministic-mock'),'circuit_state':breaker.state}],'mode':'offline-mock'}
    async def request_claims():
        async with AsyncExitStack() as claims:
            yield claims

    @app.post('/v1/chat/completions')
    async def chat(body:Completion,tenant=Depends(auth),idempotency_key:str=Header(default=''),
                   claims=Depends(request_claims,scope='function')):
        if body.response_format is not None and body.response_format.get('type') != 'json_object':
            raise HTTPException(400, 'Only json_object response format is supported')
        if (body.cache or body.semantic_cache) and body.compute_mode != 'single':
            raise HTTPException(400,'Caching supports single mock inference only')
        prompt='\n'.join(m.content for m in body.messages)
        input_tokens=len(prompt.encode()) # conservative mock accounting units, not tokenizer estimates
        model,metadata=route(prompt,body.model,body.routing_mode)
        try: specification=registry.get(model.id)
        except KeyError: raise HTTPException(503,'Selected model not configured')
        if not specification.available or specification.provider not in ('mock','deterministic-mock'):
            raise HTTPException(503,'Selected model not enabled')
        required='json_object' if body.response_format else 'chat'
        if required not in specification.capabilities or (body.stream and 'stream' not in specification.capabilities):
            raise HTTPException(400,'Model does not support requested capability')
        if input_tokens+body.max_tokens>specification.context_window: raise HTTPException(400,'Context window exceeded')
        if body.compute_mode == 'adaptive' and body.candidate_budget_microusd <= 0:
            raise HTTPException(400, 'Adaptive compute requires a positive candidate budget')
        per_candidate_max=specification.cost(input_tokens,body.max_tokens)
        estimate=per_candidate_max
        if body.compute_mode == 'adaptive':
            if body.candidate_budget_microusd < per_candidate_max:
                raise HTTPException(402, 'Candidate budget cannot reserve one maximum-cost call')
            estimate=min(body.candidate_budget_microusd, per_candidate_max*body.max_candidates)
        # Keep pre-semantic-cache idempotency receipts replayable.
        exclude = set() if body.semantic_cache else {'semantic_cache'}
        fingerprint=hashlib.sha256(body.model_dump_json(exclude=exclude).encode()).hexdigest()
        # Committed idempotency replay remains valid after response-cache expiry.
        replay=False
        if idempotency_key:
            previous=ledger.get_idempotency(tenant,idempotency_key)
            if previous:
                if previous['fingerprint'] != fingerprint and not (body.cache or body.semantic_cache):
                    legacy_payload = body.model_dump_json(exclude={'cache', 'semantic_cache'})
                    legacy_hash = hashlib.sha256(legacy_payload.encode()).hexdigest()
                    if previous['fingerprint'] == legacy_hash:
                        fingerprint = legacy_hash
                if previous['fingerprint'] != fingerprint:
                    raise HTTPException(409, 'idempotency key payload mismatch')
                replay=previous['state']=='committed'
        cache_key=None; response_cached=None
        cache_epoch=cache_epochs[tenant]
        cache_kind = 'exact' if body.cache else None
        messages = [m.model_dump() for m in body.messages]
        prompt_version = 'mock-v1'
        if body.semantic_cache:
            if mock_factory is MockProvider and len(messages) == 1 and body.messages[0].role == 'user':
                signature = semantic_prompt(prompt)
                if signature is not None:
                    cache_kind = 'semantic'
                    prompt_version = 'mock-arithmetic-v1'
                    messages = [{'role': 'user', 'content': signature}]
            metadata['cache_kind'] = cache_kind or 'bypass'
        if cache_kind is not None and not replay:
            cache_key=response_key(tenant=tenant,permission_scope='tenant-chat-v1',model=model.id,
                response_settings={'model_configuration':specification.as_dict(),
                    'request':body.model_dump(exclude={'messages','budget_microusd','stream','cache','semantic_cache'})},
                prompt_version=prompt_version,messages=messages)
            try:
                response_cached = await app.state.cache_flights.lookup(
                    app.state.cache, cache_key, cache_epoch, claims)
            except CacheBusy as error:
                raise HTTPException(429, str(error)) from None
            if response_cached is not None: estimate=0
        if estimate>body.budget_microusd and not replay: raise HTTPException(402,'Request budget exceeded')
        try: rid,cached=ledger.reserve(tenant,idempotency_key or str(uuid.uuid4()),fingerprint,estimate)
        except BudgetError as e: raise HTTPException(402,str(e))
        except Conflict as e: raise HTTPException(409,str(e))
        if cached: result=json.loads(cached)
        elif response_cached is not None:
            metadata.update(cache_hit=True,estimated_cost_microusd=0,actual_cost_microusd=0)
            result={'id':'chatcmpl-'+rid,'object':'chat.completion','created':int(time.time()),'model':model.id,
                'choices':[{'index':0,'message':{'role':'assistant','content':response_cached['answer']},'finish_reason':response_cached['finish_reason']}],
                'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0},'routing':metadata}
            ledger.finish(rid,0,json.dumps(result))
        else:
            started=time.monotonic()
            try:
                if body.compute_mode == 'adaptive':
                    aggregate_output=0
                    calls=0
                    async def sample_candidate():
                        nonlocal calls, aggregate_output
                        calls+=1
                        text=await Executor(max_calls=1,deadline_seconds=5).run([Operation('deterministic-mock', lambda: mock_factory().complete(prompt,body.max_tokens), breaker, timeout=2, mock=True, retry_safe=True)])
                        aggregate_output+=len(text.split())
                        price=model.price_per_token
                        return Candidate(text, specification.cost(input_tokens,len(text.split())))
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
                    answer=await executor.run([Operation('deterministic-mock', lambda: mock_factory().complete(prompt,body.max_tokens), breaker, timeout=2, mock=True, retry_safe=True)])
                if body.response_format is not None:
                    # Explicit mock JSON envelope, not provider-native schema generation.
                    answer=json.dumps({'answer': answer},separators=(',', ':'))
                    metadata['structured_output']='mock-json-envelope'
                output_tokens=len(answer.split())
                actual=specification.cost(input_tokens,output_tokens)
                if body.compute_mode == 'adaptive':
                    actual = metadata['candidate_spend_microusd']
                    input_tokens *= calls
                    output_tokens = aggregate_output
                metadata.update(estimated_cost_microusd=estimate,actual_cost_microusd=actual)
                if body.cache or body.semantic_cache: metadata['cache_hit']=False
                result={'id':'chatcmpl-'+rid,'object':'chat.completion','created':int(time.time()),'model':model.id,'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':input_tokens,'completion_tokens':output_tokens,'total_tokens':input_tokens+output_tokens},'routing':metadata}
                ledger.finish(rid,actual,json.dumps(result))
                if cache_key is not None and cache_epochs[tenant]==cache_epoch:
                    app.state.cache.put(cache_key,{'answer':answer,'finish_reason':'stop'})
                health_state.record('deterministic-mock',success=True,latency_ms=(time.monotonic()-started)*1000)
            except BaseException as failure:
                health_state.record('deterministic-mock',success=False,latency_ms=(time.monotonic()-started)*1000)
                ledger.finish(rid,0)
                if isinstance(failure,(TransientError, TimeoutError)):
                    raise HTTPException(503,"Provider temporarily unavailable") from None
                raise
        if not body.stream: return result
        async def events():
            # Mock completes and reconciles before transport; delivery cancellation does not refund compute.
            content=result['choices'][0]['message']['content']
            for offset in range(0,len(content),64):
                word=content[offset:offset+64]
                yield 'data: '+json.dumps({'id':result['id'],'object':'chat.completion.chunk','model':result['model'],'choices':[{'index':0,'delta':{'content':word},'finish_reason':None}]})+'\n\n'
                await asyncio.sleep(0)
            yield 'data: '+json.dumps({'id':result['id'],'choices':[{'index':0,'delta':{},'finish_reason':'stop'}],'usage':result['usage'],'routing':result['routing']})+'\n\n'
            yield 'data: [DONE]\n\n'
        return StreamingResponse(events(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
    return app
app=create_app()

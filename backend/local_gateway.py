"""Registered local Ollama execution. Zero monetary tariff does not mean zero compute.

Local-only router; never dispatches paid providers. Upstream usage is retained as
real provider-reported usage, not marked simulated. Tests inject fixtures.
"""
import asyncio
import hashlib
import json
import time
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ConfigDict
from .ledger import Conflict, BudgetError
from .ollama import OllamaProvider

class LocalMessage(BaseModel):
    model_config = ConfigDict(extra='forbid')
    role: Literal['user','system','assistant']
    content: str = Field(max_length=16000)

class LocalCompletion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    model: str = Field(min_length=1,max_length=128)
    messages: list[LocalMessage] = Field(min_length=1,max_length=32)
    max_tokens: int = Field(default=256,ge=1,le=4096)
    stream: bool = False
    deadline_seconds: float = Field(default=30,gt=0,le=120,allow_inf_nan=False)
    response_format: Literal['json'] | None = None


def create_local_router(*, auth, registry, ledger, provider_factory=OllamaProvider):
    router=APIRouter(prefix='/v1/local',tags=['local-inference'])

    @router.post('/chat/completions')
    async def complete(body:LocalCompletion,tenant=Depends(auth),idempotency_key:str=Header(default='',max_length=256)):
        try: model=registry.get(body.model)
        except KeyError: raise HTTPException(404,'Unknown registered model') from None
        if model.provider!='ollama' or not model.available:
            raise HTTPException(400,'Available local Ollama model required')
        if model.input_price_microusd_per_million or model.output_price_microusd_per_million:
            raise HTTPException(400,'Only zero-tariff local models are enabled')
        required={'chat'}|({'stream'} if body.stream else set())|({'json_object'} if body.response_format else set())
        if not required <= set(model.capabilities): raise HTTPException(400,'Unsupported model capability')
        # Conservative local preflight; framing/tokenizer estimates are not exact.
        input_bound=sum(len(m.content.encode())+16 for m in body.messages)
        if input_bound+body.max_tokens>model.context_window:
            raise HTTPException(400,'Estimated context window exceeded')
        fingerprint=hashlib.sha256(('local:'+body.model_dump_json()).encode()).hexdigest()
        try: rid,cached=ledger.reserve(tenant,idempotency_key or str(uuid.uuid4()),fingerprint,0)
        except Conflict: raise HTTPException(409,'Idempotency conflict') from None
        except BudgetError: raise HTTPException(402,'Account unavailable') from None
        except Exception: raise HTTPException(503,'Accounting unavailable') from None
        request_id='chatcmpl-'+rid
        def result_dict(result):
            if result.output_tokens>body.max_tokens: raise ValueError('Output bound exceeded')
            if body.response_format and not isinstance(json.loads(result.text),dict): raise ValueError('Expected JSON object')
            return {'id':request_id,'object':'chat.completion','created':int(time.time()),'model':model.id,
                    'choices':[{'index':0,'message':{'role':'assistant','content':result.text},'finish_reason':result.finish_reason}],
                    'usage':{'prompt_tokens':result.input_tokens,'completion_tokens':result.output_tokens,'total_tokens':result.input_tokens+result.output_tokens},
                    'routing':{'provider':'ollama','simulation':False,'actual_cost_microusd':0,'billing':'local-zero-tariff'}}
        def frame(data): return 'data: '+json.dumps(data)+'\n\n'
        def delta(text): return {'id':request_id,'object':'chat.completion.chunk','model':model.id,'choices':[{'index':0,'delta':{'content':text},'finish_reason':None}]}
        def final(data): return {'id':request_id,'object':'chat.completion.chunk','choices':[{'index':0,'delta':{},'finish_reason':data['choices'][0]['finish_reason']}],'usage':data['usage'],'routing':data['routing']}
        if cached:
            data=json.loads(cached)
            if not body.stream: return data
            async def replay():
                yield frame(delta(data['choices'][0]['message']['content']))
                yield frame(final(data))
                yield 'data: [DONE]\n\n'
            return StreamingResponse(replay(),media_type='text/event-stream')
        kwargs={'messages':[m.model_dump() for m in body.messages],'model':model.upstream_model or model.id,'max_tokens':body.max_tokens,'response_format':body.response_format}
        if not body.stream:
            provider=None
            try:
                provider=provider_factory()
                async with asyncio.timeout(body.deadline_seconds):
                    result=await provider.complete(**kwargs)
                data=result_dict(result)
                ledger.finish(rid,0,json.dumps(data))
                return data
            except asyncio.CancelledError:
                ledger.finish(rid,0); raise
            except Exception:
                ledger.finish(rid,0)
                raise HTTPException(502,'Local inference failed') from None
            finally:
                if provider is not None: await provider.aclose()
        async def events():
            provider=None; iterator=None; settled=False
            try:
                provider=provider_factory()
                iterator=provider.stream(**kwargs)
                async with asyncio.timeout(body.deadline_seconds):
                    async for event in iterator:
                        if event.text: yield frame(delta(event.text))
                        if event.result is not None:
                            data=result_dict(event.result)
                            ledger.finish(rid,0,json.dumps(data)); settled=True
                            yield frame(final(data)); yield 'data: [DONE]\n\n'
                            return
                    raise ValueError('Missing final usage')
            except asyncio.CancelledError: raise
            except Exception:
                yield frame({'error':{'message':'Local inference failed','type':'provider_error'}})
            finally:
                if not settled: ledger.finish(rid,0)
                try:
                    if iterator is not None: await iterator.aclose()
                finally:
                    if provider is not None: await provider.aclose()
        return StreamingResponse(events(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
    return router

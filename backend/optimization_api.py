"""Read-only policy preview; supplied predictions are not measured model scores."""
from dataclasses import asdict
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from .optimizer import Prediction, Constraints, Weights, optimize, NoFeasibleModel

class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)

class Estimate(StrictModel):
    model: str=Field(min_length=1,max_length=128)
    quality: float=Field(ge=0,le=1)
    latency_ms: float=Field(ge=0)
    failure_risk: float=Field(ge=0,le=1)
    max_output_tokens: int=Field(ge=1,le=1000000)
    source: str=Field(min_length=1,max_length=200)

class PolicyWeights(StrictModel):
    quality: float=Field(default=.5,ge=0)
    cost: float=Field(default=.2,ge=0)
    latency: float=Field(default=.2,ge=0)
    risk: float=Field(default=.1,ge=0)

class Preview(StrictModel):
    predictions: list[Estimate]=Field(min_length=1,max_length=100)
    input_tokens: int=Field(ge=0,le=1000000)
    output_tokens: int=Field(ge=1,le=1000000)
    max_cost_microusd: int=Field(ge=0,le=10**12)
    deadline_ms: float=Field(gt=0,le=3600000)
    capabilities: list[Literal['chat','stream','json_object','json_schema']]=Field(default=['chat'],min_length=1)
    mode: Literal['maximum_quality','minimum_cost','minimum_latency','balanced','strict_budget','custom']='balanced'
    weights: PolicyWeights | None=None

def create_optimization_router(*,auth,registry,ledger):
    router=APIRouter(prefix='/api/routing',tags=['routing'])
    @router.post('/preview')
    async def preview(body:Preview,tenant=Depends(auth)):
        try: balance=ledger.summary(tenant)['balance_microusd']
        except Exception: raise HTTPException(503,'Accounting unavailable') from None
        try:
            estimates=[Prediction(registry.get(p.model),p.quality,p.latency_ms,p.failure_risk,p.max_output_tokens,p.source) for p in body.predictions]
            constraints=Constraints(body.input_tokens,body.output_tokens,body.max_cost_microusd,balance,body.deadline_ms,capabilities=tuple(body.capabilities))
            result=optimize(estimates,constraints,mode=body.mode,weights=Weights(**body.weights.model_dump()) if body.weights else None)
        except KeyError: raise HTTPException(400,'Unknown registered model') from None
        except NoFeasibleModel as exc: raise HTTPException(422,{'message':str(exc),'rejected':exc.rejected}) from None
        except ValueError as exc: raise HTTPException(400,str(exc)) from None
        return {**asdict(result),'preview_only':True,'prediction_kind':'caller-supplied','balance_snapshot_microusd':balance,'warning':'No inference or reservation occurs; dispatch must revalidate constraints atomically.'}
    return router

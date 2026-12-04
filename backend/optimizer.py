"""Constrained routing using caller-supplied predictions, never invented scores.

Latency constraints concern estimates, not a guarantee of wall-clock completion.
The dispatch layer must still enforce deadlines and reserve the returned maximum
cost atomically. Token counts must include provider framing/reasoning allowances.
"""
from dataclasses import dataclass
import math
from .registry import ModelSpec, integer


def finite(value, name, lower=0, upper=None):
    if type(value) not in (float, int) or not math.isfinite(value) or value < lower or (upper is not None and value > upper):
        raise ValueError(f'Invalid {name}')


@dataclass(frozen=True)
class Prediction:
    model: ModelSpec
    quality: float
    latency_ms: float
    failure_risk: float
    max_output_tokens: int
    source: str

    def __post_init__(self):
        if not isinstance(self.model, ModelSpec): raise ValueError('ModelSpec required')
        finite(self.quality, 'quality', upper=1)
        finite(self.latency_ms, 'latency')
        finite(self.failure_risk, 'risk', upper=1)
        integer(self.max_output_tokens, 'max_output_tokens', 1)
        if not isinstance(self.source, str) or not self.source.strip(): raise ValueError('Prediction provenance required')


@dataclass(frozen=True)
class Constraints:
    input_tokens: int
    output_tokens: int
    max_cost_microusd: int
    remaining_credits_microusd: int
    deadline_ms: float
    capabilities: tuple[str, ...] = ('chat',)
    modalities: tuple[str, ...] = ('text',)
    allowed_models: frozenset[str] | None = None

    def __post_init__(self):
        for name in ('input_tokens', 'max_cost_microusd', 'remaining_credits_microusd'):
            integer(getattr(self, name), name)
        integer(self.output_tokens, 'output_tokens', 1)
        finite(self.deadline_ms, 'deadline', lower=0.000001)
        for name in ('capabilities', 'modalities'):
            values=getattr(self,name)
            if not isinstance(values,(tuple,list)) or not values or any(not isinstance(v,str) or not v for v in values):
                raise ValueError(f'Invalid {name}')
            object.__setattr__(self,name,tuple(values))
        if self.allowed_models is not None:
            if not isinstance(self.allowed_models,(set,frozenset)) or any(not isinstance(v,str) for v in self.allowed_models):
                raise ValueError('Invalid allowed_models')
            object.__setattr__(self,'allowed_models',frozenset(self.allowed_models))


@dataclass(frozen=True)
class Weights:
    quality: float = 0.5
    cost: float = 0.2
    latency: float = 0.2
    risk: float = 0.1

    def __post_init__(self):
        values=(self.quality,self.cost,self.latency,self.risk)
        for value in values: finite(value,'weight')
        if not math.isfinite(sum(values)) or sum(values)<=0: raise ValueError('Positive finite weight sum required')

    def normalized(self):
        values=(self.quality,self.cost,self.latency,self.risk)
        total=sum(values)
        return tuple(v/total for v in values)


@dataclass(frozen=True)
class RankedModel:
    model_id: str
    utility: float
    cost_microusd: int
    quality: float
    latency_ms: float
    failure_risk: float
    normalized_cost: float
    normalized_latency: float
    prediction_source: str


@dataclass(frozen=True)
class Decision:
    selected: RankedModel
    ranking: tuple[RankedModel, ...]
    rejected: dict[str, tuple[str, ...]]
    pareto_models: tuple[str, ...]
    reasons: tuple[str, ...]


class NoFeasibleModel(ValueError):
    def __init__(self,rejected):
        self.rejected=rejected
        super().__init__('No model meets all hard constraints')


MODES={
    'maximum_quality': Weights(1,0,0,0),
    'minimum_cost': Weights(0,1,0,0),
    'minimum_latency': Weights(0,0,1,0),
    'balanced': Weights(),
    'strict_budget': Weights(1,0,0,0),
}


def pareto_frontier(rows):
    """Maximize quality; minimize cost, latency and risk. Preserve exact ties."""
    rows=tuple(rows)
    def dominates(a,b):
        av=(-a.quality,a.cost_microusd,a.latency_ms,a.failure_risk)
        bv=(-b.quality,b.cost_microusd,b.latency_ms,b.failure_risk)
        return all(x<=y for x,y in zip(av,bv)) and any(x<y for x,y in zip(av,bv))
    return tuple(sorted((b.model_id for b in rows if not any(dominates(a,b) for a in rows))))


def optimize(predictions, constraints: Constraints, *, mode='balanced', weights=None):
    if not isinstance(constraints,Constraints): raise ValueError('Constraints required')
    if mode=='custom':
        if not isinstance(weights,Weights): raise ValueError('Custom mode requires Weights')
    elif mode in MODES:
        if weights is not None: raise ValueError('Weights only accepted in custom mode')
        weights=MODES[mode]
    else: raise ValueError('Unknown optimization mode')
    wq,wc,wl,wr=weights.normalized()
    budget=min(constraints.max_cost_microusd,constraints.remaining_credits_microusd)
    ranking=[]; rejected={}; seen=set()
    for p in predictions:
        if not isinstance(p,Prediction): raise ValueError('Prediction required')
        m=p.model
        if m.id in seen: raise ValueError('Duplicate model prediction')
        seen.add(m.id)
        reasons=[]
        if not m.available: reasons.append('unavailable')
        if constraints.allowed_models is not None and m.id not in constraints.allowed_models: reasons.append('not allowed')
        if not set(constraints.capabilities)<=set(m.capabilities): reasons.append('unsupported capability')
        if not set(constraints.modalities)<=set(m.modalities): reasons.append('unsupported modality')
        if constraints.input_tokens+constraints.output_tokens>m.context_window: reasons.append('context limit')
        if constraints.output_tokens>p.max_output_tokens: reasons.append('output limit')
        cost=m.cost(constraints.input_tokens,constraints.output_tokens)
        if cost>constraints.max_cost_microusd: reasons.append('request budget')
        if cost>constraints.remaining_credits_microusd: reasons.append('remaining credits')
        if p.latency_ms>constraints.deadline_ms: reasons.append('estimated deadline')
        if reasons:
            rejected[m.id]=tuple(reasons); continue
        # Fixed request scales avoid rank changes caused only by adding dominated models.
        nc=cost/budget if budget else 0.0
        nl=p.latency_ms/constraints.deadline_ms
        utility=wq*p.quality-wc*nc-wl*nl-wr*p.failure_risk
        ranking.append(RankedModel(m.id,utility,cost,p.quality,p.latency_ms,p.failure_risk,nc,nl,p.source))
    if not ranking: raise NoFeasibleModel(rejected)
    ranking.sort(key=lambda r:(-r.utility,r.cost_microusd,r.latency_ms,r.failure_risk,r.model_id))
    return Decision(ranking[0],tuple(ranking),rejected,pareto_frontier(ranking),
                    (f'mode={mode}',f'feasible={len(ranking)}',f'maximum cost <= {budget} microUSD',
                     'quality and risk normalized to [0,1]; cost by effective budget; latency by deadline',
                     'latency is a prediction; dispatch must enforce deadline'))

"""Budget bounded candidate sampling over final answers (never private CoT)."""
from dataclasses import dataclass
from typing import Callable, Awaitable
import asyncio
import math

@dataclass(frozen=True)
class Candidate:
    answer: str
    cost_microusd: int
    verified: bool = False

@dataclass(frozen=True)
class ComputeResult:
    answer: str
    candidates: int
    spent_microusd: int
    stopped_early: bool
    verifier: str

async def adaptive_sample(sample: Callable[[], Awaitable[Candidate]], verify: Callable[[str], bool], *, budget_microusd: int, max_candidate_cost_microusd: int, max_candidates: int=3, deadline_seconds: float=10.0) -> ComputeResult:
    """Sample sequentially, stop on independently verified answer or hard bounds."""
    if type(budget_microusd) is not int or budget_microusd < 0: raise ValueError('invalid budget')
    if type(max_candidates) is not int or not 1 <= max_candidates <= 8: raise ValueError('candidate bound must be 1..8')
    if type(max_candidate_cost_microusd) is not int or max_candidate_cost_microusd <= 0: raise ValueError('invalid maximum candidate cost')
    if not math.isfinite(deadline_seconds) or deadline_seconds <= 0: raise ValueError('deadline must be positive')
    pool=[]; spent=0; stopped=False
    async with asyncio.timeout(deadline_seconds):
        for _ in range(max_candidates):
            if spent + max_candidate_cost_microusd > budget_microusd: break
            candidate=await sample()
            if type(candidate.cost_microusd) is not int or candidate.cost_microusd < 0: raise ValueError('invalid candidate cost')
            if candidate.cost_microusd > max_candidate_cost_microusd: raise ValueError('provider exceeded declared maximum cost')
            spent+=candidate.cost_microusd
            is_valid=bool(verify(candidate.answer))
            pool.append((candidate.answer,is_valid))
            if is_valid:
                stopped=True
                break
    if not pool: raise RuntimeError('budget cannot fund a candidate')
    # Prefer verified answers; then deterministic majority; stable first-seen tie break.
    verified=[a for a,v in pool if v]
    choices=verified or [a for a,_ in pool]
    answer=max(dict.fromkeys(choices),key=choices.count)
    return ComputeResult(answer,len(pool),spent,stopped,'external-verifier' if verified else 'unverified-majority')

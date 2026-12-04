"""Process-local health observations; unknown is never reported as healthy."""
from dataclasses import dataclass, asdict
from time import monotonic

@dataclass
class Observation:
    status: str = 'unknown'
    successes: int = 0
    failures: int = 0
    last_latency_ms: float | None = None

class ProviderHealth:
    def __init__(self): self.observations={}
    def record(self, provider, *, success, latency_ms):
        o=self.observations.setdefault(provider,Observation())
        o.status='healthy' if success else 'degraded'
        o.successes+=int(success); o.failures+=int(not success)
        o.last_latency_ms=latency_ms
    def snapshot(self, provider):
        return {'id':provider,**asdict(self.observations.get(provider,Observation()))}

"""Isolated mock outage test through the ASGI gateway and real SQLite ledger."""
import asyncio
from collections import Counter
import json
from pathlib import Path
import tempfile

import httpx
from backend.app import create_app
from backend.providers import MockProvider
from backend.reliability import CircuitBreaker, TransientError


async def run():
    now = [0.0]
    breaker = CircuitBreaker(threshold=3, recovery_seconds=5, clock=lambda: now[0])
    class ControlledMock(MockProvider):
        offline = False
        calls = 0
        async def complete(self, prompt, max_tokens):
            ControlledMock.calls += 1
            if self.offline:
                raise TransientError('injected outage')
            return await super().complete(prompt, max_tokens)

    with tempfile.TemporaryDirectory() as directory:
        app = create_app(directory+'/db', {'experiment':'load'}, mock_factory=ControlledMock, breaker=breaker)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://experiment') as client:
            async def burst(name, count):
                before = ControlledMock.calls
                responses = await asyncio.gather(*(client.post('/v1/chat/completions', headers={'Authorization':'Bearer experiment','Idempotency-Key':f'{name}-{i}'},json={'messages':[{'role':'user','content':'17+25'}],'max_tokens':8}) for i in range(count)))
                ledger = app.state.ledger.summary('load')
                return {'stage':name,'http':dict(Counter(str(r.status_code) for r in responses)),'provider_calls':ControlledMock.calls-before,'breaker':breaker.state,'commits':ledger['requests'],'spent':ledger['spent_microusd'],'pending':ledger['reserved_microusd']}
            stages=[await burst('healthy',10)]
            ControlledMock.offline=True
            stages.append(await burst('outage',100))
            ControlledMock.offline=False
            stages.append(await burst('still_open',10))
            now[0]+=5
            stages.append(await burst('recovery_probe',1))
            stages.append(await burst('recovered',100))
        assert [r['http'] for r in stages]==[{'200':10},{'503':100},{'503':10},{'200':1},{'200':100}]
        assert stages[2]['provider_calls']==0 and stages[-1]['breaker']=='closed'
        assert all(r['pending']==0 and r['spent']==6*r['commits'] for r in stages)
        return {'profile':'ASGI/SQLite, injected mock outage and controlled breaker clock','stages':stages}

if __name__=='__main__':
    result=asyncio.run(run());out=Path('experiments/reliability/gateway-recovery.json');out.write_text(json.dumps(result,indent=2)+'\n');print(out)

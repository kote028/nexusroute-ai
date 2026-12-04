import concurrent.futures
import asyncio
import httpx
import tempfile
import unittest
class TestClient:
    def __init__(self,app): self.app=app
    def request(self,method,path,**kwargs):
        async def run():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),base_url='http://test') as client:
                return await client.request(method,path,**kwargs)
        return asyncio.run(run())
    def get(self,path,**kwargs): return self.request('GET',path,**kwargs)
    def post(self,path,**kwargs): return self.request('POST',path,**kwargs)
from backend.app import create_app
from backend.ledger import Ledger,BudgetError

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.app=create_app(self.tmp.name+'/db',{'key-a':'a','key-b':'b'});self.client=TestClient(self.app); self.headers={'Authorization':'Bearer key-a'}
    def tearDown(self): self.tmp.cleanup()
    def send(self,**kw): return self.client.post('/v1/chat/completions',json={'messages':[{'role':'user','content':'12 + 8'}],**kw},headers=self.headers)
    def test_adaptive_compute(self):
        r=self.send(compute_mode='adaptive',candidate_budget_microusd=1000).json()
        self.assertEqual(r['choices'][0]['message']['content'],'20')
        self.assertEqual(r['routing']['compute_mode'],'adaptive')
        self.assertGreaterEqual(r['routing']['candidate_count'],1)
        self.assertEqual(r['routing']['verification'],'external-verifier')
    def test_adaptive_spend_equals_aggregate_usage(self):
        r=self.send(compute_mode='adaptive',candidate_budget_microusd=1000).json()
        self.assertEqual(r['routing']['actual_cost_microusd'],r['usage']['total_tokens'])
        self.assertEqual(self.app.state.ledger.summary('a')['spent_microusd'],r['routing']['actual_cost_microusd'])
    def test_adaptive_insufficient_maximum(self):
        from unittest.mock import patch,AsyncMock
        with patch('backend.app.MockProvider.complete',new_callable=AsyncMock) as provider:
            self.assertEqual(self.send(compute_mode='adaptive',candidate_budget_microusd=1).status_code,402)
            provider.assert_not_awaited()
    def test_adaptive_requires_budget(self):
        self.assertEqual(self.send(compute_mode='adaptive',candidate_budget_microusd=0).status_code,400)
    def test_json_object_envelope(self):
        import json
        r=self.send(response_format={'type':'json_object'}).json()
        self.assertEqual(json.loads(r['choices'][0]['message']['content']),{'answer':'20'})
    def test_unsupported_schema_is_rejected(self):
        self.assertEqual(self.send(response_format={'type':'json_schema'}).status_code,400)
    def test_complete(self):
        r=self.send(); self.assertEqual(r.status_code,200);self.assertEqual(r.json()['choices'][0]['message']['content'],'20')
    def test_stream(self):
        r=self.send(stream=True);self.assertIn('data: [DONE]',r.text);self.assertIn('actual_cost_microusd',r.text)
    def test_budget(self):
        self.assertEqual(self.send(budget_microusd=0).status_code,402);self.assertEqual(self.app.state.ledger.summary('a')['requests'],0)
    def test_auth(self): self.assertEqual(self.client.get('/api/budget').status_code,401)
    def test_tenant(self):
        self.send(); self.assertEqual(self.app.state.ledger.summary('b')['spent_microusd'],0)
    def test_idempotency(self):
        self.headers['Idempotency-Key']='same';a=self.send().json();b=self.send().json();self.assertEqual(a,b);self.assertEqual(self.app.state.ledger.summary('a')['requests'],1);self.assertEqual(self.send(max_tokens=20).status_code,409)
    def test_context(self): self.assertEqual(self.send(messages=[{'role':'user','content':'x'*10000}]).status_code,400)
    def test_routing(self): self.assertEqual(self.send(routing_mode='maximum_quality').json()['model'],'mock-strong')
    def test_negative_tokens(self): self.assertEqual(self.send(max_tokens=-1).status_code,422)
    def test_concurrency(self):
        ledger=self.app.state.ledger;ledger.provision('limited',100)
        def reserve(i):
            try: ledger.reserve('limited',str(i),'x',10);return True
            except BudgetError: return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool: accepted=list(pool.map(reserve,range(50)))
        self.assertEqual(sum(accepted),10);self.assertEqual(ledger.summary('limited')['balance_microusd'],0)
    def test_rollback(self):
        l=self.app.state.ledger;before=l.summary('a')['balance_microusd'];rid,_=l.reserve('a','r','f',100);l.finish(rid,0);l.finish(rid,0);self.assertEqual(l.summary('a')['balance_microusd'],before)
    def test_recovery(self):
        l=self.app.state.ledger;l.clock=lambda:0;l.reserve('a','r','f',100);l.clock=lambda:301;self.assertEqual(l.recover(),1);self.assertEqual(l.summary('a')['reserved_microusd'],0)
    def test_failure_releases_reservation(self):
        from unittest.mock import patch,AsyncMock
        before=self.app.state.ledger.summary('a')['balance_microusd']
        with patch('backend.app.MockProvider.complete',new=AsyncMock(side_effect=RuntimeError('outage'))):
            with self.assertRaises(RuntimeError): self.send()
        self.assertEqual(self.app.state.ledger.summary('a')['balance_microusd'],before)
        self.assertEqual(self.app.state.ledger.summary('a')['reserved_microusd'],0)
    def test_cancel_releases_reservation(self):
        from unittest.mock import patch,AsyncMock
        before=self.app.state.ledger.summary('a')['balance_microusd']
        with patch('backend.app.MockProvider.complete',new=AsyncMock(side_effect=asyncio.CancelledError())):
            with self.assertRaises(asyncio.CancelledError): self.send()
        self.assertEqual(self.app.state.ledger.summary('a')['balance_microusd'],before)
    def test_raw_key_rejected(self):
        self.assertEqual(self.client.get('/api/budget',headers={'Authorization':'key-a'}).status_code,401)
    def test_readiness(self): self.assertEqual(self.client.get('/ready').status_code,200)
    def test_integer_reconciliation(self):
        l=self.app.state.ledger;rid,_=l.reserve('a','integer','f',100)
        with self.assertRaises(ValueError): l.finish(rid,1.5,'{}')
        with self.assertRaises(ValueError): l.finish(rid,1)
        with self.assertRaises(BudgetError): l.finish(rid,101,'{}')
        l.finish(rid,10,'{}')
        self.assertEqual(l.summary('a')['spent_microusd'],10)

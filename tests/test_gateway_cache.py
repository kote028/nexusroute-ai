import tempfile, unittest, json
from unittest.mock import patch, AsyncMock
from backend.app import create_app
from backend.cache import ExactCache
from tests.test_backend import TestClient

class GatewayCacheTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.app=create_app(self.tmp.name+'/db',{'a':'alice','b':'bob'});self.client=TestClient(self.app)
 def tearDown(self):self.tmp.cleanup()
 def call(self,key='a',idem=None,**settings):
  headers={'Authorization':'Bearer '+key}
  if idem:headers['Idempotency-Key']=idem
  return self.client.post('/v1/chat/completions',headers=headers,json={'messages':[{'role':'user','content':'1+1'}],'cache':True,**settings})
 def test_hit_free_new_identity(self):
  first=self.call().json(); balance=self.app.state.ledger.summary('alice')['balance_microusd']
  with patch('backend.app.MockProvider.complete',new_callable=AsyncMock) as provider:
   second=self.call(budget_microusd=0).json();provider.assert_not_awaited()
  self.assertTrue(second['routing']['cache_hit']);self.assertNotEqual(first['id'],second['id'])
  self.assertEqual(second['usage']['total_tokens'],0);self.assertEqual(second['routing']['actual_cost_microusd'],0)
  self.assertEqual(balance,self.app.state.ledger.summary('alice')['balance_microusd'])
 def test_tenant_and_settings(self):
  self.call()
  self.assertEqual(self.call(key='b',budget_microusd=0).status_code,402)
  self.assertEqual(self.call(max_tokens=1,budget_microusd=0).status_code,402)
  self.assertEqual(self.call(response_format={'type':'json_object'},budget_microusd=0).status_code,402)
 def test_opt_in_only(self):
  self.call();self.assertEqual(self.call(cache=False,budget_microusd=0).status_code,402)
 def test_replay_after_expiry(self):
  now=[0];self.app.state.cache=ExactCache(clock=lambda:now[0],ttl_seconds=1)
  self.call();hit=self.call(idem='free',budget_microusd=0).json();now[0]=2
  self.assertEqual(self.call(idem='free',budget_microusd=0).json(),hit)
  self.assertEqual(self.call(budget_microusd=0).status_code,402)
 def test_original_charged_replay_unchanged(self):
  first=self.call(idem='once').json();self.assertEqual(self.call(idem='once').json(),first)
  self.assertEqual(self.call(idem='once',max_tokens=1).status_code,409)
 def test_invalidation_scoped_authenticated(self):
  self.call();self.call(key='b')
  self.assertEqual(self.client.request('DELETE','/api/cache').status_code,401)
  self.assertEqual(self.client.request('DELETE','/api/cache',headers={'Authorization':'Bearer a'}).status_code,200)
  self.assertEqual(self.call(budget_microusd=0).status_code,402)
  self.assertEqual(self.call(key='b',budget_microusd=0).status_code,200)
 def test_adaptive_rejected(self):self.assertEqual(self.call(compute_mode='adaptive',candidate_budget_microusd=1000).status_code,400)
 def test_cache_contains_only_content(self):
  self.call();value=json.loads(next(iter(self.app.state.cache._entries.values()))[1])
  self.assertEqual(set(value),{'answer','finish_reason'})
 def test_failure_not_cached(self):
  with patch('backend.app.MockProvider.complete',new_callable=AsyncMock,side_effect=RuntimeError('test')):
   with self.assertRaises(RuntimeError):self.call()
  self.assertEqual(self.app.state.cache.stats()['entries'],0)
  self.assertEqual(self.app.state.ledger.summary('alice')['spent_microusd'],0)

class CacheInvalidationRaceTests(unittest.IsolatedAsyncioTestCase):
 async def test_inflight_request_cannot_repopulate_invalidated_cache(self):
  import asyncio,httpx
  with tempfile.TemporaryDirectory() as d:
   app=create_app(d+'/db',{'a':'alice'});started=asyncio.Event();resume=asyncio.Event()
   async def delayed(*args):started.set();await resume.wait();return '2'
   async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
    with patch('backend.app.MockProvider.complete',side_effect=delayed):
     task=asyncio.create_task(c.post('/v1/chat/completions',headers={'Authorization':'Bearer a'},json={'messages':[{'role':'user','content':'1+1'}],'cache':True}))
     await started.wait()
     self.assertEqual((await c.delete('/api/cache',headers={'Authorization':'Bearer a'})).status_code,200)
     resume.set();self.assertEqual((await task).status_code,200)
   self.assertEqual(app.state.cache.stats()['entries'],0)

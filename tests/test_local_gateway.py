import asyncio
import tempfile
import unittest
from fastapi import FastAPI,Header,HTTPException
from backend.local_gateway import create_local_router
from backend.registry import ModelRegistry,ModelSpec
from backend.ledger import Ledger
from backend.adapters import CompletionResult
from backend.ollama import OllamaEvent
from tests.test_backend import TestClient

class Fake:
 def __init__(self): self.calls=0; self.closed=0; self.fail=False
 async def complete(self,**kw):
  self.calls+=1
  if self.fail: raise RuntimeError('SECRET upstream detail')
  return CompletionResult('42',4,1,'stop')
 async def stream(self,**kw):
  self.calls+=1
  yield OllamaEvent(text='4')
  if self.fail: raise RuntimeError('SECRET upstream detail')
  yield OllamaEvent(text='2')
  yield OllamaEvent(result=CompletionResult('42',4,1,'stop'))
 async def aclose(self): self.closed+=1

class LocalGatewayTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.ledger=Ledger(self.tmp.name+'/db'); self.ledger.provision('a'); self.ledger.provision('b'); self.provider=Fake()
  async def auth(authorization:str=Header(default='')):
   if authorization not in ('Bearer a','Bearer b'): raise HTTPException(401)
   return authorization[-1]
  registry=ModelRegistry([ModelSpec('local','ollama',0,0,upstream_model='llama',capabilities=('chat','stream'))])
  app=FastAPI(); app.include_router(create_local_router(auth=auth,registry=registry,ledger=self.ledger,provider_factory=lambda:self.provider));self.client=TestClient(app)
 def tearDown(self):self.tmp.cleanup()
 def send(self,headers=None,**kw):return self.client.post('/v1/local/chat/completions',headers=headers or {'Authorization':'Bearer a'},json={'model':'local','messages':[{'role':'user','content':'question'}],**kw})
 def test_auth(self):self.assertEqual(self.send(headers={'Authorization':'bad'}).status_code,401)
 def test_complete_usage_zero_cost_and_close(self):
  r=self.send();self.assertEqual(r.status_code,200);self.assertEqual(r.json()['usage']['total_tokens'],5);self.assertEqual(self.ledger.summary('a')['requests'],1);self.assertEqual(self.ledger.summary('a')['spent_microusd'],0);self.assertEqual(self.provider.closed,1)
 def test_idempotency_and_tenant_scope(self):
  h={'Authorization':'Bearer a','Idempotency-Key':'x'}
  self.assertEqual(self.send(headers=h).json(),self.send(headers=h).json());self.assertEqual(self.provider.calls,1)
  self.send(headers={'Authorization':'Bearer b','Idempotency-Key':'x'});self.assertEqual(self.provider.calls,2)
 def test_stream_final_usage(self):
  r=self.send(stream=True);self.assertIn('[DONE]',r.text);self.assertIn('total_tokens',r.text);self.assertEqual(self.provider.closed,1)
 def test_failure_sanitized_rollback(self):
  self.provider.fail=True;r=self.send();self.assertEqual(r.status_code,502);self.assertNotIn('SECRET',r.text);self.assertEqual(self.ledger.summary('a')['requests'],0)
 def test_stream_failure_no_success_marker(self):
  self.provider.fail=True;r=self.send(stream=True);self.assertNotIn('[DONE]',r.text);self.assertNotIn('SECRET',r.text);self.assertIn('provider_error',r.text);self.assertEqual(self.ledger.summary('a')['requests'],0);self.assertEqual(self.provider.closed,1)
 def test_unknown_model_no_call(self):self.assertEqual(self.send(model='missing').status_code,404);self.assertEqual(self.provider.calls,0)
 def test_context_no_call(self):self.assertEqual(self.send(messages=[{'role':'user','content':'x'*9000}]).status_code,400);self.assertEqual(self.provider.calls,0)

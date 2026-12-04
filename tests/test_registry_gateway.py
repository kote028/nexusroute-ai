import tempfile
import unittest
from backend.registry import ModelRegistry,ModelSpec
from backend.app import create_app
from tests.test_backend import TestClient

class RegistryGatewayTests(unittest.TestCase):
 def test_configured_tariffs_and_discovery(self):
  spec=ModelSpec('mock-small','mock',2000000,3000000,simulation=True)
  with tempfile.TemporaryDirectory() as d:
   c=TestClient(create_app(d+'/db',{'k':'t'},ModelRegistry([spec])))
   headers={'Authorization':'Bearer k'}
   listing=c.get('/v1/models',headers=headers).json()['data'][0]
   self.assertEqual(listing['output_price_microusd_per_million'],3000000)
   r=c.post('/v1/chat/completions',headers=headers,json={'messages':[{'role':'user','content':'1+1'}]}).json()
   self.assertEqual(r['routing']['actual_cost_microusd'],9)
 def test_local_discovery_endpoint(self):
  spec=ModelSpec('local','ollama',0,0)
  with tempfile.TemporaryDirectory() as d:
   c=TestClient(create_app(d+'/db',{'k':'t'},ModelRegistry([spec])))
   m=c.get('/v1/models',headers={'Authorization':'Bearer k'}).json()['data'][0]
   self.assertTrue(m['dispatch_enabled'])
   self.assertEqual(m['completion_endpoint'],'/v1/local/chat/completions')
 def test_unavailable_model_cannot_dispatch(self):
  spec=ModelSpec('mock-small','mock',1,1,simulation=True,available=False)
  with tempfile.TemporaryDirectory() as d:
   c=TestClient(create_app(d+'/db',{'k':'t'},ModelRegistry([spec])))
   r=c.post('/v1/chat/completions',headers={'Authorization':'Bearer k'},json={'messages':[{'role':'user','content':'1+1'}]})
   self.assertEqual(r.status_code,503)

import os,tempfile,unittest
from unittest.mock import patch
from backend.app import create_app
from backend.rate_limit import RateLimitUnavailable
from tests.test_backend import TestClient
class Limiter:
 async def allow(self,tenant):return False
class Broken:
 async def allow(self,tenant):raise RateLimitUnavailable()
class OpsTests(unittest.TestCase):
 def test_rate_limit_and_unavailable(self):
  for limiter,status in [(Limiter(),429),(Broken(),503)]:
   with tempfile.TemporaryDirectory() as d:
    c=TestClient(create_app(d+'/db',{'k':'t'},limiter=limiter))
    self.assertEqual(c.get('/api/budget',headers={'Authorization':'Bearer k'}).status_code,status)
 def test_metrics_admin_and_quota_snapshot(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'NEXUS_METRICS_TOKEN':'metrics-admin'}):
   a=create_app(d+'/db',{'k':'t'});a.state.ledger.set_limits('t',daily_microusd=10)
   c=TestClient(a)
   self.assertEqual(c.get('/metrics',headers={'Authorization':'Bearer k'}).status_code,403)
   r=c.get('/metrics',headers={'Authorization':'Bearer metrics-admin'})
   self.assertEqual(r.status_code,200);self.assertIn('nexus_http',r.text)
   self.assertNotIn('metrics-admin',r.text)
   self.assertIn('quotas',c.get('/api/budget',headers={'Authorization':'Bearer k'}).json())

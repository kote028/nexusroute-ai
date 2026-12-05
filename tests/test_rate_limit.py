import unittest
from backend.rate_limit import RedisLimiter,RateLimitUnavailable
class Client:
 def __init__(self,fail=False):self.calls=[];self.fail=fail
 async def eval(self,*args):
  self.calls.append(args)
  if self.fail:raise RuntimeError('secret connection')
  return 1
class RateLimitTests(unittest.IsolatedAsyncioTestCase):
 async def test_scope_clock_and_script(self):
  c=Client();l=RedisLimiter(c,clock_ms=lambda:10)
  await l.allow('private-a');await l.allow('private-b')
  self.assertNotEqual(c.calls[0][2],c.calls[1][2]);self.assertNotIn('private',c.calls[0][2]);self.assertEqual(c.calls[0][-2],10)
 async def test_failure_closed(self):
  with self.assertRaisesRegex(RateLimitUnavailable,'^Rate limiting unavailable$'):await RedisLimiter(Client(True)).allow('t')
 def test_bad_config(self):
  with self.assertRaises(ValueError):RedisLimiter(Client(),capacity=0)

import unittest
from backend.compute import Candidate,adaptive_sample

class ComputeTests(unittest.IsolatedAsyncioTestCase):
 async def test_early_stop_verified(self):
  values=iter([Candidate('bad',2),Candidate('42',3)])
  r=await adaptive_sample(lambda: async_value(next(values)),lambda x:x=='42',budget_microusd=10)
  self.assertEqual((r.answer,r.candidates,r.spent_microusd,r.stopped_early),('42',2,5,True))
 async def test_hard_budget(self):
  values=iter([Candidate('a',4),Candidate('b',4)])
  r=await adaptive_sample(lambda:async_value(next(values)),lambda _:False,budget_microusd=5,max_candidates=4)
  self.assertEqual((r.answer,r.candidates,r.spent_microusd),('a',1,4))
 async def test_empty_budget_fails(self):
  with self.assertRaises(RuntimeError): await adaptive_sample(lambda:async_value(Candidate('x',1)),lambda _:False,budget_microusd=0)
 async def test_max_candidates_validation(self):
  with self.assertRaises(ValueError): await adaptive_sample(lambda:async_value(Candidate('x',1)),lambda _:False,budget_microusd=1,max_candidates=9)
async def async_value(x):return x

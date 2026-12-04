import unittest
from backend.compute import Candidate,adaptive_sample

class ComputeTests(unittest.IsolatedAsyncioTestCase):
 async def test_early_stop_verified(self):
  values=iter([Candidate('bad',2),Candidate('42',3)])
  r=await adaptive_sample(lambda: async_value(next(values)),lambda x:x=='42',budget_microusd=10,max_candidate_cost_microusd=3)
  self.assertEqual((r.answer,r.candidates,r.spent_microusd,r.stopped_early),('42',2,5,True))
 async def test_hard_budget(self):
  values=iter([Candidate('a',4),Candidate('b',4)])
  r=await adaptive_sample(lambda:async_value(next(values)),lambda _:False,budget_microusd=5,max_candidate_cost_microusd=4,max_candidates=4)
  self.assertEqual((r.answer,r.candidates,r.spent_microusd),('a',1,4))
 async def test_no_dispatch_without_reservation(self):
  calls=[]
  async def sample(): calls.append(1); return Candidate('x',1)
  with self.assertRaises(RuntimeError):
   await adaptive_sample(sample,lambda _:False,budget_microusd=3,max_candidate_cost_microusd=4)
  self.assertEqual(calls,[])
 async def test_provider_cost_contract(self):
  with self.assertRaises(ValueError):
   await adaptive_sample(lambda:async_value(Candidate('x',5)),lambda _:False,budget_microusd=10,max_candidate_cost_microusd=4)
 async def test_zero_price_still_call_bounded(self):
  calls=[]
  async def sample():calls.append(1);return Candidate('x',0)
  r=await adaptive_sample(sample,lambda _:False,budget_microusd=0,max_candidate_cost_microusd=0,max_candidates=3)
  self.assertEqual((len(calls),r.spent_microusd),(3,0))
 async def test_empty_budget_fails(self):
  with self.assertRaises(RuntimeError): await adaptive_sample(lambda:async_value(Candidate('x',1)),lambda _:False,budget_microusd=0,max_candidate_cost_microusd=1)
 async def test_max_candidates_validation(self):
  with self.assertRaises(ValueError): await adaptive_sample(lambda:async_value(Candidate('x',1)),lambda _:False,budget_microusd=1,max_candidate_cost_microusd=1,max_candidates=9)
async def async_value(x):return x

import unittest
from dataclasses import replace
from backend.registry import ModelSpec
from backend.optimizer import Prediction,Constraints,Weights,optimize,NoFeasibleModel


def prediction(name, price=1000000, quality=.8, latency=20, risk=.1, **model_kw):
 return Prediction(ModelSpec(name,'mock',price,price,simulation=True,**model_kw),quality,latency,risk,100,'test fixture, not measured quality')

def constraints(**kw):
 return Constraints(**{'input_tokens':10,'output_tokens':10,'max_cost_microusd':100,'remaining_credits_microusd':100,'deadline_ms':100,**kw})

class OptimizerTests(unittest.TestCase):
 def test_modes_select_expected_tradeoffs(self):
  rows=[prediction('cheap',quality=.5),prediction('quality',price=3000000,quality=.99,latency=70),prediction('fast',price=2000000,latency=1)]
  for mode,expected in [('minimum_cost','cheap'),('maximum_quality','quality'),('minimum_latency','fast'),('strict_budget','quality')]:
   self.assertEqual(optimize(rows,constraints(),mode=mode).selected.model_id,expected)
 def test_credit_limit_excludes_best_quality(self):
  d=optimize([prediction('cheap'),prediction('expensive',price=3000000,quality=1)],constraints(remaining_credits_microusd=20),mode='maximum_quality')
  self.assertEqual(d.selected.model_id,'cheap');self.assertIn('remaining credits',d.rejected['expensive'])
 def test_each_hard_constraint(self):
  base=prediction('x')
  cases=[(replace(base,model=replace(base.model,available=False)),constraints(),'unavailable'),
         (base,constraints(allowed_models=frozenset()),'not allowed'),
         (base,constraints(capabilities=('json_schema',)),'unsupported capability'),
         (base,constraints(modalities=('image',)),'unsupported modality'),
         (replace(base,model=replace(base.model,context_window=19)),constraints(),'context limit'),
         (replace(base,max_output_tokens=9),constraints(),'output limit'),
         (base,constraints(max_cost_microusd=19),'request budget'),
         (base,constraints(deadline_ms=19),'estimated deadline')]
  for row,c,reason in cases:
   with self.subTest(reason=reason),self.assertRaises(NoFeasibleModel) as e:optimize([row],c)
   self.assertIn(reason,e.exception.rejected['x'])
 def test_frontier_and_normalization_invariance(self):
  rows=[prediction('a'),prediction('b',price=2000000,quality=.9)]
  d=optimize(rows,constraints())
  other=optimize(rows+[prediction('dominated',price=4000000,quality=.1,latency=90,risk=.9)],constraints())
  self.assertEqual(d.selected,other.selected)
  self.assertEqual(other.pareto_models,('a','b'))
  self.assertTrue(all(0<=r.normalized_cost<=1 and 0<=r.normalized_latency<=1 for r in other.ranking))
 def test_zero_budget_only_free_models(self):
  d=optimize([prediction('free',price=0),prediction('paid')],constraints(max_cost_microusd=0))
  self.assertEqual(d.selected.cost_microusd,0)
 def test_custom_weights_and_tie_break(self):
  rows=[prediction('b'),prediction('a')]
  self.assertEqual(optimize(rows,constraints(),mode='custom',weights=Weights(1,0,0,0)).selected.model_id,'a')
  with self.assertRaises(ValueError):optimize(rows,constraints(),mode='custom')
 def test_invalid_predictions_and_constraints(self):
  for value in [float('nan'),float('inf'),-1,True,1.01]:
   with self.subTest(value=value), self.assertRaises(ValueError):prediction('x',quality=value)
  with self.assertRaises(ValueError):constraints(deadline_ms=0)
  with self.assertRaises(ValueError):constraints(output_tokens=True)
  with self.assertRaises(ValueError):Weights(0,0,0,0)
  with self.assertRaises(ValueError):optimize([prediction('x'),prediction('x')],constraints())
  with self.assertRaises(ValueError):replace(prediction('x'),source='')
 def test_no_feasible_models_never_falls_back(self):
  with self.assertRaises(NoFeasibleModel):optimize([prediction('x')],constraints(remaining_credits_microusd=0))

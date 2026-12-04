import unittest
from evaluation.statistics import bootstrap_mean, paired_difference, pareto_frontier, replay

class StatisticsTests(unittest.TestCase):
    def test_constant_bootstrap(self):
        self.assertEqual(bootstrap_mean([1] * 10), [1, 1])
    def test_pairing(self):
        self.assertEqual(paired_difference([1, 0], [0, 0])['mean'], .5)
        with self.assertRaises(ValueError):
            paired_difference([1], [])
    def test_frontier(self):
        a = dict(quality=1, cost=1, latency=1)
        b = dict(quality=.5, cost=2, latency=2)
        c = dict(quality=.5, cost=.5, latency=.5)
        self.assertEqual(pareto_frontier([a,b,c]), [a,c])
    def test_missing_counterfactual(self):
        result = replay([dict(features={},outcomes={'cheap':1})], lambda _: 'strong')
        self.assertEqual(result['coverage'],0)
        self.assertEqual(result['missing_counterfactuals'],1)

if __name__ == '__main__':
    unittest.main()

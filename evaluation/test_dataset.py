import unittest
from evaluation.dataset import generate

class DatasetTests(unittest.TestCase):
    def test_unique_reproducible(self):
        first = list(generate(5000))
        self.assertEqual(len({r['id'] for r in first}), 5000)
        self.assertEqual(first, list(generate(5000)))
    def test_ground_truth(self):
        for row in generate(50):
            _, a, op, b = row['prompt'].split()
            a,b=int(a),int(b)
            expected = a+b if op=='+' else a-b if op=='-' else a*b
            self.assertEqual(str(expected),row['answer'])

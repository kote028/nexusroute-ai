import unittest

from backend.providers import MockProvider
from backend.semantic import semantic_prompt


class ArithmeticEquivalenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_reused_keys_have_identical_mock_answers(self):
        provider = MockProvider()
        answers = {}
        inputs = {}
        for lhs in (0, 1, 2, 100, 99999999):
            for rhs in (0, 1, 2, 100, 99999999):
                for operator in ("+", "-", "*"):
                    for prompt in (f"{lhs}{operator}{rhs}", f" Calculate {lhs:08} {operator} {rhs} ? "):
                        key = semantic_prompt(prompt)
                        self.assertIsNotNone(key)
                        answer = await provider.complete(prompt, 1)
                        self.assertEqual(answers.setdefault(key, answer), answer)
                        inputs[(lhs, operator, rhs)] = key
        self.assertEqual(len(answers), 55)
        for operator in ("+", "*"):
            self.assertEqual(inputs[(2, operator, 100)], inputs[(100, operator, 2)])
        self.assertNotEqual(inputs[(2, "-", 100)], inputs[(100, "-", 2)])

    def test_unsupported_requests_bypass_reuse(self):
        cases = (
            "What is 2+4?", "calculate 2+4", "Calculate  2+4", "Do not calculate 2+4",
            "2+4 in French", "2+4\nReturn JSON", "2+4+0", "-2+4", "2+(-4)", "2/4",
            "2.0+4", "100000000+4", "２+４", "2+4??", "", "mock-arithmetic-v1:2:+:4",
        )
        for text in cases:
            with self.subTest(text=text):
                self.assertIsNone(semantic_prompt(text))

    def test_operator_and_operand_changes_have_distinct_keys(self):
        expressions = ("2+4", "2-4", "2*4", "2+5", "1+5")
        self.assertEqual(len({semantic_prompt(text) for text in expressions}), len(expressions))

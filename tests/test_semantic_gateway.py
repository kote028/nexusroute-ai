import tempfile
import unittest

from backend.app import create_app
from backend.cache import ExactCache
from tests.test_backend import TestClient


class SemanticGatewayTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = create_app(directory.name + '/db', {'a': 'alpha', 'b': 'beta'})
        self.client = TestClient(self.app)

    def chat(self, text='12 + 8', *, key='a', **options):
        body = {'messages': [{'role': 'user', 'content': text}], 'semantic_cache': True, **options}
        return self.client.post('/v1/chat/completions', json=body,
                                headers={'Authorization': 'Bearer ' + key})

    def test_equivalent_request_gets_new_receipt_without_charge(self):
        first = self.chat().json()
        second = self.chat('Calculate 8+12?', budget_microusd=0).json()
        self.assertEqual(second['choices'][0]['message']['content'], '20')
        self.assertEqual(second['routing']['cache_kind'], 'semantic')
        self.assertTrue(second['routing']['cache_hit'])
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(second['usage']['total_tokens'], 0)
        self.assertEqual(self.app.state.ledger.summary('alpha')['spent_microusd'],
                         first['routing']['actual_cost_microusd'])

    def test_scopes_and_changed_intent(self):
        self.chat()
        for changes in ({'key': 'b'}, {'model': 'mock-strong'}, {'max_tokens': 1},
                        {'response_format': {'type': 'json_object'}},
                        {'text': '12 - 8'}, {'text': '12 + 9'},
                        {'semantic_cache': False, 'cache': True},
                        {'messages': [{'role': 'system', 'content': '12 + 8'}]},
                        {'messages': [{'role': 'user', 'content': '12 + 8'},
                                      {'role': 'user', 'content': ''}]}):
            with self.subTest(changes=changes):
                self.assertEqual(self.chat(budget_microusd=0, **changes).status_code, 402)

    def test_unrecognized_wording_bypasses_unless_exact_opted_in(self):
        question = 'Explain 12 + 8'
        result = self.chat(question).json()
        self.assertEqual(result['routing']['cache_kind'], 'bypass')
        self.assertEqual(self.chat(question, budget_microusd=0).status_code, 402)
        self.assertEqual(self.chat(question, cache=True).json()['routing']['cache_kind'], 'exact')
        self.assertTrue(self.chat(question, cache=True, budget_microusd=0).json()['routing']['cache_hit'])

    def test_expiration_and_authenticated_invalidation(self):
        now = [0]
        self.app.state.cache = ExactCache(clock=lambda: now[0], ttl_seconds=1)
        self.chat()
        now[0] = 1
        self.assertEqual(self.chat('8+12', budget_microusd=0).status_code, 402)
        self.chat()
        self.client.request('DELETE', '/api/cache', headers={'Authorization': 'Bearer a'})
        self.assertEqual(self.chat('8+12', budget_microusd=0).status_code, 402)

    def test_adaptive_caching_rejected(self):
        self.assertEqual(self.chat(compute_mode='adaptive', candidate_budget_microusd=1000).status_code, 400)

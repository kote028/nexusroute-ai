import tempfile
import unittest
from unittest.mock import patch

from backend.app import create_app
from tests.test_backend import TestClient


class CacheObservabilityTests(unittest.TestCase):
    def test_ttl_and_metrics_through_gateway(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            'os.environ', NEXUS_CACHE_TTL_SECONDS='2.5', NEXUS_METRICS_TOKEN='scraper'
        ):
            app = create_app(directory + '/db', {'client': 'tenant'})
            client = TestClient(app)
            now = [10.0]
            app.state.cache.clock = lambda: now[0]
            headers = {'Authorization': 'Bearer client'}
            body = {'messages': [{'role': 'user', 'content': '2+2'}], 'cache': True}
            def call():
                result = client.post('/v1/chat/completions', json=body, headers=headers)
                self.assertEqual(result.status_code, 200)
                return result.json()['routing']['cache_hit']

            self.assertFalse(call())
            now[0] += 2.49
            self.assertTrue(call())
            now[0] += 0.02
            self.assertFalse(call())
            self.assertEqual(client.get('/metrics', headers=headers).status_code, 403)
            response = client.get('/metrics', headers={'Authorization': 'Bearer scraper'})
            self.assertEqual(response.status_code, 200)
            self.assertIn('nexus_cache_lookups_total{result="hit"} 1\n', response.text)
            self.assertIn('nexus_cache_lookups_total{result="miss"} 2\n', response.text)
            self.assertIn('nexus_cache_entries 1\n', response.text)
            self.assertRegex(response.text, r'nexus_cache_payload_bytes [1-9]\d*\n')

"""Replay committed receipts persisted by versions before each cache flag existed."""
import hashlib
import json
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from backend.app import create_app
from tests.test_backend import TestClient


class CacheCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app(self.tmp.name + "/db", {"test": "tenant"})
        self.client = TestClient(self.app)
        self.messages = [{"role": "user", "content": "2+3"}]

    def seed(self, key, *, exact_cache_field=None):
        # Preserve the serialized field order and defaults of deployed versions.
        old_request = dict(messages=self.messages, model="auto", routing_mode="balanced",
                           max_tokens=256, budget_microusd=10000, stream=False,
                           compute_mode="single", candidate_budget_microusd=0,
                           max_candidates=3, response_format=None)
        if exact_cache_field is not None:
            old_request["cache"] = exact_cache_field
        payload = json.dumps(old_request, separators=(",", ":"))
        fingerprint = hashlib.sha256(payload.encode()).hexdigest()
        ledger = self.app.state.ledger
        receipt_id, _ = ledger.reserve("tenant", key, fingerprint, 4)
        receipt = {"id": receipt_id, "choices": [{"message": {"content": "5"}}]}
        ledger.finish(receipt_id, 4, json.dumps(receipt))
        return receipt

    def send(self, key, **options):
        return self.client.post(
            "/v1/chat/completions", json={"messages": self.messages, **options},
            headers={"Authorization": "Bearer test", "Idempotency-Key": key},
        )

    def test_replay_pre_exact_cache_receipt(self):
        receipt = self.seed("legacy")
        with patch("backend.app.MockProvider.complete", new_callable=AsyncMock) as provider:
            self.assertEqual(self.send("legacy").json(), receipt)
            self.assertEqual(self.send("legacy", cache=False, semantic_cache=False).json(), receipt)
            self.assertEqual(self.send("legacy", cache=True).status_code, 409)
            self.assertEqual(self.send("legacy", semantic_cache=True).status_code, 409)
            self.assertEqual(self.send("legacy", max_tokens=24).status_code, 409)
            provider.assert_not_awaited()
        self.assertEqual(self.app.state.ledger.summary("tenant")["spent_microusd"], 4)

    def test_replay_pre_semantic_cache_receipts(self):
        for exact in (False, True):
            key = str(exact)
            receipt = self.seed(key, exact_cache_field=exact)
            with self.subTest(exact=exact), patch.object(self.app.state.cache_flights, "lookup",
                    side_effect=AssertionError("receipt replay reached cache admission")):
                self.assertEqual(self.send(key, cache=exact).json(), receipt)
                self.assertEqual(self.send(key, cache=not exact).status_code, 409)
                self.assertEqual(self.send(key, cache=exact, semantic_cache=True).status_code, 409)
        self.assertEqual(self.app.state.ledger.summary("tenant")["spent_microusd"], 8)

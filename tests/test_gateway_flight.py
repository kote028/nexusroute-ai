import asyncio
import tempfile
import unittest
from unittest.mock import patch

import httpx

from backend.app import create_app
from backend.cache_flight import CacheFlights


class GatewayFlightTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = create_app(directory.name + '/db', {'a': 'alice', 'b': 'bob'})
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url='http://test')
        self.addAsyncCleanup(self.client.aclose)
        self.started = asyncio.Event()
        self.release = asyncio.Event()
        self.calls = 0

        async def provider(prompt, max_tokens):
            self.calls += 1
            answer = f'dispatch {self.calls}'
            if self.calls == 1:
                self.started.set()
                await self.release.wait()
            return answer

        self.enterContext(patch('backend.app.MockProvider.complete', side_effect=provider))

    async def chat(self, text='2+1', *, tenant='a', **options):
        return await self.client.post('/v1/chat/completions',
            headers={'Authorization': 'Bearer ' + tenant},
            json={'messages': [{'role': 'user', 'content': text}], 'cache': True, **options})

    async def leader(self, **options):
        task = asyncio.create_task(self.chat(**options))
        await asyncio.wait_for(self.started.wait(), 1)
        return task

    async def wait_for_queue(self, expected):
        async with asyncio.timeout(1):
            while self.app.state.cache_flights.waiters != expected:
                await asyncio.sleep(0)

    async def test_semantic_and_exact_followers_pay_only_once(self):
        for semantic in (False, True):
            with self.subTest(semantic=semantic):
                self.calls = 0
                self.started.clear()
                self.release.clear()
                leader = await self.leader(semantic_cache=semantic)
                followers = [asyncio.create_task(self.chat('1+2' if semantic else '2+1',
                    semantic_cache=semantic, budget_microusd=0)) for _ in range(8)]
                await self.wait_for_queue(8)
                self.release.set()
                responses = await asyncio.gather(leader, *followers)
                self.assertTrue(all(r.status_code == 200 for r in responses))
                results = [r.json() for r in responses]
                self.assertEqual(self.calls, 1)
                self.assertEqual(len({r['id'] for r in results}), 9)
                self.assertFalse(results[0]['routing']['cache_hit'])
                self.assertTrue(all(r['routing']['cache_hit'] and r['usage']['total_tokens'] == 0
                                    for r in results[1:]))

    async def test_cancelling_waiter_releases_queue_slot(self):
        self.app.state.cache_flights = CacheFlights(max_active=1, max_waiters=1)
        leader = await self.leader()
        waiter = asyncio.create_task(self.chat())
        await self.wait_for_queue(1)
        self.assertEqual((await self.chat()).status_code, 429)
        self.assertEqual((await self.chat(tenant='b')).status_code, 429)
        waiter.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        replacement = asyncio.create_task(self.chat(budget_microusd=0))
        await self.wait_for_queue(1)
        self.release.set()
        self.assertEqual((await leader).status_code, 200)
        self.assertEqual((await replacement).status_code, 200)
        self.assertEqual(self.calls, 1)
        self.assertEqual((await self.chat(tenant='b')).status_code, 200)

    async def test_cancelled_owner_rolls_back_before_successor(self):
        leader = await self.leader()
        waiter = asyncio.create_task(self.chat())
        await self.wait_for_queue(1)
        leader.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await leader
        result = (await waiter).json()
        self.assertFalse(result['routing']['cache_hit'])
        self.assertEqual(self.app.state.ledger.summary('alice')['spent_microusd'],
                         result['routing']['actual_cost_microusd'])
        self.assertEqual(self.calls, 2)

    async def test_invalidation_starts_new_flight_and_other_tenants_are_independent(self):
        old = await self.leader()
        self.assertEqual((await self.chat(tenant='b')).status_code, 200)
        response = await self.client.delete('/api/cache', headers={'Authorization': 'Bearer a'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual((await self.chat()).status_code, 200)
        self.assertEqual(self.calls, 3)
        self.release.set()
        self.assertEqual((await old).status_code, 200)
        hit = (await self.chat(budget_microusd=0)).json()
        self.assertTrue(hit['routing']['cache_hit'])
        self.assertEqual(hit['choices'][0]['message']['content'], 'dispatch 3')

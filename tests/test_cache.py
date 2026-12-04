import asyncio
import unittest
from backend.cache import ExactCache, CacheBusy, response_key


def key(tenant='a', **changes):
    args=dict(tenant=tenant, permission_scope=['read'], model='mock-small',
              response_settings={'temperature':0,'model_revision':'v1'},prompt_version='v1',
              messages=[{'role':'user','content':'secret prompt'}])
    args.update(changes)
    return response_key(**args)


class CacheTests(unittest.TestCase):
    def test_key_isolation_and_stability(self):
        original=key()
        self.assertEqual(original,key(response_settings={'model_revision':'v1','temperature':0}))
        for changed in [key('b'),key(permission_scope=['admin']),key(model='other'),key(prompt_version='v2'),
                        key(response_settings={'temperature':1}),key(messages=[])]:
            self.assertNotEqual(original,changed)
        self.assertNotIn('secret',repr(original))
    def test_ttl_lru_copies_and_invalidation(self):
        now=[0];cache=ExactCache(max_entries=2,clock=lambda:now[0],ttl_seconds=5)
        value={'nested':[1]};cache.put(key(),value);value['nested'].append(2)
        fetched=cache.get(key());fetched['nested'].append(3)
        self.assertEqual(cache.get(key()),{'nested':[1]})
        cache.put(key('b'),{});cache.get(key());cache.put(key('c'),{})
        self.assertIsNone(cache.get(key('b')))
        cache.invalidate_tenant('a');self.assertIsNone(cache.get(key()));self.assertEqual(cache.get(key('c')), {})
        now[0]=5;self.assertIsNone(cache.get(key('c')));self.assertEqual(cache.stats()['stored_bytes'],0)
    def test_byte_bound(self):
        cache=ExactCache(max_bytes=20)
        self.assertFalse(cache.put(key(),{'text':'x'*30}))
        cache.put(key(),{'v':1});cache.put(key('b'),{'v':2});cache.put(key('c'),{'v':3})
        self.assertLessEqual(cache.stats()['stored_bytes'],20)
        self.assertIsNone(cache.get(key()))


class SingleFlightTests(unittest.IsolatedAsyncioTestCase):
    async def test_waiter_cancellation_and_copy(self):
        cache=ExactCache();started=asyncio.Event();release=asyncio.Event();calls=[]
        async def work():
            calls.append(1);started.set();await release.wait();return {'value':[]}
        first=asyncio.create_task(cache.get_or_compute(key(),work));await started.wait()
        second=asyncio.create_task(cache.get_or_compute(key(),work));await asyncio.sleep(0)
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):await first
        release.set();value=await second;value['value'].append(1)
        self.assertEqual(await cache.get_or_compute(key(),work),{'value':[]})
        self.assertEqual(len(calls),1)
    async def test_invalidation_during_flight(self):
        cache=ExactCache();started=asyncio.Event();release=asyncio.Event()
        async def old():started.set();await release.wait();return {'value':'old'}
        old_waiter=asyncio.create_task(cache.get_or_compute(key(),old));await started.wait()
        cache.invalidate_tenant('a')
        async def new():return {'value':'new'}
        self.assertEqual(await cache.get_or_compute(key(),new),{'value':'new'})
        release.set();await old_waiter
        self.assertEqual(cache.get(key()),{'value':'new'})
    async def test_failure_retries_and_inflight_bound(self):
        cache=ExactCache(max_inflight=1);started=asyncio.Event();release=asyncio.Event()
        async def fail():started.set();await release.wait();raise RuntimeError('failure')
        waiter=asyncio.create_task(cache.get_or_compute(key(),fail));await started.wait()
        with self.assertRaises(CacheBusy):await cache.get_or_compute(key('b'),fail)
        release.set()
        with self.assertRaises(RuntimeError):await waiter
        async def ok():return {'ok':True}
        self.assertEqual(await cache.get_or_compute(key(),ok),{'ok':True})
    async def test_tenants_do_not_share_work(self):
        cache=ExactCache();calls=[]
        async def work():calls.append(1);await asyncio.sleep(0);return {}
        await asyncio.gather(cache.get_or_compute(key(),work),cache.get_or_compute(key('b'),work))
        self.assertEqual(len(calls),2)

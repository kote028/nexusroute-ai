"""Process-local exact JSON response cache and async request coalescing.

No semantic similarity or distributed guarantees. Callers must derive tenant and
permission scope from authenticated server state, and include *all* response
settings (including model configuration/version) in the key. TTL is monotonic.
Never cache paid billing/idempotency state here. Invalidation prevents in-flight
work from repopulating cache, but does not revoke results from existing waiters.
"""
import asyncio
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json
import math
import time


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def _digest(value):
    return hashlib.sha256(_json(value)).hexdigest()


@dataclass(frozen=True)
class CacheKey:
    tenant_digest: str
    request_digest: str


def response_key(*, tenant, permission_scope, model, response_settings,
                 prompt_version, messages):
    """Stable hash; CacheKey contains neither prompt text nor raw tenant identity."""
    for name, value in [('tenant', tenant), ('model', model), ('prompt_version', prompt_version)]:
        if not isinstance(value, str) or not value:
            raise ValueError(f'{name} must be nonempty text')
    if not isinstance(response_settings, dict):
        raise ValueError('response_settings must be a dictionary')
    if not isinstance(messages, list):
        raise ValueError('messages must be a list')
    return CacheKey(_digest(tenant), _digest({'tenant': tenant, 'permissions': permission_scope,
                    'model': model, 'settings': response_settings, 'prompt_version': prompt_version,
                    'messages': messages}))


class CacheBusy(RuntimeError):
    pass


class ExactCache:
    """Bounded LRU bytes storage; use on one event loop, not across threads.

Values must be JSON objects. Serialized storage returns independent copies.
A miss is None. Oversize entries are returned to callers but not retained.
"""
    def __init__(self, *, max_entries=256, max_bytes=4*1024*1024, ttl_seconds=60,
                 max_inflight=32, clock=time.monotonic):
        for name, value in [('max_entries', max_entries), ('max_bytes', max_bytes), ('max_inflight', max_inflight)]:
            if type(value) is not int or value <= 0:
                raise ValueError(f'{name} must be a positive integer')
        if type(ttl_seconds) not in (int, float) or not math.isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise ValueError('ttl_seconds must be finite and positive')
        self.max_entries, self.max_bytes, self.ttl = max_entries, max_bytes, ttl_seconds
        self.max_inflight, self.clock = max_inflight, clock
        self._entries = OrderedDict()
        self._bytes = 0
        self._inflight = {}
        self._running = set()
        self._generation = 0
        self._hits = 0
        self._misses = 0

    def _remove(self, key):
        entry = self._entries.pop(key, None)
        if entry is not None:
            self._bytes -= len(entry[1])

    def _expire(self):
        now = self.clock()
        for key, (expires, _) in list(self._entries.items()):
            if expires <= now:
                self._remove(key)

    def get(self, key):
        self._expire()
        entry = self._entries.get(key)
        if entry is None:
            self._misses += 1
            return None
        self._hits += 1
        self._entries.move_to_end(key)
        return json.loads(entry[1])

    def put(self, key, value):
        if not isinstance(key, CacheKey):
            raise ValueError('CacheKey required')
        if not isinstance(value, dict):
            raise ValueError('Cache values must be JSON objects')
        encoded = _json(value)
        self._expire()
        self._remove(key)
        if len(encoded) > self.max_bytes:
            return False
        while self._entries and (len(self._entries) >= self.max_entries or self._bytes + len(encoded) > self.max_bytes):
            self._remove(next(iter(self._entries)))
        self._entries[key] = (self.clock() + self.ttl, encoded)
        self._bytes += len(encoded)
        return True

    def invalidate_tenant(self, tenant):
        digest = _digest(tenant)
        self._generation += 1
        for key in list(self._entries):
            if key.tenant_digest == digest:
                self._remove(key)
        # Existing callers retain their task; new callers must not join stale work.
        for key in list(self._inflight):
            if key.tenant_digest == digest:
                del self._inflight[key]

    def stats(self):
        self._expire()
        return {'entries': len(self._entries), 'stored_bytes': self._bytes,
                'inflight': len(self._running), 'hits': self._hits, 'misses': self._misses}

    def prometheus(self):
        stats = self.stats()
        return (
            '# TYPE nexus_cache_lookups_total counter\n'
            f'nexus_cache_lookups_total{{result="hit"}} {stats["hits"]}\n'
            f'nexus_cache_lookups_total{{result="miss"}} {stats["misses"]}\n'
            '# TYPE nexus_cache_entries gauge\n'
            f'nexus_cache_entries {stats["entries"]}\n'
            '# TYPE nexus_cache_payload_bytes gauge\n'
            f'nexus_cache_payload_bytes {stats["stored_bytes"]}\n'
        )

    async def get_or_compute(self, key, factory):
        if not isinstance(key, CacheKey):
            raise ValueError('CacheKey required')
        cached = self.get(key)
        if cached is not None:
            return cached
        task = self._inflight.get(key)
        if task is None:
            if len(self._running) >= self.max_inflight:
                raise CacheBusy('Too many in-flight cache computations')
            generation = self._generation
            async def compute():
                value = await factory()
                if not isinstance(value, dict):
                    raise ValueError('Cache values must be JSON objects')
                encoded = _json(value)
                if generation == self._generation:
                    self.put(key, json.loads(encoded))
                return encoded
            task = asyncio.create_task(compute())
            self._inflight[key] = task
            self._running.add(task)
            def finished(completed):
                self._running.discard(completed)
                if self._inflight.get(key) is completed:
                    del self._inflight[key]
                if not completed.cancelled():
                    completed.exception()  # Retrieve errors even when all waiters cancel.
            task.add_done_callback(finished)
        # Cancelling a waiter never cancels shared computation or other callers.
        return json.loads(await asyncio.shield(task))

"""Bounded in-process coordination of gateway cache misses on one event loop."""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from .cache import CacheBusy


@dataclass
class _Gate:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    users: int = 0


class CacheFlights:
    def __init__(self, max_active=32, max_waiters=128):
        if type(max_active) is not int or max_active < 1:
            raise ValueError('max_active must be a positive integer')
        if type(max_waiters) is not int or max_waiters < 0:
            raise ValueError('max_waiters must be a nonnegative integer')
        self.max_active = max_active
        self.max_waiters = max_waiters
        self._gates = {}
        self.waiters = 0

    async def lookup(self, cache, key, epoch, request_stack):
        """Keep the miss owner claim through ledger reconciliation and publication."""
        flight = (key, epoch)
        waiting = flight in self._gates
        if not waiting:
            value = cache.get(key)
            if value is not None:
                return value
        await request_stack.enter_async_context(self._claim(flight))
        return cache.get(key) if waiting else None

    @asynccontextmanager
    async def _claim(self, flight):
        gate = self._gates.get(flight)
        waiting = gate is not None
        if gate is None:
            if len(self._gates) >= self.max_active:
                raise CacheBusy('Cache computation capacity exceeded')
            gate = self._gates[flight] = _Gate()
        elif self.waiters >= self.max_waiters:
            raise CacheBusy('Cache waiting capacity exceeded')
        gate.users += 1
        if waiting:
            self.waiters += 1
        try:
            try:
                await gate.lock.acquire()
            finally:
                if waiting:
                    self.waiters -= 1
            try:
                yield
            finally:
                gate.lock.release()
        finally:
            gate.users -= 1
            if not gate.users:
                del self._gates[flight]

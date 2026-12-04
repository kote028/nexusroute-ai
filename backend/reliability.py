"""Bounded local reliability primitives; no billing or paid-provider dispatch.

Retries/fallback require explicitly marked retry-safe mock operations. A timeout
cannot establish that a remote paid request was not billed. Breakers are process
local, confined to one asyncio event loop; they are not distributed health state.
"""
import asyncio
import math
import random
import time
from dataclasses import dataclass
from typing import Awaitable, Callable, Generic, TypeVar

T = TypeVar('T')


class TransientError(Exception):
    """An adapter explicitly classifies a recoverable failure."""


class CircuitOpen(TransientError):
    pass


class DeadlineExceeded(TimeoutError):
    pass


class CircuitBreaker:
    def __init__(self, threshold=3, recovery_seconds=30.0, clock=time.monotonic):
        if type(threshold) is not int or threshold < 1:
            raise ValueError('threshold must be a positive integer')
        if not math.isfinite(recovery_seconds) or recovery_seconds <= 0:
            raise ValueError('recovery must be finite and positive')
        self.threshold, self.recovery_seconds, self.clock = threshold, recovery_seconds, clock
        self.failures = 0
        self.opened_at = None
        self.probing = False

    @property
    def state(self):
        if self.opened_at is None:
            return 'closed'
        return 'half_open' if self.clock() - self.opened_at >= self.recovery_seconds else 'open'

    def acquire(self):
        if self.state == 'open' or self.probing:
            raise CircuitOpen('Provider circuit unavailable')
        probe = self.state == 'half_open'
        if probe:
            self.probing = True
        return probe

    def success(self, probe):
        # A previously in-flight ordinary request must not close an open circuit.
        if probe or self.opened_at is None:
            self.failures = 0
            self.opened_at = None
        if probe:
            self.probing = False

    def failure(self, probe):
        self.failures += 1
        if probe or (self.opened_at is None and self.failures >= self.threshold):
            self.opened_at = self.clock()
        if probe:
            self.probing = False

    def abandon(self, probe):
        if probe:
            self.probing = False


@dataclass(frozen=True)
class Operation(Generic[T]):
    name: str
    call: Callable[[], Awaitable[T]]
    breaker: CircuitBreaker
    timeout: float = 5.0
    mock: bool = False
    retry_safe: bool = False


class Executor:
    def __init__(self, max_calls=3, deadline_seconds=10.0, base_delay=0.1,
                 max_delay=1.0, clock=time.monotonic, sleep=asyncio.sleep,
                 jitter=random.random):
        if type(max_calls) is not int or not 1 <= max_calls <= 32:
            raise ValueError('max_calls must be between 1 and 32')
        for value in (deadline_seconds, base_delay, max_delay):
            if not math.isfinite(value) or value <= 0:
                raise ValueError('durations must be finite and positive')
        self.max_calls, self.deadline_seconds = max_calls, deadline_seconds
        self.base_delay, self.max_delay = base_delay, max_delay
        self.clock, self.sleep, self.jitter = clock, sleep, jitter

    async def run(self, operations: list[Operation[T]]) -> T:
        if not operations or len(operations) > 32:
            raise ValueError('one to 32 operations required')
        if any(not math.isfinite(op.timeout) or op.timeout <= 0 for op in operations):
            raise ValueError('operation timeout must be finite and positive')
        repeatable = all(op.mock and op.retry_safe for op in operations)
        if len(operations) > 1 and not repeatable:
            raise ValueError('fallback restricted to retry-safe mocks')
        limit = self.max_calls if repeatable else 1
        deadline = self.clock() + self.deadline_seconds
        last = None
        # Real event-loop deadline also bounds injected sleeps and callback work.
        try:
            async with asyncio.timeout(self.deadline_seconds):
                for attempt in range(limit):
                    remaining = deadline - self.clock()
                    if remaining <= 0:
                        raise DeadlineExceeded('Request deadline exceeded')
                    op = operations[min(attempt, len(operations) - 1)]
                    try:
                        probe = op.breaker.acquire()
                    except CircuitOpen as exc:
                        last = exc
                    else:
                        try:
                            result = await asyncio.wait_for(op.call(), min(op.timeout, remaining))
                        except (TransientError, TimeoutError) as exc:
                            op.breaker.failure(probe)
                            last = exc
                        except BaseException:
                            op.breaker.abandon(probe)
                            raise
                        else:
                            op.breaker.success(probe)
                            return result
                    if attempt + 1 < limit:
                        fraction = self.jitter()
                        if not math.isfinite(fraction) or not 0 <= fraction <= 1:
                            raise ValueError('jitter must return a fraction in [0, 1]')
                        delay = min(self.max_delay, self.base_delay * 2 ** attempt) * fraction
                        if delay >= deadline - self.clock():
                            raise DeadlineExceeded('Insufficient time for retry')
                        await self.sleep(delay)
        except TimeoutError as exc:
            raise DeadlineExceeded('Request deadline exceeded') from exc
        assert last is not None
        raise last

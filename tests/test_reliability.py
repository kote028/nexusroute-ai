import asyncio
import unittest
from backend.reliability import CircuitBreaker, CircuitOpen, DeadlineExceeded, Executor, Operation, TransientError


class ReliabilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_retry_bound_and_jitter(self):
        calls, delays = [], []
        async def fail():
            calls.append(1)
            raise TransientError('offline')
        async def sleep(delay): delays.append(delay)
        op = Operation('mock', fail, CircuitBreaker(threshold=10), mock=True, retry_safe=True)
        with self.assertRaises(TransientError):
            await Executor(max_calls=3, sleep=sleep, jitter=lambda: .5).run([op])
        self.assertEqual(len(calls), 3)
        self.assertEqual(delays, [.05, .1])

    async def test_fallback(self):
        async def fail(): raise TransientError()
        async def ok(): return 'answer'
        ops = [Operation('a', fail, CircuitBreaker(), mock=True, retry_safe=True),
               Operation('b', ok, CircuitBreaker(), mock=True, retry_safe=True)]
        self.assertEqual(await Executor(jitter=lambda: 0).run(ops), 'answer')

    async def test_no_paid_retry_or_fallback(self):
        calls = []
        async def fail():
            calls.append(1)
            raise TransientError()
        op = Operation('paid', fail, CircuitBreaker())
        with self.assertRaises(TransientError): await Executor().run([op])
        self.assertEqual(len(calls), 1)
        with self.assertRaises(ValueError): await Executor().run([op, op])
        self.assertEqual(len(calls), 1)

    async def test_cancel_not_retried(self):
        calls = []
        async def cancel():
            calls.append(1)
            raise asyncio.CancelledError()
        breaker = CircuitBreaker()
        with self.assertRaises(asyncio.CancelledError):
            await Executor().run([Operation('mock', cancel, breaker, mock=True, retry_safe=True)])
        self.assertEqual(len(calls), 1)
        self.assertEqual(breaker.failures, 0)

    async def test_permanent_error_not_retried(self):
        async def bad(): raise ValueError('invalid')
        with self.assertRaises(ValueError):
            await Executor().run([Operation('mock', bad, CircuitBreaker(), mock=True, retry_safe=True)])

    async def test_timeout_cancels_operation(self):
        cancelled = asyncio.Event()
        async def hang():
            try: await asyncio.Event().wait()
            finally: cancelled.set()
        with self.assertRaises(TimeoutError):
            await Executor(max_calls=1).run([Operation('mock', hang, CircuitBreaker(), timeout=.01)])
        self.assertTrue(cancelled.is_set())

    async def test_deadline_includes_backoff(self):
        now = [0.0]
        async def fail(): raise TransientError()
        async def sleep(delay): now[0] += delay
        with self.assertRaises(DeadlineExceeded):
            await Executor(deadline_seconds=.1, clock=lambda:now[0], sleep=sleep, jitter=lambda:1).run(
                [Operation('mock', fail, CircuitBreaker(), mock=True, retry_safe=True)])

    async def test_breaker_recovery_single_probe(self):
        now = [0.0]
        b = CircuitBreaker(threshold=1, recovery_seconds=2, clock=lambda:now[0])
        b.failure(b.acquire())
        self.assertEqual(b.state, 'open')
        with self.assertRaises(CircuitOpen): b.acquire()
        now[0] = 2
        probe = b.acquire()
        with self.assertRaises(CircuitOpen): b.acquire()
        b.abandon(probe)
        b.success(b.acquire())
        self.assertEqual(b.state, 'closed')

    async def test_invalid_limits(self):
        for kwargs in ({'max_calls':0}, {'deadline_seconds':float('nan')}, {'max_calls':True}):
            with self.assertRaises(ValueError): Executor(**kwargs)
        with self.assertRaises(ValueError): await Executor().run([])

    async def test_inflight_success_does_not_close_open_circuit(self):
        b = CircuitBreaker(threshold=1)
        first, second = b.acquire(), b.acquire()
        b.failure(first)
        b.success(second)
        self.assertEqual(b.state, 'open')

    async def test_cancel_releases_half_open_probe(self):
        now = [0.0]
        b = CircuitBreaker(threshold=1, recovery_seconds=1, clock=lambda:now[0])
        b.failure(b.acquire())
        now[0] = 1
        async def cancel(): raise asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await Executor().run([Operation('mock', cancel, b)])
        self.assertTrue(b.acquire())

    async def test_open_circuit_falls_back_without_dispatch(self):
        b = CircuitBreaker(threshold=1)
        b.failure(b.acquire())
        async def unexpected(): self.fail('open circuit dispatched')
        async def ok(): return 'fallback'
        result = await Executor(jitter=lambda:0).run([
            Operation('open', unexpected, b, mock=True, retry_safe=True),
            Operation('backup', ok, CircuitBreaker(), mock=True, retry_safe=True)])
        self.assertEqual(result, 'fallback')

import unittest
from backend.limits import BodyLimit

class LimitsTests(unittest.IsolatedAsyncioTestCase):
    async def check(self, chunks, expected):
        called=[]; sent=[]
        async def app(scope, receive, send):
            called.append((await receive())['body'])
            await send({'type':'http.response.start','status':200})
        messages=iter([{'type':'http.request','body':chunk,'more_body':i<len(chunks)-1} for i,chunk in enumerate(chunks)])
        async def receive(): return next(messages)
        async def send(message): sent.append(message)
        await BodyLimit(app,maximum=4)({'type':'http'},receive,send)
        self.assertEqual(sent[0]['status'],expected)
        self.assertEqual(called, [b''.join(chunks)] if expected==200 else [])
    async def test_chunked_limit(self): await self.check([b'123',b'45'],413)
    async def test_exact_limit(self): await self.check([b'12',b'34'],200)

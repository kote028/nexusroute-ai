import asyncio
import json
import unittest
import httpx
from backend.adapters import AdapterError
from backend.openai_stream import OpenAIStreamProvider


def event(value):
    return ('data: ' + json.dumps(value, ensure_ascii=False) + '\r\n\r\n').encode()


def success():
    return (b': ping\r\n\r\n' + event({'choices':[{'index':0,'delta':{'content':'hello ☀'},'finish_reason':None}]})
            + event({'choices':[{'index':0,'delta':{},'finish_reason':'stop'}]})
            + event({'choices':[],'usage':{'prompt_tokens':3,'completion_tokens':2}})
            + b'data: [DONE]\r\n\r\n')


class Chunks(httpx.AsyncByteStream):
    def __init__(self, body, block=False): self.body=body; self.closed=False; self.block=block
    async def __aiter__(self):
        for i in range(0,len(self.body),3): yield self.body[i:i+3]
        if self.block: await asyncio.Event().wait()
    async def aclose(self): self.closed=True


class StreamTests(unittest.IsolatedAsyncioTestCase):
    def provider(self, body, status=200, block=False):
        stream=Chunks(body,block)
        def handler(req):
            payload=json.loads(req.content)
            self.assertEqual(payload['stream_options'],{'include_usage':True})
            self.assertEqual(req.headers['authorization'],'Bearer secret')
            return httpx.Response(status,headers={'content-type':'text/event-stream'},stream=stream)
        return OpenAIStreamProvider('secret',transport=httpx.MockTransport(handler)),stream
    async def collect(self, provider):
        return [e async for e in provider.stream([{'role':'user','content':'test'}],'model')]
    async def test_fragmented_unicode_and_usage(self):
        provider,stream=self.provider(success())
        try:
            events=await self.collect(provider)
            self.assertEqual(events[0].text,'hello ☀')
            self.assertEqual((events[1].input_tokens,events[1].output_tokens),(3,2))
            self.assertEqual(events[1].finish_reason,'stop')
            self.assertTrue(stream.closed)
        finally: await provider.aclose()
    async def test_missing_usage(self):
        provider,stream=self.provider(b'data: [DONE]\n\n')
        try:
            with self.assertRaises(AdapterError): await self.collect(provider)
            self.assertTrue(stream.closed)
        finally: await provider.aclose()
    async def test_missing_done(self):
        provider,stream=self.provider(success().replace(b'data: [DONE]\r\n\r\n',b''))
        try:
            with self.assertRaises(AdapterError): await self.collect(provider)
        finally: await provider.aclose()
    async def test_malformed_sanitized(self):
        provider,stream=self.provider(b'data: secret-not-json\n\n')
        try:
            with self.assertRaises(AdapterError) as context: await self.collect(provider)
            self.assertNotIn('secret',str(context.exception))
        finally: await provider.aclose()
    async def test_upstream_error_sanitized(self):
        provider,stream=self.provider(event({'error':{'message':'secret'}}))
        try:
            with self.assertRaises(AdapterError) as context: await self.collect(provider)
            self.assertNotIn('secret',str(context.exception))
        finally: await provider.aclose()
    async def test_cancel_closes_response(self):
        provider,stream=self.provider(b': keepalive\n\n',block=True)
        try:
            task=asyncio.create_task(self.collect(provider))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError): await task
            self.assertTrue(stream.closed)
        finally: await provider.aclose()
    async def test_deadline_closes_response(self):
        provider,stream=self.provider(b': keepalive\n\n',block=True)
        provider.deadline=0.01
        try:
            with self.assertRaisesRegex(AdapterError,'billing outcome unknown'):
                await self.collect(provider)
            self.assertTrue(stream.closed)
        finally: await provider.aclose()
    async def test_usage_boolean_rejected(self):
        body=success().replace(b'"prompt_tokens": 3',b'"prompt_tokens": true')
        provider,stream=self.provider(body)
        try:
            with self.assertRaises(AdapterError): await self.collect(provider)
        finally: await provider.aclose()
    async def test_origin_rejected(self):
        with self.assertRaises(ValueError): OpenAIStreamProvider('secret',base_url='http://localhost:8000')
    async def test_redirection_rejected(self):
        provider,stream=self.provider(b'',status=302)
        try:
            with self.assertRaisesRegex(AdapterError,'302'): await self.collect(provider)
        finally: await provider.aclose()
    async def test_oversize_frame(self):
        provider,stream=self.provider(b'data: '+b'a'*262145)
        try:
            with self.assertRaises(AdapterError): await self.collect(provider)
        finally: await provider.aclose()

import asyncio
import json
import unittest
import httpx
from backend.ollama import OllamaProvider
from backend.adapters import AdapterError

MESSAGES=[{'role':'user','content':'hello'}]
FINAL={'message':{'content':'!'},'done':True,'done_reason':'stop','prompt_eval_count':2,'eval_count':3}

class Fragments(httpx.AsyncByteStream):
 def __init__(self,parts): self.parts=parts; self.closed=False
 async def __aiter__(self):
  for part in self.parts: yield part
 async def aclose(self): self.closed=True

class OllamaTests(unittest.IsolatedAsyncioTestCase):
 async def test_complete_payload_and_usage(self):
  def handle(req):
   data=json.loads(req.content)
   self.assertEqual((data['stream'],data['options']['num_predict'],data['format']),(False,12,'json'))
   return httpx.Response(200,json=FINAL)
  p=OllamaProvider(transport=httpx.MockTransport(handle))
  try:
   r=await p.complete(MESSAGES,'qwen:test',12,'json')
   self.assertEqual((r.text,r.input_tokens,r.output_tokens),('!',2,3))
  finally: await p.aclose()
 async def test_fragmented_stream(self):
  raw=(json.dumps({'message':{'content':'hi'},'done':False})+'\n'+json.dumps(FINAL)+'\n').encode()
  stream=Fragments([raw[:7],raw[7:50],raw[50:]])
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,stream=stream)))
  try:
   events=[e async for e in p.stream(MESSAGES,'m')]
   self.assertEqual(''.join(e.text for e in events),'hi!')
   self.assertEqual(events[-1].result.text,'hi!')
   self.assertTrue(stream.closed)
  finally:await p.aclose()
 async def test_truncated_stream(self):
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,content=b'{"message":{"content":"x"},"done":false}\n')))
  try:
   with self.assertRaises(AdapterError): [e async for e in p.stream(MESSAGES,'m')]
  finally:await p.aclose()
 async def test_missing_usage(self):
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,json={'message':{'content':'x'},'done':True})))
  try:
   with self.assertRaises(AdapterError):await p.complete(MESSAGES,'m')
  finally:await p.aclose()
 async def test_error_is_sanitized(self):
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,json={'error':'secret prompt'})))
  try:
   with self.assertRaises(AdapterError) as caught:await p.complete(MESSAGES,'m')
   self.assertNotIn('secret',str(caught.exception))
  finally:await p.aclose()
 async def test_cancel_propagates(self):
  async def handle(req):raise asyncio.CancelledError()
  p=OllamaProvider(transport=httpx.MockTransport(handle))
  try:
   with self.assertRaises(asyncio.CancelledError):await p.complete(MESSAGES,'m')
  finally:await p.aclose()
 async def test_close_stream_releases_connection(self):
  stream=Fragments([b'{"message":{"content":"x"},"done":false}\n',json.dumps(FINAL).encode()])
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,stream=stream)))
  iterator=p.stream(MESSAGES,'m')
  try:
   self.assertEqual((await anext(iterator)).text,'x')
   await iterator.aclose()
   self.assertTrue(stream.closed)
  finally:await p.aclose()
 async def test_stream_missing_final_usage(self):
  p=OllamaProvider(transport=httpx.MockTransport(lambda _:httpx.Response(200,content=b'{"message":{"content":"x"},"done":true}\n')))
  try:
   with self.assertRaises(AdapterError):[e async for e in p.stream(MESSAGES,'m')]
  finally:await p.aclose()
 def test_origin_validation(self):
  for origin in ['http://localhost:11434','http://169.254.169.254:80','http://127.0.0.1:11434/x','http://user@127.0.0.1:11434']:
   with self.assertRaises(ValueError):OllamaProvider(origin)

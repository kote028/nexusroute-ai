import asyncio
import json
import unittest
import httpx
from backend.adapters import HTTPProvider, AdapterError

OPENAI={'choices':[{'message':{'content':'42'},'finish_reason':'stop'}], 'usage':{'prompt_tokens':3,'completion_tokens':1}}
ANTHROPIC={'content':[{'type':'text','text':'42'}],'stop_reason':'end_turn','usage':{'input_tokens':3,'output_tokens':1,'cache_read_input_tokens':2}}
GEMINI={'candidates':[{'content':{'parts':[{'text':'42'}]},'finishReason':'STOP'}],'usageMetadata':{'promptTokenCount':3,'candidatesTokenCount':1,'thoughtsTokenCount':2}}
MESSAGES=[{'role':'system','content':'Be brief'},{'role':'user','content':'6*7'}]

class AdaptersTests(unittest.IsolatedAsyncioTestCase):
    async def invoke(self,kind,data,status=200):
        requests=[]
        def handler(req):
            requests.append(req)
            return httpx.Response(status,json=data,headers={'Location':'https://evil.example/'})
        adapter=HTTPProvider(kind,'fixture-key',transport=httpx.MockTransport(handler))
        try: result=await adapter.complete(MESSAGES,'fixture-model')
        finally: await adapter.aclose()
        return result,requests
    async def test_openai(self):
        result,requests=await self.invoke('openai',OPENAI)
        self.assertEqual((result.text,result.input_tokens,result.output_tokens),('42',3,1))
        self.assertEqual(requests[0].headers['authorization'],'Bearer fixture-key')
        payload=json.loads(requests[0].content)
        self.assertEqual(payload['max_completion_tokens'],256)
        self.assertFalse(payload['stream'])
    async def test_anthropic(self):
        result,requests=await self.invoke('anthropic',ANTHROPIC)
        self.assertEqual(result.input_tokens,5)
        self.assertEqual(requests[0].headers['x-api-key'],'fixture-key')
        payload=json.loads(requests[0].content)
        self.assertEqual(payload['system'],'Be brief')
        self.assertEqual(payload['messages'],MESSAGES[1:])
    async def test_gemini(self):
        result,requests=await self.invoke('gemini',GEMINI)
        self.assertEqual(result.output_tokens,3)
        self.assertNotIn('fixture-key',str(requests[0].url))
        self.assertEqual(requests[0].headers['x-goog-api-key'],'fixture-key')
        self.assertEqual(json.loads(requests[0].content)['contents'][0]['parts'],[{'text':'6*7'}])
    async def test_usage_required(self):
        for usage in ({},{'prompt_tokens':True,'completion_tokens':1},{'prompt_tokens':-1,'completion_tokens':1}):
            with self.assertRaises(AdapterError): await self.invoke('openai',{**OPENAI,'usage':usage})
    async def test_redirect_rejected(self):
        with self.assertRaisesRegex(AdapterError,'HTTP 302'): await self.invoke('openai',{},302)
    async def test_errors_sanitized(self):
        with self.assertRaises(AdapterError) as caught: await self.invoke('openai',{'error':'fixture-key sensitive prompt'},429)
        self.assertNotIn('fixture-key',str(caught.exception))
    async def test_missing_candidates(self):
        with self.assertRaises(AdapterError): await self.invoke('gemini',{'candidates':[]})
    async def test_transport_error(self):
        def handler(req): raise httpx.ReadTimeout('secret',request=req)
        adapter=HTTPProvider('openai','fixture-key',transport=httpx.MockTransport(handler))
        try:
            with self.assertRaisesRegex(AdapterError,'billing outcome unknown'): await adapter.complete(MESSAGES,'model')
        finally: await adapter.aclose()
    async def test_cancellation_propagates(self):
        async def handler(req): raise asyncio.CancelledError()
        adapter=HTTPProvider('openai','fixture-key',transport=httpx.MockTransport(handler))
        try:
            with self.assertRaises(asyncio.CancelledError): await adapter.complete(MESSAGES,'model')
        finally: await adapter.aclose()
    def test_origin_validation(self):
        for origin in ('http://api.openai.com','https://evil.example','https://api.openai.com/path','https://secret@api.openai.com'):
            with self.assertRaises(ValueError): HTTPProvider('openai','fixture-key',base_url=origin)

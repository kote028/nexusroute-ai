"""Local Ollama text adapter. Contract: https://docs.ollama.com/api/chat

Only literal loopback IP origins are accepted, preventing DNS rebinding. Streaming
forwards final-answer deltas, never thinking fields. No retry is performed. Tests
use HTTP fixtures; no installed Ollama/model or live compatibility is implied.
"""
import ipaddress
import json
import math
from dataclasses import dataclass
from urllib.parse import urlsplit
import httpx
from .adapters import AdapterError, CompletionResult, count


@dataclass(frozen=True)
class OllamaEvent:
    text: str = ''
    result: CompletionResult | None = None


class OllamaProvider:
    def __init__(self, base_url='http://127.0.0.1:11434', timeout=30, transport=None):
        try:
            url=urlsplit(base_url)
            valid=(url.scheme in ('http','https') and ipaddress.ip_address(url.hostname).is_loopback
                   and not url.username and not url.password and url.path in ('','/')
                   and not url.query and not url.fragment and url.port is not None)
        except (ValueError,TypeError): valid=False
        if not valid: raise ValueError('Literal loopback origin with explicit port required')
        if not math.isfinite(timeout) or timeout<=0: raise ValueError('Positive timeout required')
        self.origin=base_url.rstrip('/')
        self.client=httpx.AsyncClient(timeout=timeout,transport=transport,follow_redirects=False,trust_env=False)

    async def aclose(self): await self.client.aclose()

    def _payload(self,messages,model,max_tokens,stream,response_format):
        if not isinstance(model,str) or not model or len(model)>256: raise ValueError('Model required')
        if type(max_tokens) is not int or not 1<=max_tokens<=32768: raise ValueError('Invalid output limit')
        if not messages or any(not isinstance(m,dict) or m.get('role') not in ('system','user','assistant') or not isinstance(m.get('content'),str) for m in messages): raise ValueError('Text messages required')
        payload={'model':model,'messages':messages,'stream':stream,'options':{'num_predict':max_tokens},'think':False}
        if response_format is not None:
            if response_format!='json' and not isinstance(response_format,dict): raise ValueError('JSON format or schema required')
            payload['format']=response_format
        return payload

    def _parse(self,data):
        try:
            if not isinstance(data,dict) or 'error' in data: raise AdapterError('Ollama returned an error')
            text=data['message']['content']
            if not isinstance(text,str) or type(data['done']) is not bool: raise ValueError()
            if data['message'].get('tool_calls'): raise AdapterError('Unsupported tool output')
            return text,data['done']
        except (KeyError,TypeError,ValueError): raise AdapterError('Malformed Ollama response') from None

    def _result(self,data,text):
        try:
            reason=data['done_reason']
            if not isinstance(reason,str): raise ValueError()
            return CompletionResult(text,count(data['prompt_eval_count']),count(data['eval_count']),reason)
        except (KeyError,TypeError,ValueError): raise AdapterError('Missing Ollama usage or finish reason') from None

    async def complete(self,messages,model,max_tokens=256,response_format=None):
        payload=self._payload(messages,model,max_tokens,False,response_format)
        try:
            response=await self.client.post(self.origin+'/api/chat',json=payload)
            if response.status_code!=200: raise AdapterError(f'Ollama returned HTTP {response.status_code}')
            try: data=response.json()
            except ValueError: raise AdapterError('Malformed Ollama JSON') from None
            text,done=self._parse(data)
            if not done: raise AdapterError('Incomplete Ollama completion')
            return self._result(data,text)
        except httpx.HTTPError: raise AdapterError('Ollama transport failed') from None

    async def stream(self,messages,model,max_tokens=256,response_format=None):
        payload=self._payload(messages,model,max_tokens,True,response_format)
        pieces=[]
        try:
            async with self.client.stream('POST',self.origin+'/api/chat',json=payload) as response:
                if response.status_code!=200: raise AdapterError(f'Ollama returned HTTP {response.status_code}')
                async for line in response.aiter_lines():
                    if not line: continue
                    try: data=json.loads(line)
                    except ValueError: raise AdapterError('Malformed Ollama stream') from None
                    text,done=self._parse(data)
                    pieces.append(text)
                    if done:
                        result=self._result(data,''.join(pieces))
                        if text: yield OllamaEvent(text=text)
                        yield OllamaEvent(result=result)
                        return
                    if text: yield OllamaEvent(text=text)
                raise AdapterError('Ollama stream ended without final usage')
        except httpx.HTTPError: raise AdapterError('Ollama transport failed') from None

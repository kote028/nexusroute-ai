"""Text-only, non-streaming HTTP adapters; deliberately not wired into paid dispatch.

Contract sources consulted 2026-12-04:
https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create
https://platform.claude.com/docs/en/build-with-claude/working-with-messages
https://ai.google.dev/api/generate-content

HTTP fixtures verify serialization only, not live compatibility. Caller must reserve
maximum billable cost before use. Missing usage is an error, never zero spending.
No automatic retry: a timeout does not establish that upstream billing stopped.
Normalized token totals are not a pricing calculator: cache-tier prices and model
reasoning tariffs require provider-specific billing reconciliation before activation.
"""
import math
import re
from dataclasses import dataclass
from urllib.parse import urlsplit
import httpx


class AdapterError(Exception):
    """Sanitized error: never includes upstream body, credentials or prompt."""


@dataclass(frozen=True)
class CompletionResult:
    text: str
    input_tokens: int
    output_tokens: int
    finish_reason: str


def count(value):
    if type(value) is not int or value < 0:
        raise AdapterError('Missing or invalid usage')
    return value


class HTTPProvider:
    origins = {'openai': 'https://api.openai.com',
               'anthropic': 'https://api.anthropic.com',
               'gemini': 'https://generativelanguage.googleapis.com'}

    def __init__(self, kind, api_key, *, base_url=None, allowed_origins=(), timeout=30,
                 transport=None):
        if kind not in self.origins or not api_key:
            raise ValueError('Provider and credential required')
        base_url = base_url or self.origins[kind]
        parsed = urlsplit(base_url)
        # Custom compatible endpoints require administrator-supplied exact origin.
        # This is not DNS pinning: deployment egress controls must prevent rebinding.
        if (parsed.scheme != 'https' or parsed.username or parsed.password or
            parsed.path not in ('', '/') or parsed.query or parsed.fragment or
            base_url.rstrip('/') not in {self.origins[kind], *allowed_origins}):
            raise ValueError('HTTPS allowlisted origin required')
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Positive finite timeout required')
        self.kind, self.api_key = kind, api_key
        self.origin = base_url.rstrip('/')
        self.client = httpx.AsyncClient(timeout=timeout, transport=transport,
                                       follow_redirects=False, trust_env=False)

    async def aclose(self):
        await self.client.aclose()

    async def complete(self, messages, model, max_tokens=256):
        if not re.fullmatch(r'[a-zA-Z0-9_.:-]+', model):
            raise ValueError('Invalid model identifier')
        if type(max_tokens) is not int or not 1 <= max_tokens <= 32768:
            raise ValueError('Invalid output limit')
        if not messages or any(m.get('role') not in ('system','user','assistant') or
                               not isinstance(m.get('content'), str) for m in messages):
            raise ValueError('Text messages required')
        system = '\n'.join(m['content'] for m in messages if m['role']=='system')
        turns = [dict(role=m['role'],content=m['content']) for m in messages if m['role']!='system']
        if self.kind == 'openai':
            path='/v1/chat/completions'
            headers={'Authorization': 'Bearer '+self.api_key}
            payload={'model':model,'messages':messages,'max_completion_tokens':max_tokens,'stream':False}
        elif self.kind == 'anthropic':
            path='/v1/messages'
            headers={'x-api-key':self.api_key,'anthropic-version':'2023-06-01'}
            payload={'model':model,'messages':turns,'max_tokens':max_tokens}
            if system: payload['system']=system
        else:
            path=f'/v1beta/models/{model}:generateContent'
            headers={'x-goog-api-key':self.api_key}
            payload={'contents':[{'role':'model' if m['role']=='assistant' else 'user',
                                  'parts':[{'text':m['content']}]} for m in turns],
                     'generationConfig':{'maxOutputTokens':max_tokens}}
            if system: payload['systemInstruction']={'parts':[{'text':system}]}
        try:
            response=await self.client.post(self.origin+path,headers=headers,json=payload)
        except httpx.HTTPError:
            raise AdapterError('Provider transport failed; billing outcome unknown') from None
        if response.status_code != 200:
            raise AdapterError(f'Provider returned HTTP {response.status_code}')
        try:
            data=response.json()
            if self.kind=='openai':
                choice=data['choices'][0]; usage=data['usage']
                text=choice['message']['content']; reason=choice['finish_reason']
                incoming=count(usage['prompt_tokens']); outgoing=count(usage['completion_tokens'])
            elif self.kind=='anthropic':
                blocks=data['content']; usage=data['usage']
                if any(b.get('type')!='text' for b in blocks): raise AdapterError('Unsupported output block')
                text=''.join(b['text'] for b in blocks); reason=data['stop_reason']
                incoming=count(usage['input_tokens'])
                # Cache reads/writes are separate input usage; preserve total units.
                incoming+=count(usage.get('cache_creation_input_tokens',0))+count(usage.get('cache_read_input_tokens',0))
                outgoing=count(usage['output_tokens'])
            else:
                choice=data['candidates'][0]; usage=data['usageMetadata']
                parts=choice['content']['parts']
                if any('text' not in p or p.get('thought') for p in parts): raise AdapterError('Unsupported output block')
                text=''.join(p['text'] for p in parts); reason=choice['finishReason']
                incoming=count(usage['promptTokenCount'])+count(usage.get('toolUsePromptTokenCount',0))
                outgoing=count(usage['candidatesTokenCount'])+count(usage.get('thoughtsTokenCount',0))
            if not isinstance(text,str) or not isinstance(reason,str): raise AdapterError('Invalid text response')
            return CompletionResult(text,incoming,outgoing,reason)
        except (KeyError,IndexError,TypeError,ValueError,AttributeError):
            raise AdapterError('Malformed provider response or missing usage') from None

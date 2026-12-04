"""OpenAI-compatible SSE text streaming, without automatic retries.

Source reviewed: https://developers.openai.com/api/reference/resources/chat
Usage is requested with stream_options.include_usage. Interrupted streams may not
contain usage; callers must preserve unknown billing liability, never refund on
that basis. Origin controls inherited from HTTPProvider require trusted egress
for custom endpoints. No live compatibility or billing guarantees are claimed.
"""
import asyncio
import codecs
import json
import re
from dataclasses import dataclass
from typing import Literal

import httpx
from .adapters import HTTPProvider, AdapterError, count


@dataclass(frozen=True)
class StreamEvent:
    kind: Literal['delta', 'usage']
    text: str = ''
    input_tokens: int | None = None
    output_tokens: int | None = None
    finish_reason: str | None = None


async def _frames(response, max_bytes=8_388_608, max_frame_bytes=262144):
    """Bounded UTF-8/SSE parser; transport chunks need not align with lines."""
    decoder = codecs.getincrementaldecoder('utf-8')('strict')
    pending = ''
    data = []
    frame_size = 0
    total = 0
    async for chunk in response.aiter_bytes():
        total += len(chunk)
        if total > max_bytes:
            raise AdapterError('Provider stream exceeded size limit')
        pending += decoder.decode(chunk)
        while '\n' in pending:
            line, pending = pending.split('\n', 1)
            line = line.rstrip('\r')
            frame_size += len(line.encode('utf-8'))
            if frame_size > max_frame_bytes:
                raise AdapterError('Provider event exceeded size limit')
            if not line:
                if data:
                    yield '\n'.join(data)
                data = []
                frame_size = 0
            elif line.startswith('data:'):
                value = line[5:]
                data.append(value[1:] if value.startswith(' ') else value)
            elif line == 'data':
                data.append('')
            # SSE comments, id, retry and event fields do not alter payload.
        if len(pending.encode('utf-8')) > max_frame_bytes:
            raise AdapterError('Provider event exceeded size limit')
    pending += decoder.decode(b'', final=True)
    if pending or data:
        raise AdapterError('Truncated provider event')


class OpenAIStreamProvider(HTTPProvider):
    def __init__(self, api_key, **kwargs):
        super().__init__('openai', api_key, **kwargs)
        self.deadline = kwargs.get('timeout', 30)

    async def stream(self, messages, model, max_tokens=256):
        if not isinstance(model, str) or not re.fullmatch(r'[a-zA-Z0-9_.:-]+', model):
            raise ValueError('Invalid model identifier')
        if type(max_tokens) is not int or not 1 <= max_tokens <= 32768:
            raise ValueError('Invalid output limit')
        if not isinstance(messages, list) or not messages or any(
            not isinstance(m, dict) or m.get('role') not in ('system', 'user', 'assistant')
            or not isinstance(m.get('content'), str) for m in messages
        ):
            raise ValueError('Text messages required')
        payload = {'model': model, 'messages': messages, 'max_completion_tokens': max_tokens,
                   'stream': True, 'stream_options': {'include_usage': True}}
        usage = None
        finish_reason = None
        try:
            async with asyncio.timeout(self.deadline):
                async with self.client.stream('POST', self.origin + '/v1/chat/completions',
                                              headers={'Authorization': 'Bearer ' + self.api_key},
                                              json=payload) as response:
                    if response.status_code != 200:
                        raise AdapterError(f'Provider returned HTTP {response.status_code}')
                    if response.headers.get('content-type', '').split(';')[0].strip() != 'text/event-stream':
                        raise AdapterError('Provider did not return an event stream')
                    async for raw in _frames(response):
                        if raw == '[DONE]':
                            if usage is None or finish_reason is None:
                                raise AdapterError('Incomplete provider usage or completion')
                            yield StreamEvent('usage', input_tokens=usage[0], output_tokens=usage[1],
                                              finish_reason=finish_reason)
                            return
                        data = json.loads(raw)
                        if not isinstance(data, dict) or 'error' in data:
                            raise AdapterError('Provider stream failed')
                        if data.get('usage') is not None:
                            if usage is not None:
                                raise AdapterError('Duplicate provider usage')
                            u = data['usage']
                            usage = (count(u['prompt_tokens']), count(u['completion_tokens']))
                        choices = data.get('choices')
                        if not isinstance(choices, list) or len(choices) > 1:
                            raise AdapterError('Unsupported provider choices')
                        for choice in choices:
                            if choice.get('index') != 0 or usage is not None:
                                raise AdapterError('Invalid stream event ordering')
                            delta = choice['delta']
                            if not isinstance(delta, dict) or delta.get('tool_calls') or delta.get('function_call'):
                                raise AdapterError('Unsupported provider output')
                            text = delta.get('content')
                            if text is not None:
                                if not isinstance(text, str) or finish_reason is not None:
                                    raise AdapterError('Invalid provider text delta')
                                if text:
                                    yield StreamEvent('delta', text=text)
                            reason = choice.get('finish_reason')
                            if reason is not None:
                                if not isinstance(reason, str) or finish_reason is not None:
                                    raise AdapterError('Invalid provider finish reason')
                                finish_reason = reason
                    raise AdapterError('Provider stream ended without DONE; billing outcome unknown')
        except (httpx.HTTPError, TimeoutError):
            raise AdapterError('Provider stream transport failed; billing outcome unknown') from None
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
            raise AdapterError('Malformed provider stream') from None

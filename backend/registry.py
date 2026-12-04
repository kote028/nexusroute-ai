"""Validated administrator-owned registry; contains no credentials.

Prices are integer microUSD per million accounting tokens. UTF-8 byte estimation
is conservative for the mock tokenizer, but is NOT a universal paid-provider
upper bound: provider framing, tools and hidden reasoning need separate bounds.
Observed latency and historical score are optional measured metadata, not invented
quality claims. Unknown fields (including accidental secrets) are rejected.
"""
from dataclasses import dataclass, asdict
import json
import math
import os
from pathlib import Path
import re
from types import MappingProxyType

PROVIDERS = frozenset({'mock', 'deterministic-mock', 'openai', 'anthropic', 'gemini', 'ollama', 'openai-compatible'})
CAPABILITIES = frozenset({'chat', 'stream', 'json_object', 'json_schema'})
MODALITIES = frozenset({'text', 'image', 'audio', 'video'})


def integer(value, name, minimum=0):
    if type(value) is not int or not minimum <= value <= 10**15:
        raise ValueError(f'{name} must be an integer between {minimum} and 10^15')
    return value


@dataclass(frozen=True)
class ModelSpec:
    id: str
    provider: str
    input_price_microusd_per_million: int
    output_price_microusd_per_million: int
    context_window: int = 8192
    upstream_model: str | None = None
    capabilities: tuple[str, ...] = ('chat', 'stream')
    modalities: tuple[str, ...] = ('text',)
    available: bool = True
    simulation: bool = False
    observed_latency_ms: float | None = None
    historical_score: float | None = None

    def __post_init__(self):
        if not isinstance(self.id, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}', self.id):
            raise ValueError('Invalid model id')
        if self.provider not in PROVIDERS:
            raise ValueError('Unsupported provider')
        if self.upstream_model is not None and (not isinstance(self.upstream_model, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}', self.upstream_model)):
            raise ValueError('Invalid upstream model')
        integer(self.context_window, 'context_window', 1)
        integer(self.input_price_microusd_per_million, 'input price')
        integer(self.output_price_microusd_per_million, 'output price')
        for name, allowed in [('capabilities', CAPABILITIES), ('modalities', MODALITIES)]:
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)) or not value or any(type(x) is not str or x not in allowed for x in value) or len(set(value)) != len(value):
                raise ValueError(f'Invalid {name}')
            object.__setattr__(self, name, tuple(value))
        if 'chat' not in self.capabilities or 'text' not in self.modalities:
            raise ValueError('Registry requires text chat support')
        if type(self.available) is not bool or type(self.simulation) is not bool:
            raise ValueError('Availability and simulation must be booleans')
        if self.provider in ('mock', 'deterministic-mock') and not self.simulation:
            raise ValueError('Mock models must be marked simulated')
        for name in ('observed_latency_ms', 'historical_score'):
            value = getattr(self, name)
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                raise ValueError(f'Invalid {name}')
        if self.historical_score is not None and self.historical_score > 1:
            raise ValueError('historical_score must be in [0,1]')

    def cost(self, input_tokens, output_tokens):
        """Round aggregate microUSD up exactly; no floating-point accounting."""
        integer(input_tokens, 'input tokens')
        integer(output_tokens, 'output tokens')
        numerator = input_tokens * self.input_price_microusd_per_million + output_tokens * self.output_price_microusd_per_million
        return (numerator + 999999) // 1000000

    def estimate(self, prompt, max_tokens):
        if not isinstance(prompt, str):
            raise ValueError('Prompt must be text')
        integer(max_tokens, 'max_tokens', 1)
        incoming = len(prompt.encode('utf-8'))
        if incoming + max_tokens > self.context_window:
            raise ValueError('Estimated context window exceeded')
        return self.cost(incoming, max_tokens)

    def as_dict(self):
        return asdict(self)


class ModelRegistry:
    def __init__(self, models):
        records = {}
        for model in models:
            if not isinstance(model, ModelSpec):
                raise ValueError('ModelSpec required')
            if model.id in records:
                raise ValueError('Duplicate model id')
            records[model.id] = model
        if not records or len(records) > 1000:
            raise ValueError('Registry must contain 1..1000 models')
        self.models = MappingProxyType(records)

    def get(self, model_id):
        return self.models[model_id]

    def list(self):
        return list(self.models.values())

    def compatible(self, *, capabilities=('chat',), modalities=('text',)):
        return [m for m in self.models.values() if m.available and set(capabilities) <= set(m.capabilities) and set(modalities) <= set(m.modalities)]

    @classmethod
    def load(cls, path=None):
        path = path if path is not None else os.environ.get('NEXUS_MODEL_REGISTRY')
        if path is None:
            return cls([ModelSpec(id=name, provider='deterministic-mock', input_price_microusd_per_million=price*1000000, output_price_microusd_per_million=price*1000000, simulation=True, capabilities=('chat','stream','json_object')) for name,price in [('mock-small',1),('mock-strong',5)]])
        with Path(path).open('rb') as source:
            raw = source.read(1024*1024+1)
        if len(raw) > 1024*1024:
            raise ValueError('Registry exceeds 1 MiB')
        def unique_pairs(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('Duplicate JSON key')
                result[key] = value
            return result
        data = json.loads(raw, object_pairs_hook=unique_pairs)
        if not isinstance(data, dict) or set(data) != {'models'} or not isinstance(data['models'], list):
            raise ValueError('Expected registry object containing models array')
        try:
            return cls(ModelSpec(**entry) for entry in data['models'])
        except TypeError:
            raise ValueError('Invalid model record or unsupported field') from None

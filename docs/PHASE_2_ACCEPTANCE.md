# Phase 2 acceptance ledger
Phase 2 is in progress. Tests below are offline contracts, not live compatibility certification.

| Requirement | Evidence / remaining gate |
|---|---|
| Unified async gateway | FastAPI JSON and SSE endpoints, tenant auth and integer reservations |
| OpenAI / Anthropic / Gemini | HTTPProvider complete contracts; paid gateway dispatch disabled pending uncertain-billing lifecycle |
| OpenAI-compatible endpoint | Gateway chat payload, usage, SSE framing; upstream compatible SSE streaming adapter contract-tested |
| Ollama | Local complete and native NDJSON streaming adapter contract-tested; no local model runtime verified |
| Mock provider | Deterministic arithmetic and explicit echo demonstration |
| Streaming | Gateway buffers mock computation before delivery; preserves exact response text |
| Structured output | Mock json_object envelope; native provider JSON schema integration still pending |
| Usage / pricing | Mock aggregate usage, adapter usage validation; configurable validated registry implemented |
| Context validation | Conservative mock byte-based bound; per-provider tokenizer validation pending |
| Cancellation | Async cancellation propagation and mock rollback tests; paid cancellation settlement pending |
| Provider health | Process-local observed success/failure/latency with circuit state; unknown before first call |
| Reliability | Bounded timeout/retry/breaker primitives tested; paid fallback requires liability accounting |
| Registry | Configurable capabilities/prices/context/availability enforced for gateway mock dispatch; enabled real dispatch pending |

A complete phase requires actual gateway integration of all enabled adapters, streaming and native structured output contracts for supported models, registry-driven routing, paid uncertainty accounting, plus recorded live smoke outcomes or explicitly external-blocked verification. Do not infer phase completion from adapter unit tests alone.

Reproduction: `python -m unittest discover -s tests -v`. Registry example: config/models.example.json; set NEXUS_MODEL_REGISTRY to its absolute path. /v1/models reports dispatch_enabled independently from configured availability. OpenAIStreamProvider and OllamaProvider are directly callable adapter APIs, not enabled paid HTTP gateway routes. No Anthropic/Gemini streaming or live smoke result yet.

Local gateway is now integrated at /v1/local/chat/completions and selectable in the playground using config/models.local.example.json. Live local llama3:8b evidence is in experiments/local/. Model discovery indicates the correct completion endpoint and local dispatch eligibility. Cloud provider integration and paid billing uncertainty remain incomplete.

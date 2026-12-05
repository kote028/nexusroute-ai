# API reference
Interactive schema: http://127.0.0.1:8000/docs while the backend runs.
Authenticated requests use `Authorization: Bearer demo-key` in offline development.

- `GET /health`: offline service liveness.
- `GET /v1/models`: deterministic model registry.
- `GET /api/budget`: authenticated tenant ledger summary.
- `GET /api/overview`: authenticated tenant request/spending state.
- `POST /v1/chat/completions`: messages, model (`auto`, `mock-small`, `mock-strong`), routing_mode (`balanced`, `minimum_cost`, `maximum_quality`), max_tokens, budget_microusd, stream.

Optional `Idempotency-Key` identifies a tenant-scoped operation. Changed payloads must conflict. Costs are integer simulated microdollars. Token accounting uses conservative mock units, not a real model tokenizer. SSE transmits buffered mock output; it does not represent upstream first-token performance.

```sh
curl http://127.0.0.1:8000/v1/chat/completions \
 -H 'Authorization: Bearer demo-key' -H 'Content-Type: application/json' \
 -d '{"messages":[{"role":"user","content":"What is 12 + 7?"}],"stream":true}'
```

Adaptive compute options: `compute_mode: adaptive`, `candidate_budget_microusd` (positive hard cap), and `max_candidates` (1–8). The offline orchestrator samples deterministic mock outputs sequentially and stops when an independent arithmetic verifier accepts a result. Other prompts remain unverified and use deterministic majority selection. This feature is a demonstration, not a trained verifier or model quality improvement. Accounting reserves the lesser of the candidate budget and maximum candidate count times per-call maximum. Calls dispatch only when the remaining budget covers their maximum cost. Each executed candidate is charged once; usage sums all candidates.

`response_format: {"type":"json_object"}` returns the explicit mock envelope `{"answer":"..."}`. Native JSON Schema generation is unsupported and rejected. Playground controls expose adaptive mode, candidate count and candidate budget.

Model configuration: `NEXUS_MODEL_REGISTRY=/absolute/path/to/models.json` loads the strict registry at startup; see config/models.example.json. Prices are integer microUSD per million tokens and rounded upward. Discovery includes capabilities, modalities, configured availability, optional measured metadata and dispatch_enabled. Configuring a real model does not enable paid dispatch. Provider status now reflects observed calls and starts unknown; SSE text is preserved exactly.

### Registered local inference
`POST /v1/local/chat/completions` accepts a registered Ollama model ID, messages, max_tokens, stream, deadline_seconds and optional response_format="json". The model must be available with zero monetary tariffs; local compute still consumes machine resources. Authorization and Idempotency-Key work as for the mock endpoint. SSE forwards provider deltas and ends with validated usage. Register a model with provider="ollama", upstream_model="llama3:8b", appropriate context_window and capabilities. The default Ollama origin is literal loopback port 11434. This endpoint is separate from mock routing and does not activate paid providers.

### Optimization preview
`POST /api/routing/preview` authenticates the tenant and reads its current available balance. It accepts registered-model predictions (quality, latency_ms, failure_risk, max_output_tokens, source), input_tokens, output_tokens, max_cost_microusd, deadline_ms and mode. Custom mode accepts quality/cost/latency/risk weights. Unknown fields, forged remaining-credit values, unknown model IDs and non-finite estimates are rejected. Returns ranking, rejection reasons and Pareto model IDs. Predictions are caller-supplied scenario inputs, not measured analytics. This read-only preview does not dispatch or reserve; concurrent spending can change feasibility before actual execution.

The playground model selector lists registered, available, zero-tariff local Ollama models supporting chat/stream. Model discovery now returns completion_endpoint alongside dispatch_enabled. Mock-only routing and adaptive settings are omitted from local requests. Incomplete streams without DONE are surfaced as errors.

### Opt-in exact caching
Send `cache: true` on a single mock completion. Cache keys include authenticated tenant scope, model configuration, response settings, message roles/content and prompt version. A cache hit commits a zero-cost ledger request with a new ID, zero inference usage and routing.cache_hit=true. Committed idempotency replay preserves its original result. `DELETE /api/cache` invalidates the authenticated tenant's entries. TTL defaults to 60 seconds and accepts a positive finite NEXUS_CACHE_TTL_SECONDS value, storage is process-local and bounded. Adaptive and local-provider caching are not enabled; concurrent misses with matching keys share a process-local claim.

Operational endpoints: GET /api/budget now includes UTC quota usage and limits. GET /metrics requires a distinct administrator bearer token configured by NEXUS_METRICS_TOKEN. Optional Redis profile applies tenant-scoped limits during authentication (429 when exhausted, 503 if Redis unavailable). /health remains liveness; it does not assert Redis or all provider readiness.

### Arithmetic cache reuse

Set `semantic_cache: true` on a single mock completion to reuse answers to equivalent integer arithmetic expressions. For example, `12 + 8` and `Calculate 8+12?` share an entry within the same tenant, model configuration and response settings. Subtraction keeps operand order. Extra instructions, multiple messages and unsupported syntax bypass arithmetic reuse. Set `cache: true` as well to enable exact fallback. The response reports `routing.cache_kind` as `semantic`, `exact` or `bypass` when semantic reuse was requested.

The administrator metrics endpoint exposes cache lookups by hit or miss, resident entries and serialized payload bytes. Committed idempotency replays bypass cache admission. Lookups can include requests subsequently rejected by a budget check. Payload bytes exclude Python container overhead.

A worker admits up to 32 active cache computation keys and 128 waiting callers. Excess requests receive HTTP 429. Each successful follower receives its own ledger receipt unless it requested idempotent replay.

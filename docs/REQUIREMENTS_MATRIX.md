# Requirement-level completion matrix

Audit baseline: b41d464, independently reviewed 2026-12-04. Root-reviewed cache/training/load updates added 2026-12-05; the independent audit remains incomplete. This is a granular engineering checklist, not an exhaustive mathematical partition of every sentence in the master prompt. Requirements have unequal effort. The denominator is fixed below; splitting rows later requires reporting denominator changes. Partial rows receive zero completion credit.

Status: V = implemented and verified in the stated scope; P = partial; U = implemented but not fully verified; N = not implemented; B = external verification/resource blocker. Adapter contract tests do not qualify as integrated real-provider support. Original synthetic arithmetic does not satisfy diverse or real-model evaluation requirements.

**Verified requirement completion: 85/269 = 31.6%.** Counts: V=85, P=92, U=8, N=78, B=6. Rows have unequal effort.

## Phase 1 — Architecture/setup

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 1.01 | Inspect repository and environment | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.02 | Create AGENTS.md and roadmap/status documents | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.03 | Define all 14 component boundaries | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.04 | Modular monorepo application/ML/data/experiment/infra/docs separation | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.05 | Document service extraction criteria | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.06 | Architecture/component Mermaid source | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.07 | Sequence and database ER diagram source | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.08 | Architectural decision records | V | ARCHITECTURE.md; docs/adr/; AGENTS.md | Maintain regression coverage; scope is exactly this row. |
| 1.09 | Render and inspect all architecture diagrams | U | ARCHITECTURE.md; docs/adr/; AGENTS.md | Run supported acceptance check; source alone is insufficient. |

## Phase 2 — Unified gateway

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 2.01 | Async offline chat completion gateway | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.02 | Deterministic mock provider | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.03 | Exact-text downstream SSE framing | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.04 | Registry capability discovery | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.05 | Configurable integer model prices | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.06 | Mock context-window checks | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.07 | Mock cancellation and rollback | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.08 | Bounded retry/jitter/timeout primitives | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.09 | Process-local circuit breaker tests | V | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Maintain regression coverage; scope is exactly this row. |
| 2.10 | OpenAI integration | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.11 | Anthropic integration | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.12 | Gemini integration | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.13 | Ollama integration | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.14 | OpenAI-compatible upstream integration | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.15 | Unified upstream streaming | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.16 | Native structured JSON schema output | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.17 | Real-provider token usage reconciliation | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.18 | Provider health monitoring | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.19 | Automatic fallback chains | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.20 | Registry-driven compatible routing | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.21 | OpenAI-compatible external API contract | P | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Finish requirement end-to-end and add acceptance evidence. |
| 2.22 | Historical registry quality/latency provenance | U | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Run supported acceptance check; source alone is insufficient. |
| 2.23 | Live-provider compatibility smoke tests | B | backend/app.py; adapters.py; ollama.py; openai_stream.py; registry.py; reliability.py; tests/ | Obtain needed external resource; complete offline work meanwhile. |

## Phase 3 — Routing and training

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 3.01 | Rule-based routing | V | backend/providers.py; registry.py; ml/README.md | Maintain regression coverage; scope is exactly this row. |
| 3.02 | Always-strongest evaluation baseline | V | backend/providers.py; registry.py; ml/README.md | Maintain regression coverage; scope is exactly this row. |
| 3.03 | Explain rule difficulty and selection reasons | V | backend/providers.py; registry.py; ml/README.md | Maintain regression coverage; scope is exactly this row. |
| 3.04 | Cheapest-compatible routing | P | backend/providers.py; registry.py; ml/README.md | Finish requirement end-to-end and add acceptance evidence. |
| 3.05 | Capability/context feature filtering | P | backend/providers.py; registry.py; ml/README.md | Finish requirement end-to-end and add acceptance evidence. |
| 3.06 | Embedding semantic routing | N | backend/providers.py; registry.py; ml/README.md | Implement and verify original requirement. |
| 3.07 | Trained ML routing | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.08 | Confidence cascade | N | backend/providers.py; registry.py; ml/README.md | Implement and verify original requirement. |
| 3.09 | Cost/latency multi-objective routing | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.10 | Seven-category trained complexity classifier | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.11 | Logistic Regression training/evaluation | V | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.12 | XGBoost training/evaluation | V | experiments/training/xgb-pilot/README.md | See linked artifact for scope and reproduction. |
| 3.13 | Neural network training/evaluation | V | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.14 | Semantic/input/structure/history features | N | backend/providers.py; registry.py; ml/README.md | Implement and verify original requirement. |
| 3.15 | Preference prediction trained on model outcomes | N | backend/providers.py; registry.py; ml/README.md | Implement and verify original requirement. |
| 3.16 | Train/validation/held-out datasets | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.17 | Exact/near-duplicate leakage prevention | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.18 | Probability calibration | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.19 | Brier score | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.20 | Reliability diagrams | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.21 | Expected calibration error | P | ml/train_router.py; experiments/training/task-pilot/report.json; tests/test_training.py | Verified only for the documented authored task-classification pilot; live preference routing remains pending. |
| 3.22 | Calibrated quality/confidence/escalation metadata | N | backend/providers.py; registry.py; ml/README.md | Implement and verify original requirement. |

## Phase 4 — Adaptive compute

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 4.01 | Maximum candidate count | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.02 | Pre-dispatch maximum-cost affordability | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.03 | Execution duration bound | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.04 | Arithmetic outcome verification | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.05 | Early stop on verifier acceptance | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.06 | Majority selection primitive | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.07 | Aggregate candidate usage accounting | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 4.08 | Best-of-N candidate sampling | P | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 4.09 | Adaptive uncertainty sampling | P | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 4.10 | Bounded token consumption | P | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 4.11 | Structured answer verification | P | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 4.12 | Budget allocation and escalation | P | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 4.13 | Independent evaluator scoring | N | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Implement and verify original requirement. |
| 4.14 | Bounded beam search | N | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Implement and verify original requirement. |
| 4.15 | Process-based reward scoring | N | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Implement and verify original requirement. |
| 4.16 | Explicit recursion-depth policy | N | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Implement and verify original requirement. |
| 4.17 | Single/fixed/adaptive benchmark comparison | N | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Implement and verify original requirement. |
| 4.18 | Avoid private chain-of-thought extraction | V | backend/compute.py; app.py; tests/test_compute.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |

## Phase 5 — Multi-objective optimization

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 5.01 | Pareto frontier utility | V | evaluation/statistics.py; evaluation/test_statistics.py | Maintain regression coverage; scope is exactly this row. |
| 5.02 | Replay missing-counterfactual coverage and warning | V | evaluation/statistics.py; evaluation/test_statistics.py | Maintain regression coverage; scope is exactly this row. |
| 5.03 | Maximum quality mode | P | evaluation/statistics.py; evaluation/test_statistics.py | Finish requirement end-to-end and add acceptance evidence. |
| 5.04 | Minimum cost mode | P | evaluation/statistics.py; evaluation/test_statistics.py | Finish requirement end-to-end and add acceptance evidence. |
| 5.05 | Strict request budget constraints | P | evaluation/statistics.py; evaluation/test_statistics.py | Finish requirement end-to-end and add acceptance evidence. |
| 5.06 | Capability and availability constraints | P | evaluation/statistics.py; evaluation/test_statistics.py | Finish requirement end-to-end and add acceptance evidence. |
| 5.07 | Offline policy replay | P | evaluation/statistics.py; evaluation/test_statistics.py | Finish requirement end-to-end and add acceptance evidence. |
| 5.08 | Normalized configurable utility weights | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |
| 5.09 | Minimum latency mode | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |
| 5.10 | Balanced normalized optimization mode | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |
| 5.11 | Custom optimization policy | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |
| 5.12 | Deadline-aware constrained optimizer | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |
| 5.13 | Offline contextual bandit experiments | N | evaluation/statistics.py; evaluation/test_statistics.py | Implement and verify original requirement. |

## Phase 6 — Distributed state

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 6.01 | Per-tenant balances | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.02 | Atomic credit reservation | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.03 | Commit reconciliation | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.04 | Rollback | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.05 | Tenant-scoped idempotency | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.06 | Integer money accounting | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.07 | Concurrent local reservations | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.08 | Double-charge prevention tests | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.09 | Injectable ledger clock | V | backend/ledger.py; tests/test_backend.py | Maintain regression coverage; scope is exactly this row. |
| 6.10 | User and organization budgeting | P | backend/postgres_ledger.py, tests/test_postgres_gateway.py, tests/test_quotas.py | Organization limits verified across tenants. Distinct users within a tenant require identity work. |
| 6.11 | Reservation expiration/recovery | P | backend/ledger.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 6.12 | Append-only audit records | P | backend/ledger.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 6.13 | Paid pre-dispatch reservation | P | backend/ledger.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 6.14 | Delayed/unknown upstream billing handling | P | backend/ledger.py; tests/test_backend.py | Finish requirement end-to-end and add acceptance evidence. |
| 6.15 | Daily spending limits | V | backend/postgres_ledger.py, tests/test_postgres_gateway.py, tests/test_quotas.py | Verified for local PostgreSQL or SQLite accounting. |
| 6.16 | Monthly spending limits | V | backend/postgres_ledger.py, tests/test_postgres_gateway.py, tests/test_quotas.py | Verified for local PostgreSQL or SQLite accounting. |
| 6.17 | PostgreSQL backend/migrations | V | backend/postgres_ledger.py, tests/test_postgres_gateway.py, tests/test_quotas.py | Verified for local PostgreSQL or SQLite accounting. |
| 6.18 | Redis token bucket | V | backend/rate_limit.py, experiments/reliability/redis.json | Tested with concurrent requests against local Valkey. User-specific limits and real TTL/failover tests remain open. |
| 6.19 | Redis sliding window | V | backend/rate_limit.py, experiments/reliability/redis.json | Tested with concurrent requests against local Valkey. User-specific limits and real TTL/failover tests remain open. |
| 6.20 | Per-user/tenant distributed rate limits | P | backend/rate_limit.py, experiments/reliability/redis.json | Tested with concurrent requests against local Valkey. User-specific limits and real TTL/failover tests remain open. |
| 6.21 | Concurrency limits | N | backend/ledger.py; tests/test_backend.py | Implement and verify original requirement. |
| 6.22 | Backpressure and overload protection | N | backend/ledger.py; tests/test_backend.py | Implement and verify original requirement. |
| 6.23 | Deterministic distributed TTL tests | P | backend/rate_limit.py, experiments/reliability/redis.json | Tested with concurrent requests against local Valkey. User-specific limits and real TTL/failover tests remain open. |

## Phase 7 — Caching/performance

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 7.01 | Exact response cache | V | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.02 | Embedding semantic cache | P | backend/semantic.py and tests/test_semantic_gateway.py | Symbolic equivalence for deterministic arithmetic only. Embedding retrieval remains open. |
| 7.03 | Configurable cache TTL | V | NEXUS_CACHE_TTL_SECONDS and tests/test_cache_metrics.py | Verified expiry at a configured fractional TTL through the gateway. |
| 7.04 | Request deduplication beyond idempotency | P | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.05 | Cache invalidation | V | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.06 | Model/prompt/permission/settings cache keys | V | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.07 | Tenant-isolated response cache tests | V | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.08 | Opt-in semantic task allowlist | V | semantic_cache opt-in and tests/test_semantic_gateway.py | Verified allowlist for single-message deterministic mock arithmetic. |
| 7.09 | False semantic hit measurement | V | experiments/semantic-cache/arithmetic-pairs-v1.json | 0/124 inequivalent pairs reused. Scope is the labeled arithmetic regression suite. |
| 7.10 | Provider-native prompt caching | N | No response-cache implementation at audit baseline | Implement and verify original requirement. |
| 7.11 | Cache hit/memory/throughput/savings metrics | P | backend/cache.py and tests/test_cache_metrics.py | Administrator metrics expose hit/miss lookups, entry count and serialized payload bytes. Cache-specific throughput and cost savings measurement remain open. |
| 7.12 | Bounded concurrent background execution | P | backend/cache.py; tests/test_gateway_cache.py | Exact process-local mock caching only; embedding-based caching, distributed caching and gateway singleflight pending. |
| 7.13 | Async processing and HTTP connection pooling | P | No response-cache implementation at audit baseline | Finish requirement end-to-end and add acceptance evidence. |
| 7.14 | Database query optimization | P | No response-cache implementation at audit baseline | Finish requirement end-to-end and add acceptance evidence. |

## Phase 8 — Evaluation

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 8.01 | Deterministic arithmetic grader | V | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Maintain regression coverage; scope is exactly this row. |
| 8.02 | Seeded bootstrap intervals | V | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Maintain regression coverage; scope is exactly this row. |
| 8.03 | Paired comparison utility | V | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Maintain regression coverage; scope is exactly this row. |
| 8.04 | Raw result/config/hardware recording | V | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Maintain regression coverage; scope is exactly this row. |
| 8.05 | Counterfactual limitations documented | V | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Maintain regression coverage; scope is exactly this row. |
| 8.06 | Reproducible benchmark harness | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.07 | Dataset provenance/version manifests | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.08 | Strongest/cheapest/rule baselines | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.09 | Accuracy/exact-match metrics | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.10 | Cost/token/latency metrics | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.11 | Research-style benchmark report | P | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Finish requirement end-to-end and add acceptance evidence. |
| 8.12 | Licensed MMLU subset assessment | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.13 | Licensed GSM8K subset assessment | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.14 | Licensed MATH subset assessment | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.15 | HumanEval/MBPP license and runner assessment | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.16 | 5000 diverse offline evaluation examples | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.17 | Random compatible baseline | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.18 | ML/cascade/adaptive/full-policy baselines | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.19 | Pass@k metrics | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.20 | Structured-output validity metrics | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.21 | Cost per correct answer/quality retention | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.22 | TTFT/throughput/escalation metrics | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.23 | Failure/budget/cache benchmark metrics | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.24 | LLM judge bias/agreement protocol | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.25 | Ablation studies | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.26 | Cost-quality/latency/Pareto charts | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.27 | Calibration/confusion/failure charts | N | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Implement and verify original requirement. |
| 8.28 | Authorized live-provider subset | B | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Obtain needed external resource; complete offline work meanwhile. |
| 8.29 | Isolated code-execution benchmark runner | B | evaluation/; experiments/offline/; BENCHMARK_REPORT.md | Obtain needed external resource; complete offline work meanwhile. |

## Phase 9 — Security/reliability

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 9.01 | Bearer authentication | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.02 | Tenant-scoped ledger access tests | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.03 | In-memory API key hashing | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.04 | Input model validation | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.05 | Backend request-size limit | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.06 | Sanitized adapter error messages | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.07 | Controlled adapter malformed-response tests | V | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Maintain regression coverage; scope is exactly this row. |
| 9.08 | Secret management | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.09 | Audit logging | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.10 | SSRF protection | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.11 | Dependency vulnerability scanning | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.12 | Provider/network/cancellation fault injection | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.13 | Fail-closed paid accounting | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.14 | Sensitive prompt/log avoidance | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.15 | Threat model and residual risk documentation | P | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Finish requirement end-to-end and add acceptance evidence. |
| 9.16 | RBAC | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.17 | API key issuance/revocation/rotation | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.18 | Prompt injection mitigation | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.19 | PII redaction | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.20 | Content safety checks | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.21 | Abuse prevention | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.22 | Explicit production CORS policy | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |
| 9.23 | Database/Redis outage experiments | N | backend/app.py; limits.py; adapters.py; SECURITY.md; THREAT_MODEL.md | Implement and verify original requirement. |

## Phase 10 — Frontend

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 10.01 | Next.js TypeScript implementation | V | frontend/app/page.tsx; style.css; api/gateway/ | Maintain regression coverage; scope is exactly this row. |
| 10.02 | Responsive dark/light dashboard | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.03 | Overview real backend metrics | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.04 | Playground streaming/settings/metadata | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.05 | Routing decision display | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.06 | Compute sampling controls | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.07 | Budget/reservation history | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.08 | Provider status display | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.09 | Developer examples and API docs | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.10 | No unlabeled fabricated analytics | P | frontend/app/page.tsx; style.css; api/gateway/ | Finish requirement end-to-end and add acceptance evidence. |
| 10.11 | Tailwind CSS integration | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.12 | shadcn/ui components | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.13 | Accessible browser interaction verification | P | experiments/browser/report.json | See linked artifact for scope and reproduction. |
| 10.14 | Model comparison lab | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.15 | Paid experiment approval UI | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.16 | Routing intelligence visualizations | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.17 | Compute optimization studio page | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.18 | Benchmark analytics page | P | frontend/app/page.tsx, scripts/browser_smoke.py | See linked artifact for scope and reproduction. |
| 10.19 | Observability traces/percentile dashboard | P | frontend/app/page.tsx, scripts/browser_smoke.py | See linked artifact for scope and reproduction. |
| 10.20 | API key management portal | N | frontend/app/page.tsx; style.css; api/gateway/ | Implement and verify original requirement. |
| 10.21 | Frontend component and end-to-end tests | P | scripts/browser_smoke.py | See linked artifact for scope and reproduction. |

## Phase 11 — Observability/load

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 11.01 | OpenTelemetry tracing | N | backend/provider_health.py only | Implement and verify original requirement. |
| 11.02 | Prometheus metrics | V | tests/test_telemetry.py, tests/test_ops_api.py, infra/monitoring/ | HTTP telemetry verified. Dashboard deployment verification pending. |
| 11.03 | Grafana dashboards | U | tests/test_telemetry.py, tests/test_ops_api.py, infra/monitoring/ | HTTP telemetry verified. Dashboard deployment verification pending. |
| 11.04 | Structured correlation-ID logs | V | tests/test_telemetry.py, tests/test_ops_api.py, infra/monitoring/ | HTTP telemetry verified. Dashboard deployment verification pending. |
| 11.05 | Per-stage inference traces/metrics | N | backend/provider_health.py only | Implement and verify original requirement. |
| 11.06 | Locust 10-client test | V | evaluation/http_load/, experiments/load/http/report.json | Verified for synchronized loopback HTTP bursts with SQLite and deterministic mock inference. |
| 11.07 | Locust 100-client test | V | evaluation/http_load/, experiments/load/http/report.json | Verified for synchronized loopback HTTP bursts with SQLite and deterministic mock inference. |
| 11.08 | Locust 500-client test | V | evaluation/http_load/, experiments/load/http/report.json | Verified for synchronized loopback HTTP bursts with SQLite and deterministic mock inference. |
| 11.09 | Locust 1000-client test | V | evaluation/http_load/, experiments/load/http/report.json | Verified for synchronized loopback HTTP bursts with SQLite and deterministic mock inference. |
| 11.10 | Load resource/saturation/error/percentile report | P | evaluation/load.py; experiments/load/asgi.json | ASGI pending tasks only; network Locust and sustained-load tests pending. |
| 11.11 | Soak tests | N | backend/provider_health.py only | Implement and verify original requirement. |
| 11.12 | Burst tests | V | evaluation/http_load/, experiments/load/http/report.json | Verified for synchronized loopback HTTP bursts with SQLite and deterministic mock inference. |
| 11.13 | Load failure-recovery tests | V | experiments/reliability/gateway-recovery.json | See linked artifact for scope and reproduction. |
| 11.14 | Concurrent accounting tests | V | backend/postgres_ledger.py, tests/test_postgres_gateway.py, tests/test_quotas.py | Verified for local PostgreSQL or SQLite accounting. |
| 11.15 | Hardware attribution and upstream distinction | P | backend/provider_health.py only | Finish requirement end-to-end and add acceptance evidence. |

## Phase 12 — Infrastructure

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 12.01 | Backend Docker build | U | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Run supported acceptance check; source alone is insufficient. |
| 12.02 | Frontend Docker build | U | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Run supported acceptance check; source alone is insufficient. |
| 12.03 | Compose local stack execution | U | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Run supported acceptance check; source alone is insufficient. |
| 12.04 | CI backend job execution | U | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Run supported acceptance check; source alone is insufficient. |
| 12.05 | CI frontend job execution | U | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Run supported acceptance check; source alone is insufficient. |
| 12.06 | Health/readiness checks | P | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Finish requirement end-to-end and add acceptance evidence. |
| 12.07 | Graceful shutdown | P | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Finish requirement end-to-end and add acceptance evidence. |
| 12.08 | Environment-specific configuration | P | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Finish requirement end-to-end and add acceptance evidence. |
| 12.09 | Deployment-ready documentation | P | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Finish requirement end-to-end and add acceptance evidence. |
| 12.10 | PostgreSQL/Redis Compose services | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.11 | Optional monitoring Compose profile | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.12 | Kubernetes or Helm profile | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.13 | Terraform examples assessment | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.14 | Resource limits | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.15 | CI formatting/lint/static backend typing | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.16 | CI frontend tests | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.17 | CI integration/E2E tests | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.18 | CI dependency scan | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.19 | CI container builds | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.20 | CI evaluation regression gate | N | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Implement and verify original requirement. |
| 12.21 | Public demo deployment with verified URL | B | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Obtain needed external resource; complete offline work meanwhile. |
| 12.22 | Production credentials/access controls | B | infra/; compose.yaml; .github/workflows/ci.yml; DEPLOYMENT.md | Obtain needed external resource; complete offline work meanwhile. |

## Phase 13 — Measured acceptance

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 13.01 | Zero known controlled budget over-dispatches | P | tests/; experiments/offline/summary.json | Finish requirement end-to-end and add acceptance evidence. |
| 13.02 | Automatic fallback under injected failures | P | tests/; experiments/offline/summary.json | Finish requirement end-to-end and add acceptance evidence. |
| 13.03 | Tenant isolation and concurrent ledger behavior | P | tests/; experiments/offline/summary.json | Finish requirement end-to-end and add acceptance evidence. |
| 13.04 | Reproducible cost/quality/latency comparisons | P | tests/; experiments/offline/summary.json | Finish requirement end-to-end and add acceptance evidence. |
| 13.05 | Dataset/model/pricing/hardware/reproduction attribution | P | tests/; experiments/offline/summary.json | Finish requirement end-to-end and add acceptance evidence. |
| 13.06 | 40 percent real inference cost reduction | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.07 | 95 percent strongest-baseline quality retention | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.08 | Gateway p95 routing overhead below 100ms | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.09 | 1000 concurrent simulated clients verified | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.10 | Three real adapters plus mock end-to-end | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.11 | 5000 diverse offline examples evaluated | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |
| 13.12 | 85 percent core coverage measured | V | experiments/coverage/README.md | See linked artifact for scope and reproduction. |
| 13.13 | Held-out optimization exclusion verified | N | tests/; experiments/offline/summary.json | Implement and verify original requirement. |

## Phase 14 — Documentation/portfolio

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 14.01 | Project introduction/problem statement | V | README.md and root documentation | Maintain regression coverage; scope is exactly this row. |
| 14.02 | Architecture/stack documentation | V | README.md and root documentation | Maintain regression coverage; scope is exactly this row. |
| 14.03 | Open-source license | V | README.md and root documentation | Maintain regression coverage; scope is exactly this row. |
| 14.04 | CONTRIBUTING.md | V | README.md and root documentation | Maintain regression coverage; scope is exactly this row. |
| 14.05 | Environment example | V | README.md and root documentation | Maintain regression coverage; scope is exactly this row. |
| 14.06 | Feature/status documentation | P | README.md and root documentation | Finish requirement end-to-end and add acceptance evidence. |
| 14.07 | Installation/API documentation | P | README.md and root documentation | Finish requirement end-to-end and add acceptance evidence. |
| 14.08 | Benchmark/research reports | P | README.md and root documentation | Finish requirement end-to-end and add acceptance evidence. |
| 14.09 | Security/threat/deployment/live-test/status reports | P | README.md and root documentation | Finish requirement end-to-end and add acceptance evidence. |
| 14.10 | Implemented interface screenshots | V | experiments/browser/playground.png | See linked artifact for scope and reproduction. |
| 14.11 | Four verified ATS resume bullets | V | docs/RESUME_BULLETS.md | See linked artifact for scope and reproduction. |
| 14.12 | Thirty implementation-based interview Q&A | V | docs/INTERVIEW_GUIDE.md | See linked artifact for scope and reproduction. |
| 14.13 | Final research ablations and statistical analysis | N | README.md and root documentation | Implement and verify original requirement. |
| 14.14 | Verified live demo link | B | README.md and root documentation | Obtain needed external resource; complete offline work meanwhile. |

## Phase 15 — Independent audit

| ID | Requirement | Status | Evidence inspected | Remaining acceptance work |
|---|---|---|---|---|
| 15.01 | Requirement-level status matrix | P | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Finish requirement end-to-end and add acceptance evidence. |
| 15.02 | Independent source review | P | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Finish requirement end-to-end and add acceptance evidence. |
| 15.03 | Endpoint test suite rerun | P | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Finish requirement end-to-end and add acceptance evidence. |
| 15.04 | Detailed completion report | P | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Finish requirement end-to-end and add acceptance evidence. |
| 15.05 | Every frontend interaction verified | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |
| 15.06 | Every migration verified | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |
| 15.07 | Every strategy/security/accounting rule audited | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |
| 15.08 | Clean environment setup verification | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |
| 15.09 | Every deployment claim independently verified | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |
| 15.10 | All original requirements accepted | N | docs/AUDIT_REPORT.md; docs/REQUIREMENTS_MATRIX.md | Implement and verify original requirement. |


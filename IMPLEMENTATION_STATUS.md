# Current implementation status
Latest verified runtime baseline: ae10ea0, 53 backend tests, 6 evaluation tests, frontend production build and TypeScript validation passing. Prior HTTP smoke checks verified frontend proxy/SSE/accounting/auth. No browser end-to-end, clean container deployment, load test or live-provider compatibility result exists.

| Phase | Classification | Evidence and outstanding work |
|---|---|---|
| 1 Architecture/setup | Implemented and verified by source review | docs/PHASE_1_ACCEPTANCE.md; diagram rendering not tested |
| 2 Gateway | Partially implemented — active | Mock JSON/SSE, limits, reliability primitives and three offline-tested HTTP adapters; Ollama and OpenAI-compatible streaming contract-tested; registry pricing/capabilities integrated for mocks. Live dispatch, other provider streams and gateway native JSON schema pending |
| 3 Routing | Partially implemented | Rules/cheapest/strongest modes; learned/semantic models, calibration and datasets pending |
| 4 Compute | Partially implemented | Bounded candidate sampling, pre-dispatch affordability and arithmetic verifier; search, broader verification and quality experiments pending |
| 5 Optimization | Partially implemented | Pareto and replay utilities; runtime optimizer pending |
| 6 Stateful services | Partially implemented | SQLite reservations, reconciliation, audit, tenant idempotency; organization quotas, PostgreSQL and Redis pending |
| 7 Caching | Not implemented | Idempotency is not a response cache |
| 8 Evaluation | Partially implemented | 5000 original arithmetic cases and 15000 mock calls; diverse licensed datasets and live comparisons pending |
| 9 Security | Partially implemented | Auth hashes, tenant isolation, request limits, adapter origin allowlist; RBAC, rotation, rate limits and comprehensive controls pending |
| 10 Frontend | Partially implemented | Overview/playground/registry/budgets/developer views, adaptive controls; remaining views and browser testing pending |
| 11 Observability/load | Not implemented | OTel, monitoring and concurrency experiments pending |
| 12 Infrastructure | Partially implemented | Docker/Compose/CI source present; container verification and hosting pending |
| 13 Targets | Partially implemented | Budget regression tests; actual quality/cost, coverage and load targets not established |
| 14 Documentation | Partially implemented | Core documents present; final portfolio artifacts pending |
| 15 Audit | Not implemented | No independent exhaustive audit |

The npm audit after Next.js 15.5.29, PostCSS 8.5.23 and Sharp 0.35.5 updates reported zero vulnerabilities at that run, not a permanent security guarantee. Dependency lock exists; use npm ci.

Accounting correction in ae10ea0 replaced post-dispatch affordability checks and removed duplicate selected-answer charges. Adaptive requests now require per-call maximum funding before dispatch, disable automatic candidate retries, and aggregate usage. Mock failures roll back; paid billing uncertainty still needs a separate lifecycle. JSON-object mode is a labeled mock envelope, not native schema generation. See ROADMAP.md for phase acceptance gates and exact next work.

## Recovery milestone — 2026-12-05
- Recovered and reviewed code after parallel agents hit service usage limits. Requirement matrix: docs/REQUIREMENTS_MATRIX.md (269 rows; 57 verified at baseline b41d464). Independent review is explicitly incomplete in docs/AUDIT_REPORT.md.
- Integrated authenticated /v1/local/chat/completions via backend/local_gateway.py. Registered zero-tariff Ollama models support JSON and genuine provider SSE, final usage, idempotent ledger commit and cleanup. Paid dispatch remains disabled.
- backend/optimizer.py implements provenance-required predictions, normalized configurable utility, six policy modes, hard compatibility/budget/deadline/context/output constraints and Pareto selection. It is a tested library, not the active automatic gateway router.
- Fixed zero-price adaptive candidates and bounded frontend proxy uploads before buffering beyond 64 KiB.
- Verification: 100 backend tests and 6 evaluation tests pass; frontend production build passes. Real llama3:8b local smoke: three direct prompts passed; one application streaming request passed with idempotent replay and a single ledger commit. Commands: python scripts/ollama_smoke.py; python -m scripts.local_gateway_smoke. Raw outcomes: experiments/local/.
- External resources: Ollama and llama3:8b are available; Docker is not installed. No paid provider calls made. sklearn/xgboost/torch/redis Python clients were absent at inspection; installing them and training/infrastructure work remain pending, not completed.
- Next: independently review new acceptance rows, add local-model UI selection, trained routing artifacts with licensed data, optimizer API integration, PostgreSQL/Redis and caching. All original requirements remain in scope.

## Local playground and optimization preview milestone — 2026-12-05
- Frontend now selects registered available zero-price Ollama models, uses the local schema/endpoint, hides mock-only controls and distinguishes real local output. SSE without DONE raises an incomplete-response error. Build and TypeScript checks pass; browser interactions remain unverified.
- Authenticated POST /api/routing/preview integrates the constrained optimizer with actual tenant balance, registered models, provenance-required caller estimates, six modes and Pareto output. Preview only; no charge/dispatch and no learned prediction claim.
- backend/cache.py adds bounded tenant-scoped exact TTL/LRU caching and cancellation-safe async singleflight; tested library only, not gateway enabled. Semantic caching and Redis remain pending.
- Verification: 114 backend tests and 6 evaluation tests pass. New tests cover optimizer API authorization, actual tenant balances, forged balance rejection, no-feasible handling, model discovery and exact-cache isolation/concurrency.
- Next steps: connect exact cache to gateway accounting without charging cache hits, integrate trained routing estimates, add browser coverage and remaining dashboard pages, then distributed accounting/rate limits. Requirements are not marked complete solely because these modules exist.

## Cache, actual training and concurrency milestone — 2026-12-05
- Opt-in mock exact cache now wired into gateway accounting: hit cost/usage zero, fresh request IDs, unchanged idempotency replay, scoped invalidation and no stale repopulation. Ten gateway tests added. Concurrent cache misses still dispatch independently; semantic/local-provider caching pending.
- Actual NumPy logistic regression and 24-unit MLP trained on 56 original MIT-authored task prompts. Split by family/exact/lexical-overlap groups: 28 train, 14 validation, 14 held-out, all seven classes represented. Train-only vocabulary; validation-only temperature/model selection. Saved parameters, dataset hash, per-example predictions, confusion matrices and calibration bins in experiments/training/task-pilot/.
- Held-out task accuracy: 6/14 (42.86%) for both models. Poor small-pilot results, not a production router or preference model. XGBoost, external diverse datasets, semantic embeddings, difficulty/preference supervision and gateway ML activation remain unfinished.
- Actual load experiment: 4000 successful mock ASGI requests across 10/100/500/1000 pending-task limits, no unreleased reservations. p95 at 1000 tasks: 436.56 ms. Raw hardware/results in experiments/load/asgi.json. Network Locust, soak, failure recovery and routing-overhead target not established.
- Verification: 128 backend/training tests, 6 evaluation tests, frontend build/type validation pass. CI now installs pinned ML dependency and runs evaluation tests; remote CI execution not yet verified.
- Reproduction: python -m unittest discover -s tests -q; python -m unittest discover -s evaluation -q; python -m ml.train_router; python -m evaluation.load; npm --prefix frontend run build.
- Next: strengthen external task datasets and preference labels, implement XGBoost comparison, expose cache metrics/UI, distributed quotas/Redis and production telemetry. Requirement-level matrix updated with limited-scope evidence, no phase completion inferred from artifacts alone.

## Quotas, Redis-compatible limits and telemetry milestone — 2026-12-05
- SQLite ledger now supports atomic per-tenant UTC daily/monthly quotas, original-period refunds, idempotent audit backfill and concurrent-limit tests. Organization quotas and PostgreSQL remain unimplemented.
- RedisLimiter provides atomic token bucket/sliding window Lua, server TIME by default, injected clock for tests, hashed tenant keys and fail-closed errors. Optional backend.distributed_app factory wires Redis limiting to authenticated gateway requests, with pooled client closure. Pinned optional redis==8.2.0 dependency.
- Real local test used installed Valkey 9.2.1 (Redis compatibility version 7.2.4): 100 concurrent attempts admitted exactly 10 at capacity10; after injected 1000ms, token bucket admitted1 and sliding window10. Raw evidence experiments/reliability/redis.json; reproduce python -m scripts.redis_smoke with a local Unix socket server. Single-server test; no cluster/failover/real-TTL expiry claim.
- Middleware now generates request IDs, sanitized structured records, bounded-route Prometheus counters/histograms/inflight gauge. /metrics requires separate NEXUS_METRICS_TOKEN; user keys rejected. Prometheus/Grafana configs provided but services not run. OpenTelemetry SDK/exporters pending.
- Tests: 146 backend/training tests and 6 evaluation tests pass. Includes migration/quotas, telemetry, 429/503 rate-limit behavior and metrics credential isolation. No new paid inference.
- Next: PostgreSQL and organization accounting, production key/role management, deployed monitoring, network load and richer routing datasets. Full distributed-phase acceptance is not claimed.

## PostgreSQL accounting milestone
The gateway selects the PostgreSQL ledger when NEXUS_POSTGRES_DSN is configured. Mock and local dispatch share the ledger interface. Organization balances and UTC quotas apply within the same database transaction as tenant balances. An integration test issued 100 reservations from two tenants with 16 worker threads. The organization daily ceiling admitted exactly 10 reservations of 3 microdollars. Settlement at 1 microdollar each produced total spend of 10. Gateway idempotency returned identical responses and recorded one commit.

Verification used a disposable local UTF-8 PostgreSQL cluster and the complete backend/training suite with NEXUS_TEST_POSTGRES_DSN set. All 148 tests passed. Schema and ledger are in infra/postgres/ and backend/postgres_ledger.py. No paid calls were made. Connection pooling, failover, upgrades from older PostgreSQL schemas, distinct user budgets within tenants, and production identity remain open. Matrix refresh covers verified accounting, Redis-compatible rate limiting and HTTP telemetry.

## HTTP load milestone
The Locust harness in evaluation/http_load ran against a real loopback HTTP gateway at 10, 100, 500 and 1000 spawned users. All 4830 mock requests succeeded and reconciled exactly once, totaling 28980 simulated microdollars. Every stage ended with zero pending reservations. The 1000-user stage measured approximately 1005 requests/s, p95 2300 ms and p99 2600 ms. See BENCHMARK_REPORT.md and experiments/load/http/. This milestone verifies short network bursts on the documented host. Soak tests, connection stability over time, multi-host behavior, failure recovery under load and independent acceptance remain outstanding.

## Browser, research and resilience checkpoint
- Real Chromium exercised streaming, single settlement, budget refusal, theme switching, registry, developer portal, the recorded HTTP benchmark view and provider observations. Frontend production build passed. Reproduce with `python scripts/browser_smoke.py` after building frontend. Desktop mock path verified. Keyboard, mobile and local-model browser coverage remain open.
- CPU XGBoost trained on the frozen grouped task pilot. Held-out task classification was 3/14 for XGBoost and 6/14 each for logistic regression and MLP. Saved booster, predictions, data hash, calibration and reload test in experiments/training/xgb-pilot/. No evidence yet for trained model preference or quality retention.
- Disposable PostgreSQL coverage run discovered 151 tests, with 150 passing and one optional skip. Six core modules measured 97.26% statement coverage and 69.16% branch coverage, or 88.97% combined. Scope and reproduction in experiments/coverage/README.md.
- `python -m evaluation.recovery_load` verifies a 100-request injected ASGI outage, open-circuit rejection, half-open probe and 100 successful post-recovery completions. Every failed reservation rolled back. Raw observations in experiments/reliability/gateway-recovery.json.
- Added four verified resume bullets and 30 implementation-specific interview answers. A public demo, broad real preference data, semantic cache, production cloud settlement, deployed OTel monitoring and the exhaustive independent audit remain unfinished.

## Arithmetic response reuse and observability

The gateway supports opt-in symbolic reuse for deterministic mock arithmetic. The allowlist, versioned keys and fallback behavior are implemented in backend/semantic.py and backend/app.py. The administrator metrics endpoint reports cache lookups, resident entries and serialized bytes. NEXUS_CACHE_TTL_SECONDS configures expiry. API_REFERENCE.md documents the settings.

The 148-pair offline study observed 0 false hits among 124 inequivalent pairs and reused 21 of 24 equivalent pairs. A loopback HTTP check verified a free equivalent answer, tenant isolation, changed-instruction refusal at zero budget, and invalidation. See experiments/semantic-cache/ for the labeled decisions, commands and scope.

Verification with temporary PostgreSQL discovered 160 tests, passed 159 and skipped the optional XGBoost environment. The skipped XGBoost test passed separately in its CPU environment. All six evaluation tests passed. Combined statement and branch coverage across the six tracked core modules measured 89.24%. Reproduce with python -m evaluation.core_coverage, python -m unittest tests.test_xgb_pilot -v in the CPU XGBoost environment, python -m unittest discover -s evaluation -v, and python -m evaluation.semantic_cache_http.

The updated requirement matrix records 85/269 verified rows. Embedding-based reuse, gateway miss coalescing and provider-native caching remain open at this checkpoint. No paid providers or hosted deployment were used.

## Concurrent cache misses, receipt compatibility and playground controls

The cache flight coordinator bounds active keys and waiters, groups concurrent equivalent requests within one worker, and releases claims after failed or cancelled work. Nine simultaneous callers produced one mock dispatch and nine independent receipts in the exact and arithmetic-equivalence tests. Committed idempotency receipts bypass cache admission, including historical request formats from before either cache flag existed. Implementation and regression cases are in backend/cache_flight.py, backend/app.py, tests/test_gateway_flight.py and tests/test_cache_compatibility.py.

In eight paired 64-request trials, 1,024 completions returned correct arithmetic answers. Each cache-enabled trial recorded 48 hits and 16 misses on this intentionally repetitive workload. Spending fell from 752 to 189 simulated microdollars per sequence (74.87%). Average sequential throughput was 1,101.0 requests/s with caching off and 1,106.0 with caching on. The paired 95% bootstrap interval for the difference crossed zero. Details and reproduction are in experiments/cache-performance/. This experiment compares cache settings on mock-small. It cannot establish the strongest-model routing acceptance targets.

The playground offers exact or arithmetic reuse for single mock requests. The production frontend build and Chromium test passed, including a distinct prompt answered from cache with zero usage. The PostgreSQL-backed suite ran 166 tests, passed 165 and skipped one optional XGBoost test that passed separately. Six evaluation tests passed. The loopback Uvicorn cache check passed. Coverage remained 89.24% combined across the six specified modules.

The audit matrix records 87/269 verified requirements (32.3%). Phase 7 still requires embedding-based and provider-native caching. Distributed cache coordination, broader live-model quality comparisons and public deployment remain outstanding. No paid calls were made.

# Ordered implementation roadmap
Phase numbers match the master specification. Complete each implementation gate with evidence; an external blocker may be recorded explicitly while independent work proceeds.

| Phase | Deliverable | Acceptance gate |
|---|---|---|
| 1 | Architecture and repository setup | All component contracts, diagrams, ADRs and repository boundaries reviewed; docs/PHASE_1_ACCEPTANCE.md |
| 2 | Multi-provider gateway | Capability registry, configurable pricing, JSON/streaming, cancellation, Ollama and three HTTP adapters, timeout/fallback fault contracts; live compatibility requires authorized smoke tests |
| 3 | Intelligent routing | Seven strategies, deduplicated train/validation/test sets, classifier comparison and calibrated held-out scores |
| 4 | Adaptive compute | Candidate, verifier, early-stop, search and resource-bound tests; baselines and budget accounting |
| 5 | Multi-objective optimization | Normalized configurable utility, hard constraint tests, Pareto/replay comparisons and coverage |
| 6 | Distributed state | Transactional organization/user/day/month limits, recovery, PostgreSQL and Redis concurrency/fault tests |
| 7 | Caching/performance | Tenant-safe keys, TTL/invalidation, deduplication, opt-in semantic cache with measured false hits |
| 8 | Evaluation | Licensed diverse dataset manifests, 5000 examples where feasible, confidence intervals, ablations and raw reports |
| 9 | Reliability/security | RBAC, managed keys, redaction, rate/size limits, SSRF and fault tests, vulnerability scans |
| 10 | Frontend | All nine requested pages with real data, accessible controls and browser end-to-end tests |
| 11 | Observability/load | OTel/Prometheus/Grafana, measured 10/100/500/1000-client load, burst/soak/failure evidence |
| 12 | Deployment | Clean container setup, optional scalable profile, CI gates and verified deployment or explicit hosting blocker |
| 13 | Measurable targets | Report actual cost/quality/overhead/concurrency/coverage and budget outcomes, including failed targets |
| 14 | Portfolio/docs | Final docs, screenshots, verified resume bullets, 30 implementation-based interview answers |
| 15 | Independent audit | Clean setup plus every endpoint, migration, UI and control reviewed against requirement matrix |

Next active phase: 2. Existing later-phase prototypes remain partial until their own gates pass. Paid gateway integration must implement uncertain billing handling before reuse of mock rollback semantics.

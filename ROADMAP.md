# Implementation roadmap
1. Offline vertical slice: gateway, deterministic models, rule routing, SQLite reservations, SSE, dashboard. Gate: backend tests and frontend build.
2. Provider reliability: real adapters, deadlines, bounded fallback, breaker, fault tests. Gate: contract tests and authorized live smoke checks.
3. Learned routing: licensed datasets, deduplicated splits, calibration and held-out comparisons. Gate: reproducible training and leakage audit.
4. Adaptive compute: verified candidate artifacts, bounded allocation, outcome graders. Gate: budget and cancellation tests.
5. Distributed operation: PostgreSQL, Redis, expiration recovery, daily/monthly quotas. Gate: multi-process fault tests.
6. Cache and security: tenant-scoped caching, RBAC, redaction, SSRF defenses. Gate: adversarial tests.
7. Evaluation: 5,000 diverse licensed tasks, paired CIs, ablations, load and soak experiments. Synthetic arithmetic is only a harness smoke benchmark.
8. Full dashboard, telemetry, containers, CI, deployment, independent audit. Gate: clean setup and verified public deployment.

These are implementation gates, not completed claims. See IMPLEMENTATION_STATUS.md for current evidence.

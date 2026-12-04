# Benchmark report
Locally measured software smoke benchmark; provider responses and prices are simulated. Dataset original-arithmetic-v1 comprises 5,000 unique deterministic arithmetic expressions (seed 20261204). Three policies execute 15,000 direct mock calls. Both model names use the same arithmetic implementation.

| Policy | Exact match | Bootstrap 95% CI | Artificial total tariff units | Router p95 ms |
|---|---:|---|---:|---:|
| Cheapest | 100% | [100%,100%] | 25000 | 0.001019 |
| Strongest | 100% | [100%,100%] | 125000 | 0.000978 |
| Rules | 100% | [100%,100%] | 25000 | 0.001023 |

The apparent 80% tariff reduction is constructed by identical mock capabilities and a 5:1 price ratio. It does NOT establish real inference savings or 95% quality retention. Degenerate bootstrap intervals describe this sampled synthetic dataset, not generalization confidence. In-process timings exclude HTTP, SQLite and real inference. No 1000-client test or live-provider benchmark has run.

Hardware: Intel Core i7-1255U, 12 logical CPUs, Linux x86_64, Python 3.14.10. Exact platform, dataset SHA256, 500-replicate bootstrap configuration, raw responses and measurements are in experiments/offline/. Reproduce using the commands in evaluation/README.md. Benchmark tariff accounting differs from conservative gateway accounting and must not be combined with ledger spending.

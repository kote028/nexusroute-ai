# Benchmark report
Locally measured software smoke benchmark; provider responses and prices are simulated. Dataset original-arithmetic-v1 comprises 5,000 unique deterministic arithmetic expressions (seed 20261204). Three policies execute 15,000 direct mock calls. Both model names use the same arithmetic implementation.

| Policy | Exact match | Bootstrap 95% CI | Artificial total tariff units | Router p95 ms |
|---|---:|---|---:|---:|
| Cheapest | 100% | [100%,100%] | 25000 | 0.001019 |
| Strongest | 100% | [100%,100%] | 125000 | 0.000978 |
| Rules | 100% | [100%,100%] | 25000 | 0.001023 |

The apparent 80% tariff reduction is constructed by identical mock capabilities and a 5:1 price ratio. It does NOT establish real inference savings or 95% quality retention. Degenerate bootstrap intervals describe this sampled synthetic dataset, not generalization confidence. In-process timings exclude HTTP, SQLite and real inference. No 1000-client test or live-provider benchmark has run.

Hardware: Intel Core i7-1255U, 12 logical CPUs, Linux x86_64, Python 3.14.10. Exact platform, dataset SHA256, 500-replicate bootstrap configuration, raw responses and measurements are in experiments/offline/. Reproduce using the commands in evaluation/README.md. Benchmark tariff accounting differs from conservative gateway accounting and must not be combined with ledger spending.

## In-process concurrency experiment (2026-12-05)
Reproduce: `python -m evaluation.load --requests 1000`. Raw results/hardware: experiments/load/asgi.json. Four stages sent 1000 requests each through the actual ASGI gateway with mock providers and isolated SQLite databases.

| Pending-task limit | Successful HTTP responses | Throughput req/s | p95 request ms | Unreleased reserved microUSD |
|---|---:|---:|---:|---:|
| 10 | 1000/1000 | 1441.90 | 4.47 | 0 |
| 100 | 1000/1000 | 1398.43 | 50.19 | 0 |
| 500 | 1000/1000 | 1397.16 | 211.90 | 0 |
| 1000 | 1000/1000 | 1367.74 | 436.56 | 0 |

These are pending async tasks, not 1000 network connections. Synchronous SQLite serializes substantial work. Latency excludes waiting for the semaphore, but includes gateway/accounting work after admission. Single finite bursts have no confidence intervals and do not establish sustained production capacity, internal routing overhead or upstream model latency. Locust, sockets, resource saturation, burst/soak/failure recovery and repeated confidence-interval runs remain required.

## Locust HTTP burst measurements
One Uvicorn worker served mock arithmetic completions over loopback TCP to Locust 2.39.1 on the same host. Each user waited for its stage to finish spawning and then submitted three sequential requests. Each request returned `42` and cost six simulated microdollars. Timing includes the HTTP client, server, inference and SQLite accounting. The hardware and raw results are in `experiments/load/http/report.json`, with final Locust logs alongside it.

| Spawned users | Requests | Errors | Requests/s | p95 ms | p99 ms |
|---:|---:|---:|---:|---:|---:|
| 10 | 30 | 0 | 758 | 21 | 25 |
| 100 | 300 | 0 | 883 | 270 | 300 |
| 500 | 1500 | 0 | 1003 | 1200 | 1300 |
| 1000 | 3000 | 0 | 1005 | 2300 | 2600 |

Every successful request had a committed ledger entry. Each stage ended with zero pending reservations. Throughput plateaued from 500 to 1000 users while tail latency rose. The experiment uses one burst per stage, so it supports no confidence interval or sustained-load capacity claim. Upstream LLM latency and internal routing overhead require separate measurements.

Reproduction from the repository root uses Python 3.13 for the load generator and the installed backend environment for the launcher.

```sh
python3.13 -m venv /tmp/nexus-loadenv
/tmp/nexus-loadenv/bin/pip install -r evaluation/http_load/requirements.txt
LOCUST_BIN=/tmp/nexus-loadenv/bin/locust python evaluation/http_load/run.py
```

## Response reuse on repeated arithmetic requests

Eight paired trials compared the same 64-request workload on mock-small with arithmetic caching enabled and disabled. All 1,024 gateway answers matched their targets. Each enabled sequence used 189 simulated microdollars versus 752 with caching disabled. The paired 95% bootstrap interval for the throughput difference included zero. This comparison measures cache reuse on a workload with 75% intentional repetition. The strongest-model routing cost and quality targets require a separate real-model experiment. See [trial results, hardware and reproduction commands](experiments/cache-performance/README.md).

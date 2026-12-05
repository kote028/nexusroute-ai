# Cache-on versus cache-off gateway measurement

Each of eight paired trials used two fresh SQLite databases and a fresh gateway per condition. One authenticated tenant submitted 64 sequential chat completions to each gateway. Sixteen distinct integer additions were presented four times across three text formats, including swapped operands. The repeated prompts were interleaved using seed 57. Trial pairs alternated which condition ran first. All 1,024 answers matched their arithmetic targets and all receipts reconciled with their tenant ledger.

| Per 64-request trial | Cache off | Symbolic arithmetic cache on |
|---|---:|---:|
| Lookup hits / misses | 0 / 0 | 48 / 16 |
| Peak serialized cache payload bytes | 0 | 608 |
| Simulated cost in microusd | 752 | 189 |
| Mean sequential gateway requests/s across trials | 1,101.0 | 1,106.0 |

Savings totaled **4,504 simulated microusd (74.87%)** across the eight matched sequences. The request mix includes 75% reusable prompts by design. The paired mean throughput difference was +5.01 requests/s with a 95% percentile bootstrap interval of -10.84 to +30.22 requests/s (10,000 resamples of the eight trial pairs, seed 57). The interval describes one short sequential run on this host.

Timings cover the authenticated ASGI endpoint, local mock call or cache lookup, and ledger operations through HTTPX's in-process ASGI transport. Network transport and process startup are excluded. Cache payload memory counts serialized stored answers and finish reasons. Interpreter, key and container overhead are excluded. Pricing is the configured mock-small price, and no live provider was called. Hardware and software details and individual paired measurements appear in `results.json`.

Reproduce from the repository root with gateway dependencies installed.

```sh
python3 -m evaluation.cache_performance > /tmp/cache-performance.json
```

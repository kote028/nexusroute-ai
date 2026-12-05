# Arithmetic cache reuse experiment

The test asks whether the gateway's symbolic arithmetic signature would allow one prompt to reuse the other prompt's answer. The checked-in JSON contains every prompt pair, its label and the signature-based decision.

The 148 pairs cover formatting, operand order, changed operators or operands, extra instructions, unsupported syntax and equivalent expressions with different operands. Each pair has a predefined label. The evaluator also compares the two full deterministic mock responses and rejects the run if the label disagrees. Source and candidate receive the same 256-token output cap.

| Observation | Count |
|---|---:|
| Reuse matched identical answers | 21 |
| Reuse returned different answers | 0 |
| Bypass avoided a different answer | 124 |
| Bypass missed identical answers | 3 |

The false-hit fraction was 0/124 among inequivalent pairs and 0/21 among predicted hits. Recall was 21/24 (87.5%). These template-derived pairs form a fixed regression suite. They share operand sets and have no probability sampling design, so the fractions describe this suite only. The experiment exercises the key function and local deterministic provider. It does not measure gateway throughput, cache occupancy, real model accuracy or live billing.

Reproduce from the repository root with Python 3.10 or later.

```bash
python3 -m evaluation.semantic_cache_eval > /tmp/nexusroute-cache-eval.json
diff -u experiments/semantic-cache/arithmetic-pairs-v1.json /tmp/nexusroute-cache-eval.json
```

## Gateway acceptance over HTTP

Run `python3 -m evaluation.semantic_cache_http` from the repository root with the gateway dependencies installed. The test starts a single Uvicorn worker on an ephemeral loopback port, provisions two demo tenants, and uses a temporary SQLite database.

The observed cold request `Calculate 17 + 25?` cost 19 simulated microusd. The reordered request `25+17` returned `42` with zero budget, zero recorded tokens and zero cost. Three zero-budget requests returned HTTP 402: the reordered request under the second tenant, a changed operator under the first tenant, and an added output-format instruction. The first tenant had two completed requests at that point. After invalidation, `25+17` cost 6 simulated microusd. The cold costs differ because the mock counts input bytes and the prompt lengths differ.

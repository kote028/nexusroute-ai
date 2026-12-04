# Offline evaluation

This module measures software behavior on original, procedurally generated arithmetic cases. It is **not** MMLU/GSM8K/MATH, a learned model evaluation, or evidence of real provider quality or cost savings. Mock tariffs are synthetic credit units; no API charges occur.

The deterministic generator produces unique prompts; its source is the dataset provenance and version (`dataset.py`, v1, seed 20261204, project MIT license). Operand ranges are 1–99999 and operators are addition, subtraction and multiplication. This narrow dataset is not diverse enough to satisfy the project's 5,000 diverse benchmark target. No train/test split is claimed because no learning or policy tuning occurs.

Run tests: `python -m unittest evaluation.test_statistics`.

`statistics.py` supplies seeded percentile bootstrap mean intervals, paired policy differences, Pareto filtering, and full-information replay. Replay explicitly counts absent counterfactual outcomes rather than inventing them. Available-outcome coverage does not remove selection bias.

Run the actual backend router and mock provider on 5,000 cases and three policies:

```sh
python -m evaluation.run --count 5000 --output experiments/offline
python -m unittest discover -s evaluation -v
```

Artifacts contain the complete generated dataset, raw per-request records and summary with hardware, dataset hash, synthetic pricing assumptions, seeded 500-replicate percentile bootstrap accuracy intervals and paired accuracy differences. Because both mock models implement the same arithmetic function, their 100% exact-match scores and degenerate bootstrap intervals are expected by construction, not evidence about generalization. Fixed policy order and shared-host scheduling limit interpretation of microsecond-scale direct-call timings. No load, network, database, real provider, execution-based coding, or diversity claim is justified by this run.

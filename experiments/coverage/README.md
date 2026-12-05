# Core coverage measurement

Measured with CPython 3.14.10, coverage.py 7.10.7, a disposable UTF-8 PostgreSQL cluster and SQLite. The test runner discovered 166 tests and skipped one optional test. All executed tests passed.

| Module | Statements covered | Branches covered | Combined |
|---|---:|---:|---:|
| backend/compute.py | 32/32 | 13/20 | 86.54% |
| backend/ledger.py | 115/116 | 32/50 | 88.55% |
| backend/optimizer.py | 97/100 | 24/34 | 90.30% |
| backend/postgres_ledger.py | 134/134 | 41/62 | 89.29% |
| backend/providers.py | 22/22 | 2/2 | 100.00% |
| backend/registry.py | 98/107 | 37/46 | 88.24% |
| Aggregate | 498/511 | 149/214 | 89.24% |

The combined percentage divides covered statements and branch exits by all measured statements and exits. Scope includes the six listed modules. The coverage target of 85% is met on aggregate under this definition. Branch-only coverage is 69.63%. Inspect `core.json` for each missing line and branch.

Reproduce from the repository root after installing the project, ML and distributed dependencies. `initdb` and `pg_ctl` must be available. Run as an unprivileged OS user with Unix socket access. The harness requires PostgreSQL and fails if it cannot start the cluster. It requests an unused socket directory without enabling TCP.

```sh
python -m pip install coverage==7.10.7
python -m evaluation.core_coverage
```

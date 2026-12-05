# Verified portfolio achievements

- Built and exercised an authenticated local Llama 3 8B streaming gateway with provider-reported token usage and a single committed ledger charge on idempotent replay. Evidence in experiments/local/gateway-smoke.json.
- Implemented transactional PostgreSQL organization budgets and verified that exactly 10 of 100 competing three-microdollar reservations fit a 30-microdollar daily limit across two tenants. Reproduce with tests/test_postgres_gateway.py.
- Load-tested a SQLite-backed inference gateway over loopback HTTP with 1,000 Locust users, completing 3,000 mock requests at approximately 1,005 requests per second with zero failures and p95 latency of 2.3 seconds. Evidence in experiments/load/http/report.json.
- Trained and calibrated two seven-class task classifiers on grouped authored data, saved model parameters and reported held-out accuracy of 6/14 for both logistic regression and the neural network. Evidence in experiments/training/task-pilot/report.json.

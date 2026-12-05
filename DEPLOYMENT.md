# Deployment
Local backend: `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`.
Local frontend: `cd frontend && npm ci && npm run dev`.
Container configuration: `docker compose up --build`. This configuration is local-only, binds loopback, and uses a public offline demo credential. Container builds have not yet been verified. SQLite storage persists in a named volume.

No public deployment URL exists. A container host, account access and operational configuration remain required. Do not publish this demo with public demo authentication. PostgreSQL/Redis deployment, Kubernetes, Terraform, managed secrets, TLS, resource tuning, monitoring and load validation remain unfinished. Sites Worker hosting does not execute this Python backend.

## Optional Redis rate-limited profile
Install `pip install -r requirements-distributed.txt`. Configure NEXUS_REDIS_URL privately and run `uvicorn backend.distributed_app:build --factory`. NEXUS_RATE_ALGORITHM accepts token_bucket or sliding_window; NEXUS_RATE_CAPACITY defaults 60; NEXUS_RATE_INTERVAL_MS defaults 1000 (one-token refill interval for token bucket, total window length for sliding window). Authenticated requests consume tenant-scoped capacity. Redis failures return 503 and never bypass limits. This profile still uses SQLite accounting and does not support horizontally scaled accounting.

Set a separate NEXUS_METRICS_TOKEN to expose administrator-only /metrics. infra/monitoring contains Prometheus/Grafana configuration for actual nexus_http_* metrics. Those services have not been deployed or verified here. Token secrets must be supplied through runtime secret management. No OpenTelemetry exporter is enabled.

Operator quota configuration: Ledger.set_limits(tenant,daily_microusd=...,monthly_microusd=...). None disables that period limit. Budgets report current UTC quotas; reconciliation updates the original reservation periods. User-facing quota administration/RBAC remains pending.

## PostgreSQL ledger
Install `pip install -r requirements-distributed.txt` and set `NEXUS_POSTGRES_DSN` in the gateway environment before starting Uvicorn. Startup creates the `nexusroute` schema using `infra/postgres/001_ledger.sql`. Provision shared organizations and member tenant accounts with `PostgresLedger.provision_organization` and `provision(..., organization=...)` before the first gateway startup. Existing bindings are immutable. Gateway tenant provisioning preserves existing balances and organization membership. The default SQLite container image targets the laptop profile. PostgreSQL currently opens a synchronous connection per transaction.

For integration tests, set `NEXUS_TEST_POSTGRES_DSN` to a disposable database with schema creation privileges and run `python -m unittest tests.test_postgres_gateway -v`. Each test creates and removes its own randomly named schema.

# ADR 001 — Modular monolith before distributed services
Status: accepted for laptop profile.

Context: accounting, routing and cancellation share request state. Introducing network boundaries now would require distributed reservation recovery before any real scaling need exists.

Decision: one FastAPI process hosts gateway orchestration; Python modules hold routing, adapters, reliability, verification and accounting. Next.js runs separately as a presentation layer. Evaluation runs as an offline CLI. SQLite is the default transactional store. PostgreSQL and Redis are planned production profiles, not currently implemented services.

Consequences: a request has a single process owner and an auditable reservation boundary. SQLite serializes writers and synchronous database work can block the event loop. Multiple application replicas require PostgreSQL migrations, shared rate limits and fenced reservation recovery before supported use. Extract evaluation workers first when benchmark workloads compete with interactive traffic; extract other services only with measured contention or isolation needs.

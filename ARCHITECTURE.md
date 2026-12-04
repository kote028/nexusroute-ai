# NexusRoute AI architecture
A modular monolith keeps request authorization, routing, and accounting within one auditable boundary. Offline models run without credentials or GPUs. Future providers implement the same asynchronous contract; paid dispatch remains disabled until billing guarantees are tested.

```mermaid
flowchart LR
 UI[Next.js dashboard] --> API[FastAPI gateway]
 API --> Auth[Tenant authentication]
 Auth --> Router[Compatibility and rule router]
 Router --> Ledger[SQLite reservation ledger]
 Ledger --> Provider[Deterministic mock provider]
 Provider --> Reconcile[Usage reconciliation]
 Reconcile --> SSE[SSE response]
 Eval[Offline evaluation] --> Router
```

```mermaid
sequenceDiagram
 participant C as Client
 participant G as Gateway
 participant L as Ledger
 participant P as Provider
 C->>G: authenticated completion + budget
 G->>G: validate and route
 G->>L: atomic maximum-cost reservation
 L-->>G: accepted or rejected
 G->>P: bounded completion
 P-->>G: answer and usage
 G->>L: reconcile or rollback on failure
 G-->>C: JSON or SSE
```

```mermaid
erDiagram
 TENANT ||--o{ RESERVATION : owns
 TENANT ||--o{ AUDIT : records
 RESERVATION ||--o{ AUDIT : produces
 TENANT { string id PK }
 RESERVATION { string id PK int reserved_microusd string state }
 AUDIT { int id PK string event }
```

## Decisions
ADR-001: SQLite first, using transactions for local concurrency. PostgreSQL required before horizontally scaled production deployment; no distributed guarantee is claimed.
ADR-002: Integer microdollars avoid floating-point accounting drift. Mock prices are simulations, not invoices.
ADR-003: No learned confidence claim from keyword routing. Real calibration requires held-out preference data.
ADR-004: Buffer deterministic mock completion before SSE transmission where necessary for accounting. This does not measure upstream token streaming latency.
ADR-005: Keep the explicit Next.js frontend and Python backend; Sites Worker hosting cannot directly run this Python/SQLite deployment. Supply container deployment configuration rather than publishing a disconnected static dashboard.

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

## Complete target component map
Solid connections below define intended call boundaries; this is a target design, not a claim that all components exist.

```mermaid
flowchart TD
 subgraph Presentation
 Dashboard[Administrative dashboard]
 Playground[Developer playground]
 end
 subgraph GatewayProcess[Modular gateway process]
 Gateway[Unified inference gateway]
 Classifier[Query complexity classifier]
 Router[Intelligent model router]
 Confidence[Confidence estimation]
 Allocator[Dynamic budget allocator]
 Compute[Test-time compute orchestrator]
 Verifier[Response verification]
 Providers[Provider abstraction]
 Ledger[Transactional credit ledger]
 Telemetry[Observability and telemetry]
 end
 Dashboard --> Gateway
 Playground --> Gateway
 Gateway --> Classifier
 Classifier --> Router
 Confidence --> Router
 Router --> Allocator
 Allocator --> Ledger
 Allocator --> Compute
 Compute --> Providers
 Compute --> Verifier
 Verifier --> Confidence
 Gateway --> Telemetry
 Providers --> Telemetry
 Ledger --> Telemetry
 Evaluation[Evaluation and benchmarking] --> Providers
 Evaluation --> Verifier
 Replay[Offline policy replay simulator] --> Router
 Evaluation --> Replay
```

| Component | Contract and ownership | Current implementation |
|---|---|---|
| Gateway | Validated tenant request → completion or typed failure; own reservation lifecycle | backend/app.py |
| Provider abstraction | Messages, model, output bound → text and validated usage; never choose tenant | backend/adapters.py, providers.py; live adapters disconnected |
| Router | Request features + compatible registry → ranked choice and reasons | providers.py rules only |
| Classifier | Prompt features → task label and difficulty distribution | Planned; keyword difficulty only |
| Confidence | Verifier evidence + calibrated prediction → uncertainty estimate | Planned; confidence is null |
| Allocator | Request ceiling + available credits + candidates → executable call bounds | app.py and compute.py; mock only |
| Orchestrator | Bounded candidate plan → selected final answer and aggregate usage | compute.py; no beam search |
| Verifier | Prompt and final answer/artifact → verdict and verifier identity | app.py arithmetic heuristic |
| Ledger | Tenant-scoped reserve/commit/rollback → durable integer balances and audit | ledger.py SQLite |
| Evaluation | Versioned records + policy → raw outcomes and statistical summaries | evaluation/ |
| Replay | Logged alternatives + candidate policy → supported outcomes and coverage | evaluation/statistics.py |
| Telemetry | Correlation ID and sanitized stage events → metrics/traces | Planned; no production telemetry |
| Admin dashboard | Authenticated tenant summaries → current usage display | frontend/app/page.tsx, limited pages |
| Playground | User settings → authenticated gateway request and streamed result | frontend/app/page.tsx |

## Current physical database schema
The earlier ER sketch is conceptual. This diagram records current SQLite columns. Relationships are application-enforced; SQL foreign keys and organization tables are not present yet.

```mermaid
erDiagram
 accounts ||--o{ reservations : owns
 accounts ||--o{ audit : records
 reservations ||--o{ audit : emits
 accounts {
  TEXT tenant PK
  INTEGER balance
 }
 reservations {
  TEXT id PK
  TEXT tenant
  TEXT key
  TEXT fingerprint
  INTEGER amount
  TEXT state
  REAL expires
  TEXT result
 }
 audit {
  INTEGER id PK
  TEXT tenant
  TEXT reservation
  TEXT event
  INTEGER amount
  REAL created
 }
```

Unique reservation identity is `(tenant, key)`; payload fingerprint conflicts fail. Reservation states are reserved, committed and rolled_back. Stored completion results may contain sensitive output: storage protection and retention remain required production controls.

## Failure and cancellation sequence
```mermaid
sequenceDiagram
 participant G as Gateway
 participant L as Ledger
 participant C as Compute
 participant P as Mock provider
 G->>L: reserve aggregate maximum
 loop bounded candidates
  G->>C: remaining budget and per-call maximum
  C->>C: reject before dispatch if unaffordable
  C->>P: one bounded call
  P-->>C: final answer and usage
  C->>C: verify and stop early when accepted
 end
 alt mock computation succeeds
  G->>L: commit total candidate usage once
  G-->>G: stream buffered selected answer
 else mock failure or cancellation before settlement
  G->>L: rollback reservation
 end
```

Paid billing uncertainty requires the additional lifecycle described in [ADR 002](docs/adr/002-accounting-and-uncertain-billing.md). Disconnecting after mock settlement does not refund completed computation.

## Repository boundaries and decisions
Application code lives in backend/ and frontend/. ml/ owns future learned artifacts, datasets/ owns data provenance and split manifests, evaluation/ owns offline graders and analysis, experiments/ owns measured records, infra/ owns deployment inputs, and docs/ owns design decisions and phase evidence. Runtime secrets and databases stay ignored.

Detailed decisions: [modular monolith](docs/adr/001-modular-monolith.md), [accounting](docs/adr/002-accounting-and-uncertain-billing.md), [evidence and learning](docs/adr/003-evidence-and-learning.md). Independent service extraction requires measured scaling or isolation justification. Public deployment requires production authentication and accounting controls; current local demonstration does not satisfy that boundary.

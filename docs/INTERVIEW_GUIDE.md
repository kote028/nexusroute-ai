# NexusRoute engineering interview guide

| # | Question | Answer grounded in the implementation |
|---|---|---|
| 1 | Why reserve before dispatch? | Two simultaneous requests could both pass a balance read. An atomic reservation makes in-flight liability visible before either starts inference. |
| 2 | Why integer microdollars? | Integer multiplication and upward rounding support deterministic reconciliation across requests and avoid floating-point balance drift. |
| 3 | What does PostgreSQL lock first? | The organization account precedes the tenant account. A consistent order prevents two members from overspending their shared pool. |
| 4 | How does a retry avoid duplicate charges? | The ledger scopes the idempotency key to the tenant and compares payload fingerprints. A committed match replays the stored result. |
| 5 | What happens if a key is reused with different messages? | The fingerprint changes and the gateway returns a conflict. |
| 6 | How do refunds behave across midnight? | Reservations record their original UTC day and month. The unused amount is returned against those periods. |
| 7 | Why restrict expiration recovery? | An expired database record alone cannot prove computation stopped. The mock recovery operation requires stopped workers. |
| 8 | Why keep cloud dispatch disabled? | Provider transport failures can leave an unknown invoice. The current refund lifecycle is verified for mock and zero-tariff local execution. |
| 9 | What limits an adaptive candidate? | Before every call the orchestrator checks remaining budget against maximum input/output cost. A finite deadline and candidate limit bound work. |
| 10 | What was the adaptive billing bug? | The gateway counted both candidate costs and the selected candidate again. Reconciliation now charges aggregate candidate usage once. |
| 11 | What does the verifier actually establish? | For supported simple arithmetic it independently checks the final numeric answer. Other answers can be selected by majority and remain unverified. |
| 12 | Why is a majority of deterministic samples weak evidence? | Repeating the same solver can reproduce the same mistake every time. Agreement alone does not estimate correctness. |
| 13 | How is an exact cache hit billed? | A distinct request records zero additional model usage and cost. Replaying an existing idempotency key preserves its original receipt. |
| 14 | Which fields isolate cached answers? | Tenant, permission scope, model configuration, message roles/content, prompt version and response settings contribute to a stable hash. |
| 15 | What if invalidation races with a miss? | The gateway records an epoch before computation and only stores a result if the tenant epoch still matches. |
| 16 | What is the difference between token bucket and sliding window? | A bucket refills capacity continuously. A sliding window counts requests within a moving interval. Both decisions execute atomically in Lua. |
| 17 | How does Redis failure affect admission? | When the Redis rate-limited profile is enabled the authenticated request fails with 503 before dispatch. |
| 18 | What selects an optimizer candidate? | First filter hard constraints, then rank feasible candidates by weighted quality, normalized cost and latency, and failure risk. |
| 19 | Why return a Pareto frontier? | It reveals candidates for which no alternative improves one objective without worsening another. This helps inspect weight-sensitive choices. |
| 20 | Can a preview authorize dispatch? | The preview reads a balance snapshot. Actual inference must recheck and reserve atomically because another request may have spent credits. |
| 21 | What does the task-classification pilot predict? | One of seven task categories. Labels do not measure which provider would give the better answer. |
| 22 | How does the pilot reduce leakage? | It groups authored families and lexical near-duplicates before stratified splitting and fits vocabulary only on training prompts. |
| 23 | How is probability calibration measured? | Temperature is selected on validation NLL. Held-out multiclass Brier score and binned expected calibration error accompany accuracy. |
| 24 | Why can offline replay be inconclusive? | A logged action does not supply the unseen alternative response. Unsupported counterfactuals must be counted or excluded explicitly. |
| 25 | Why do the 5000 arithmetic examples fail to prove savings? | Both mock model names use the same solver. Their tariffs determine the apparent cost difference by construction. |
| 26 | How do the two streaming paths differ? | Mock responses settle before buffered SSE delivery. The local path forwards actual Ollama NDJSON deltas and reconciles provider-reported usage. |
| 27 | How does a circuit breaker recover? | After its cooldown it permits a probe. A successful probe closes the circuit and a failed one reopens it. |
| 28 | What did 1000 Locust users measure? | A synchronized loopback burst through one Uvicorn worker and SQLite. Its end-to-end latency includes HTTP and accounting. |
| 29 | How does telemetry control cardinality? | Route and method labels are bounded. Generated request IDs can correlate logs without using prompt, tenant or credential values as metric labels. |
| 30 | What limits scaling today? | Synchronous database work can block the event loop, process-local cache and breaker state differ between replicas, and production failover needs additional tests. |

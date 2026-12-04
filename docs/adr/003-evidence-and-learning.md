# ADR 003 — Separate simulations, measurements and learned policies
Status: accepted.

Mock tariffs and deterministic answers are simulation inputs. HTTP timings, routing timings and test outcomes are local measurements. Only responses obtained from identified real providers qualify as live results. The same deterministic arithmetic implementation backs both mock model names, so price comparisons do not establish model quality retention.

Rules expose no calibrated probability. A learned router requires versioned licensed data, duplicate and near-duplicate grouping before splitting, train-only feature fitting, validation-only policy tuning and held-out reporting. Record Brier score, expected calibration error and confidence intervals. Semantic similarity is not confidence. Verifier acceptance is task-specific evidence; arithmetic verification does not generalize to coding or factual accuracy.

Keep runtime model artifacts separate from evaluation records. Never train on held-out replay outcomes. Counterfactual replay must report coverage and exclude unsupported alternative-model claims.

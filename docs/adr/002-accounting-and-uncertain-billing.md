# ADR 002 — Reserve maximum cost before dispatch
Status: accepted; verified for mocks only.

Use nonnegative integer microdollars. Resolve tenant identity from authenticated credentials. Reserve once atomically under tenant-scoped idempotency before invoking any model. Adaptive sampling checks remaining reservation against each candidate's maximum price before invoking it. Commit summed usage once and return unused reservation; never charge the selected candidate again.

Mock failures can roll back because no external bill exists. Paid requests require additional lifecycle states: submitted, billing-unknown, reconciled. A timeout or cancellation must not automatically refund an upstream request. Usage tiers, cached input, reasoning tokens and delayed invoices must have provider-specific reconciliation. Reserve unknown liability until reconciliation or an operator decision; fail closed if accounting is unavailable. Existing mock rollback behavior cannot be reused unchanged for paid dispatch.

Expiration alone is not evidence that upstream computation stopped. Current recovery requires stopped workers. Distributed recovery needs leases with fencing tokens and provider idempotency where available. This is a future implementation gate, not a supported production guarantee.

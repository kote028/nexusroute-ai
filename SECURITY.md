# Security
This is an offline engineering prototype, not a production-certified gateway. Do not expose demo authentication publicly. No paid adapters are enabled. Report vulnerabilities privately to the repository maintainer; no reporting email is configured yet.

Do not commit secrets. Runtime database files and environment files are ignored. Reverse-proxy TLS, managed identity, key rotation, RBAC, rate limiting, quotas, dependency scanning and an independent review are prerequisites for public operation. Mock outputs are untrusted text. The frontend must render them as text, never HTML. Generated code is never executed.

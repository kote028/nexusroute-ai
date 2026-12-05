# HTTP metrics monitoring configuration
The backend telemetry module exposes process-local Prometheus counters, cumulative latency histogram buckets and in-flight gauge. Root application integration must expose `/metrics` behind administrator-only bearer authentication. Ordinary tenant keys must not read global service metrics. Set the dedicated administrator credential in `/run/secrets/nexus_metrics_token` for Prometheus; never commit it. The provided scrape configuration expects `backend:8000` on the same private network.

Mount prometheus.yml as the Prometheus configuration. Mount grafana/provisioning under /etc/grafana/provisioning and grafana/dashboards under /var/lib/grafana/dashboards. The dashboard reads actual request counts, server failures, p95 full-request duration and in-flight work. There are no demonstration metrics or invented panels. Full-request timing includes stream delivery; it is not internal routing overhead or time to first token. Cancellations use status label 499. Unknown paths map to `other` and unknown methods to `OTHER`, preventing user-controlled label cardinality.

Metrics/logging intentionally exclude prompts, responses, API keys, request query strings and tenant identities. A generated X-Request-ID is emitted and logged; inbound request IDs are not trusted. These are HTTP-level metrics only; per-stage spans, provider token counters, cross-process aggregation and OpenTelemetry SDK/exporters remain unfinished.

The configuration was source-reviewed against official documentation but Prometheus/Grafana containers have not been started or scrape/dashboard rendering tested in this environment. A running exporter and services are required for data to appear. Do not claim a deployed monitoring stack from these files.

Sources consulted:
- https://prometheus.io/docs/prometheus/latest/configuration/configuration/
- https://grafana.com/docs/grafana/latest/administration/provisioning/

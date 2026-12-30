# nginx-slo-exporter

[![ci](https://github.com/qwertqaze102-prog/nginx-slo-exporter/actions/workflows/ci.yml/badge.svg)](https://github.com/qwertqaze102-prog/nginx-slo-exporter/actions/workflows/ci.yml)

Zero-dependency Prometheus exporter that tails Nginx JSON access logs and exposes request counts (by method, status, and status class) plus a request duration histogram. Ships with a matching `log_format` snippet and Prometheus 5xx burn-rate alert rules.

![nginx-slo-exporter pipeline](assets/slo-flow.svg)

## Nginx config

Include [`nginx/log_format.conf`](./nginx/log_format.conf) in your `http {}` block, then run the exporter:

```bash
python3 exporter.py --log /var/log/nginx/access.json --port 9118
```

Metrics are served at `http://localhost:9118/metrics`; liveness probe at `/healthz`.

## Alert rules

[`alerts/slo_burnrate.yml`](./alerts/slo_burnrate.yml) contains fast-burn (5m/1h) and slow-burn (6h) error-ratio alerts validated with `promtool check rules` in CI.

## Grafana dashboard

[`grafana/dashboards/nginx-slo-burnrate.json`](./grafana/dashboards/nginx-slo-burnrate.json) visualizes RPS by status class, 5xx error ratio against fast/slow burn thresholds, request latency quantiles (`p50`/`p95`/`p99`), and log parse errors. Provisioning config is included at [`grafana/provisioning/dashboards/nginx-slo.yml`](./grafana/provisioning/dashboards/nginx-slo.yml).

## Container images & signature verification

Release builds publish multi-arch images (`linux/amd64`, `linux/arm64`) to `ghcr.io/qwertqaze102-prog/nginx-slo-exporter` signed with keyless Sigstore `cosign`:

```bash
cosign verify ghcr.io/qwertqaze102-prog/nginx-slo-exporter:v1.0.0 \
  --certificate-identity-regexp='^https://github\.com/qwertqaze102-prog/nginx-slo-exporter/' \
  --certificate-oidc-issuer='https://token.actions.githubusercontent.com'
```

## Tests

```bash
python3 -m pytest -q
```

## License

MIT

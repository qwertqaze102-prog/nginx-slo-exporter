# nginx-slo-exporter

[![ci](https://github.com/qwertqaze102-prog/nginx-slo-exporter/actions/workflows/ci.yml/badge.svg)](https://github.com/qwertqaze102-prog/nginx-slo-exporter/actions/workflows/ci.yml)

Zero-dependency Prometheus exporter that tails Nginx JSON access logs and exposes request counts (by method, status, and status class) plus a request duration histogram. Ships with a matching `log_format` snippet and Prometheus 5xx burn-rate alert rules.

## Nginx config

Include [`nginx/log_format.conf`](./nginx/log_format.conf) in your `http {}` block, then run the exporter:

```bash
python3 exporter.py --log /var/log/nginx/access.json --port 9118
```

Metrics are served at `http://localhost:9118/metrics`; liveness probe at `/healthz`.

## Alert rules

[`alerts/slo_burnrate.yml`](./alerts/slo_burnrate.yml) contains fast-burn (5m/1h) and slow-burn (6h) error-ratio alerts validated with `promtool check rules` in CI.

## Tests

```bash
python3 -m pytest -q
```

## License

MIT

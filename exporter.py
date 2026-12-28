#!/usr/bin/env python3
"""Minimal Prometheus exporter for Nginx JSON access logs (stdlib only)."""
from __future__ import annotations

import argparse
import json
import pathlib
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUCKETS = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]


class MetricsStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.counts: dict[tuple[str, str, str], int] = {}
        self.bucket_counts: list[int] = [0] * len(BUCKETS)
        self.latency_count = 0
        self.latency_sum = 0.0
        self.parse_errors = 0

    def ingest_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        try:
            rec = json.loads(line)
            status = int(rec.get("status", 0))
            method = str(rec.get("method", "UNKNOWN")).upper()
            rt = float(rec.get("request_time", 0.0))
        except (ValueError, TypeError):
            with self._lock:
                self.parse_errors += 1
            return

        status_class = f"{status // 100}xx" if 100 <= status <= 599 else "other"
        key = (method, str(status), status_class)
        with self._lock:
            self.counts[key] = self.counts.get(key, 0) + 1
            self.latency_count += 1
            self.latency_sum += rt
            for idx, bound in enumerate(BUCKETS):
                if rt <= bound:
                    self.bucket_counts[idx] += 1

    def render(self) -> str:
        lines = [
            "# HELP nginx_http_requests_total Total HTTP requests parsed from JSON access log",
            "# TYPE nginx_http_requests_total counter",
        ]
        with self._lock:
            for (method, status, sclass), val in sorted(self.counts.items()):
                lines.append(
                    f'nginx_http_requests_total{{method="{method}",status="{status}",status_class="{sclass}"}} {val}'
                )
            lines.extend([
                "# HELP nginx_http_request_duration_seconds Request duration histogram",
                "# TYPE nginx_http_request_duration_seconds histogram",
            ])
            for bound, val in zip(BUCKETS, self.bucket_counts):
                lines.append(f'nginx_http_request_duration_seconds_bucket{{le="{bound}"}} {val}')
            lines.append(f'nginx_http_request_duration_seconds_bucket{{le="+Inf"}} {self.latency_count}')
            lines.append(f"nginx_http_request_duration_seconds_sum {self.latency_sum:.6f}")
            lines.append(f"nginx_http_request_duration_seconds_count {self.latency_count}")
            lines.append("# TYPE nginx_log_parse_errors_total counter")
            lines.append(f"nginx_log_parse_errors_total {self.parse_errors}")
        return "\n".join(lines) + "\n"


def tail_file(path: pathlib.Path, store: MetricsStore, stop: threading.Event) -> None:
    while not path.exists() and not stop.is_set():
        time.sleep(0.5)
    if stop.is_set():
        return
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            store.ingest_line(line)
        while not stop.is_set():
            line = f.readline()
            if line:
                store.ingest_line(line)
            else:
                time.sleep(0.25)


def make_handler(store: MetricsStore):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def do_GET(self):
            if self.path == "/healthz":
                body = b"ok\n"
                ctype = "text/plain"
            elif self.path == "/metrics":
                body = store.render().encode("utf-8")
                ctype = "text/plain; version=0.0.4"
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Prometheus exporter for Nginx JSON access logs")
    parser.add_argument("--log", required=True, help="Path to Nginx JSON access log")
    parser.add_argument("--port", type=int, default=9118)
    parser.add_argument("--bind", default="0.0.0.0")
    args = parser.parse_args()

    store = MetricsStore()
    stop = threading.Event()
    t = threading.Thread(target=tail_file, args=(pathlib.Path(args.log), store, stop), daemon=True)
    t.start()

    server = ThreadingHTTPServer((args.bind, args.port), make_handler(store))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

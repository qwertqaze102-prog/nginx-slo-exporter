import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from exporter import MetricsStore  # noqa: E402


def test_ingest_and_render():
    s = MetricsStore()
    s.ingest_line('{"method":"GET","status":200,"request_time":0.04}')
    s.ingest_line('{"method":"POST","status":502,"request_time":1.20}')
    s.ingest_line('not-json')
    out = s.render()
    assert 'nginx_http_requests_total{method="GET",status="200",status_class="2xx"} 1' in out
    assert 'nginx_http_requests_total{method="POST",status="502",status_class="5xx"} 1' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="0.05"} 1' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="+Inf"} 2' in out
    assert 'nginx_log_parse_errors_total 1' in out


def test_status_classes_blank_lines_and_boundaries():
    s = MetricsStore()
    s.ingest_line("   ")
    s.ingest_line('{"method":"get","status":301,"request_time":0.10}')
    s.ingest_line('{"method":"GET","status":404,"request_time":0.25}')
    s.ingest_line('{"method":"GET","status":0,"request_time":9.0}')
    s.ingest_line('{"status":"bad"}')
    out = s.render()
    assert 'nginx_http_requests_total{method="GET",status="301",status_class="3xx"} 1' in out
    assert 'nginx_http_requests_total{method="GET",status="404",status_class="4xx"} 1' in out
    assert 'nginx_http_requests_total{method="GET",status="0",status_class="other"} 1' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="0.1"} 1' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="0.25"} 2' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="5.0"} 2' in out
    assert 'nginx_http_request_duration_seconds_bucket{le="+Inf"} 3' in out
    assert 'nginx_log_parse_errors_total 1' in out

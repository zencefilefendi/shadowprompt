"""
Lightweight in-process metrics.

No external dependency (no prometheus_client) — just thread-safe counters and a
small latency histogram, exposed as JSON at /metrics and as Prometheus text at
/metrics?format=prometheus. Good enough to answer "how many requests, how many
errors, how slow" without standing up a metrics backend.

Counters reset on process restart; for durable metrics, scrape regularly.
"""

from __future__ import annotations

import threading
import time

# Latency buckets in milliseconds (Prometheus-style cumulative histogram).
_BUCKETS_MS = (5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000)


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._start = time.time()
        self.requests_total = 0
        self.errors_total = 0  # 5xx responses
        self.by_status: dict[str, int] = {}
        self.by_path: dict[str, int] = {}
        self._latency_sum_ms = 0.0
        self._latency_count = 0
        self._buckets = {b: 0 for b in _BUCKETS_MS}
        self._inf_bucket = 0

    def observe(self, path: str, status: int, duration_ms: float) -> None:
        bucket_class = str(status // 100) + "xx"
        with self._lock:
            self.requests_total += 1
            if status >= 500:
                self.errors_total += 1
            self.by_status[bucket_class] = self.by_status.get(bucket_class, 0) + 1
            self.by_path[path] = self.by_path.get(path, 0) + 1
            self._latency_sum_ms += duration_ms
            self._latency_count += 1
            placed = False
            for b in _BUCKETS_MS:
                if duration_ms <= b:
                    self._buckets[b] += 1
                    placed = True
                    break
            if not placed:
                self._inf_bucket += 1

    def snapshot(self) -> dict:
        with self._lock:
            avg = (self._latency_sum_ms / self._latency_count) if self._latency_count else 0.0
            return {
                "uptime_seconds": round(time.time() - self._start, 1),
                "requests_total": self.requests_total,
                "errors_total": self.errors_total,
                "by_status_class": dict(self.by_status),
                "top_paths": dict(
                    sorted(self.by_path.items(), key=lambda kv: kv[1], reverse=True)[:10]
                ),
                "latency_ms": {
                    "avg": round(avg, 2),
                    "count": self._latency_count,
                },
            }

    def prometheus(self) -> str:
        """Render the core series in Prometheus text exposition format."""
        with self._lock:
            lines = [
                "# HELP shadowprompt_requests_total Total HTTP requests served.",
                "# TYPE shadowprompt_requests_total counter",
                f"shadowprompt_requests_total {self.requests_total}",
                "# HELP shadowprompt_errors_total Total 5xx responses.",
                "# TYPE shadowprompt_errors_total counter",
                f"shadowprompt_errors_total {self.errors_total}",
                "# HELP shadowprompt_request_duration_ms Request latency histogram.",
                "# TYPE shadowprompt_request_duration_ms histogram",
            ]
            cumulative = 0
            for b in _BUCKETS_MS:
                cumulative += self._buckets[b]
                lines.append(f'shadowprompt_request_duration_ms_bucket{{le="{b}"}} {cumulative}')
            cumulative += self._inf_bucket
            lines.append(f'shadowprompt_request_duration_ms_bucket{{le="+Inf"}} {cumulative}')
            lines.append(f"shadowprompt_request_duration_ms_sum {round(self._latency_sum_ms, 2)}")
            lines.append(f"shadowprompt_request_duration_ms_count {self._latency_count}")
        return "\n".join(lines) + "\n"


# Process-wide singleton.
METRICS = Metrics()

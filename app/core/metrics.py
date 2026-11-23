"""Thread-safe Prometheus exposition metrics for TourneyHub."""

from collections import defaultdict
from functools import lru_cache
from threading import Lock


def _escape_label(value: str) -> str:
    """Escape Prometheus label values according to the exposition format."""
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class MetricsRegistry:
    """Collects HTTP, match-result, and Monte Carlo simulation metrics."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._http_requests_total: dict[tuple[str, str, str], int] = defaultdict(int)
        self._http_duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._http_duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._matches_reported_total: dict[str, int] = defaultdict(int)
        self._simulation_runs_total: dict[str, int] = defaultdict(int)
        self._simulation_duration_sum: dict[str, float] = defaultdict(float)
        self._simulation_duration_count: dict[str, int] = defaultdict(int)

    def record_http_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_seconds: float,
    ) -> None:
        """Record an HTTP request count and latency sample."""
        with self._lock:
            self._http_requests_total[(method, path, str(status_code))] += 1
            self._http_duration_sum[(method, path)] += duration_seconds
            self._http_duration_count[(method, path)] += 1

    def record_match_result(self, action: str) -> None:
        """Record a match result report or correction event."""
        with self._lock:
            self._matches_reported_total[action] += 1

    def record_simulation_run(self, tournament_format: str, duration_seconds: float) -> None:
        """Record a Monte Carlo simulation execution and its duration."""
        with self._lock:
            self._simulation_runs_total[tournament_format] += 1
            self._simulation_duration_sum[tournament_format] += duration_seconds
            self._simulation_duration_count[tournament_format] += 1

    def reset(self) -> None:
        """Clear all recorded metrics (primarily for test isolation)."""
        with self._lock:
            self._http_requests_total.clear()
            self._http_duration_sum.clear()
            self._http_duration_count.clear()
            self._matches_reported_total.clear()
            self._simulation_runs_total.clear()
            self._simulation_duration_sum.clear()
            self._simulation_duration_count.clear()

    def render_prometheus(self) -> str:
        """Render all metrics in Prometheus text exposition format."""
        lines: list[str] = []

        def _add_header(name: str, help_text: str, metric_type: str = "counter") -> None:
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} {metric_type}")

        with self._lock:
            _add_header("tourneyhub_http_requests_total", "Total HTTP requests handled.")
            for (method, path, code), count in sorted(self._http_requests_total.items()):
                lines.append(
                    f'tourneyhub_http_requests_total{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}",status="{_escape_label(code)}"}} {count}'
                )

            _add_header(
                "tourneyhub_http_request_duration_seconds_sum",
                "Total HTTP request latency in seconds.",
            )
            for (method, path), total in sorted(self._http_duration_sum.items()):
                lines.append(
                    f'tourneyhub_http_request_duration_seconds_sum{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}"}} {total:.6f}'
                )

            _add_header(
                "tourneyhub_http_request_duration_seconds_count",
                "Total HTTP request duration samples.",
            )
            for (method, path), count in sorted(self._http_duration_count.items()):
                lines.append(
                    f'tourneyhub_http_request_duration_seconds_count{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}"}} {count}'
                )

            _add_header(
                "tourneyhub_matches_reported_total",
                "Total match results reported or corrected.",
            )
            for action, count in sorted(self._matches_reported_total.items()):
                lines.append(
                    f'tourneyhub_matches_reported_total{{action="{_escape_label(action)}"}} {count}'
                )

            _add_header(
                "tourneyhub_simulation_runs_total",
                "Total Monte Carlo simulations executed.",
            )
            for fmt, count in sorted(self._simulation_runs_total.items()):
                lines.append(
                    f'tourneyhub_simulation_runs_total{{format="{_escape_label(fmt)}"}} {count}'
                )

            _add_header(
                "tourneyhub_simulation_duration_seconds_sum",
                "Total Monte Carlo simulation duration in seconds.",
            )
            for fmt, total in sorted(self._simulation_duration_sum.items()):
                lines.append(
                    f'tourneyhub_simulation_duration_seconds_sum{{format="{_escape_label(fmt)}"}} '
                    f"{total:.6f}"
                )

            _add_header(
                "tourneyhub_simulation_duration_seconds_count",
                "Total Monte Carlo simulation duration samples.",
            )
            for fmt, count in sorted(self._simulation_duration_count.items()):
                lines.append(
                    f'tourneyhub_simulation_duration_seconds_count{{format="{_escape_label(fmt)}"}} '
                    f"{count}"
                )

        return "\n".join(lines) + "\n"


@lru_cache
def get_metrics() -> MetricsRegistry:
    """Return the shared MetricsRegistry singleton."""
    return MetricsRegistry()

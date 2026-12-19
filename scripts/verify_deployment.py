"""Zero-dependency CLI smoke verifier for a deployed TourneyHub instance."""

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "https://tourneyhub-db5s.onrender.com"


def fetch_url(
    url: str,
    method: str = "GET",
    timeout: float = 60.0,
) -> tuple[int, dict[str, str], str]:
    """Perform an HTTP request using stdlib urllib and return (status, headers, body)."""
    request = urllib.request.Request(
        url,
        method=method,
        headers={"User-Agent": "TourneyHub-DeployVerifier/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        status_code = int(response.status)
        headers = dict(response.headers.items())
        body = response.read().decode("utf-8", errors="replace")
        return status_code, headers, body


def _get_header_ci(headers: dict[str, str], header_name: str) -> str | None:
    """Return a header value using case-insensitive key lookup."""
    target = header_name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


def _check_health_get(base_url: str, timeout: float) -> tuple[str, bool, str]:
    name = "GET /health"
    try:
        status_code, headers, body = fetch_url(
            f"{base_url}/health",
            method="GET",
            timeout=timeout,
        )
        if status_code != 200:
            return name, False, f"expected HTTP 200, got {status_code}"
        data = json.loads(body)
        if not isinstance(data, dict) or data.get("status") != "ok":
            return name, False, "expected JSON status == 'ok'"
        version = _get_header_ci(headers, "X-App-Version")
        if not version:
            return name, False, "missing X-App-Version header"
        return name, True, f"HTTP 200, status=ok, X-App-Version={version}"
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return name, False, str(exc)


def _check_health_head(base_url: str, timeout: float) -> tuple[str, bool, str]:
    name = "HEAD /health"
    try:
        status_code, _, _ = fetch_url(
            f"{base_url}/health",
            method="HEAD",
            timeout=timeout,
        )
        if status_code != 200:
            return name, False, f"expected HTTP 200, got {status_code}"
        return name, True, "HTTP 200"
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return name, False, str(exc)


def _check_ready(base_url: str, timeout: float) -> tuple[str, bool, str]:
    name = "GET /ready"
    try:
        status_code, _, body = fetch_url(
            f"{base_url}/ready",
            method="GET",
            timeout=timeout,
        )
        if status_code != 200:
            return name, False, f"expected HTTP 200, got {status_code}"
        data = json.loads(body)
        if not isinstance(data, dict) or data.get("database") != "up":
            return name, False, "expected JSON database == 'up'"
        return name, True, "HTTP 200, database=up"
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return name, False, str(exc)


def _check_features(base_url: str, timeout: float) -> tuple[str, bool, str]:
    name = "GET /api/v1/features"
    try:
        status_code, _, body = fetch_url(
            f"{base_url}/api/v1/features",
            method="GET",
            timeout=timeout,
        )
        if status_code != 200:
            return name, False, f"expected HTTP 200, got {status_code}"
        data = json.loads(body)
        if not isinstance(data, dict) or not isinstance(data.get("features"), dict):
            return name, False, "expected JSON object with dict 'features'"
        return name, True, f"HTTP 200, {len(data['features'])} feature flags"
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return name, False, str(exc)


def _check_tournaments(base_url: str, timeout: float) -> tuple[str, bool, str]:
    name = "GET /api/v1/tournaments"
    try:
        status_code, _, body = fetch_url(
            f"{base_url}/api/v1/tournaments",
            method="GET",
            timeout=timeout,
        )
        if status_code != 200:
            return name, False, f"expected HTTP 200, got {status_code}"
        data = json.loads(body)
        if not isinstance(data, list):
            return name, False, "expected JSON list body"
        return name, True, f"HTTP 200, {len(data)} public tournaments"
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return name, False, str(exc)


def run_checks(
    base_url: str,
    timeout: float = 60.0,
) -> list[tuple[str, bool, str]]:
    """Run all deployment smoke checks against base_url and return results."""
    root = base_url.rstrip("/")
    return [
        _check_health_get(root, timeout),
        _check_health_head(root, timeout),
        _check_ready(root, timeout),
        _check_features(root, timeout),
        _check_tournaments(root, timeout),
    ]


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning 0 if all checks pass, 1 otherwise."""
    parser = argparse.ArgumentParser(
        description="Run smoke verification checks against a live TourneyHub deployment.",
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help=f"Base deployment URL (default: {DEFAULT_URL})",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Per-request timeout in seconds (default: 60.0)",
    )
    args = parser.parse_args(argv)

    results = run_checks(args.url, timeout=args.timeout)
    passed = 0
    for name, ok, detail in results:
        label = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"[{label}] {name} — {detail}")

    print(f"{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

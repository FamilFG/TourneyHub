"""Mocked unit tests for scripts/verify_deployment.py."""

import json
import urllib.error

import pytest

from scripts import verify_deployment


def _build_default_responses() -> dict[tuple[str, str], tuple[int, dict[str, str], str]]:
    return {
        ("https://example.test/health", "GET"): (
            200,
            {"x-app-version": "1.0.0"},
            json.dumps({"status": "ok"}),
        ),
        ("https://example.test/health", "HEAD"): (200, {}, ""),
        ("https://example.test/ready", "GET"): (
            200,
            {},
            json.dumps({"database": "up"}),
        ),
        ("https://example.test/api/v1/features", "GET"): (
            200,
            {},
            json.dumps({"features": {"csv_export": True}}),
        ),
        ("https://example.test/api/v1/tournaments", "GET"): (
            200,
            {},
            json.dumps([]),
        ),
    }


def test_verify_deployment_all_checks_pass(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Return exit code 0 and print 5/5 when all smoke checks succeed."""
    responses = _build_default_responses()

    def _fake_fetch(
        url: str,
        method: str = "GET",
        timeout: float = 60.0,
    ) -> tuple[int, dict[str, str], str]:
        return responses[(url, method)]

    monkeypatch.setattr(verify_deployment, "fetch_url", _fake_fetch)

    exit_code = verify_deployment.main(["--url", "https://example.test/"])
    output = capsys.readouterr().out

    assert exit_code == 0
    assert output.count("[PASS]") == 5
    assert "[FAIL]" not in output
    assert "5/5 checks passed" in output


def test_verify_deployment_http_failure_statuses(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Return exit code 1 and report failing HTTP status checks."""
    responses = _build_default_responses()
    responses[("https://example.test/health", "HEAD")] = (405, {}, "")
    responses[("https://example.test/ready", "GET")] = (
        503,
        {},
        json.dumps({"database": "down"}),
    )

    def _fake_fetch(
        url: str,
        method: str = "GET",
        timeout: float = 60.0,
    ) -> tuple[int, dict[str, str], str]:
        return responses[(url, method)]

    monkeypatch.setattr(verify_deployment, "fetch_url", _fake_fetch)

    exit_code = verify_deployment.main(["--url", "https://example.test"])
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "[FAIL] HEAD /health" in output
    assert "[FAIL] GET /ready" in output
    assert "3/5 checks passed" in output


def test_verify_deployment_handles_exceptions_and_invalid_payloads(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Catch network, HTTP, and JSON decoding errors cleanly per check."""

    def _fake_fetch(
        url: str,
        method: str = "GET",
        timeout: float = 60.0,
    ) -> tuple[int, dict[str, str], str]:
        if url.endswith("/health") and method == "GET":
            raise urllib.error.URLError("connection refused")
        if url.endswith("/health") and method == "HEAD":
            return 200, {}, ""
        if url.endswith("/ready"):
            raise urllib.error.HTTPError(
                url=url,
                code=503,
                msg="Service Unavailable",
                hdrs=None,  # type: ignore[arg-type]
                fp=None,
            )
        if url.endswith("/api/v1/features"):
            return 200, {}, "{not valid json"
        return 200, {}, json.dumps({"unexpected": "dict"})

    monkeypatch.setattr(verify_deployment, "fetch_url", _fake_fetch)

    exit_code = verify_deployment.main(["--url", "https://example.test"])
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "[PASS] HEAD /health" in output
    assert "[FAIL] GET /health" in output
    assert "[FAIL] GET /ready" in output
    assert "[FAIL] GET /api/v1/features" in output
    assert "[FAIL] GET /api/v1/tournaments" in output
    assert "1/5 checks passed" in output

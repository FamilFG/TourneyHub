import os
import socket
import sys
import time
from urllib.parse import urlparse


def _parse_db_target(database_url: str) -> tuple[str, int]:
    cleaned_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    cleaned_url = cleaned_url.replace("postgres://", "postgresql://", 1)
    parsed = urlparse(cleaned_url)
    host = parsed.hostname or os.getenv("POSTGRES_HOST", "db")
    port = parsed.port or int(os.getenv("POSTGRES_PORT", "5432"))
    return host, port


def wait_for_postgres(timeout_seconds: int = 60, interval_seconds: float = 1.0) -> None:
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://tourneyhub:tourneyhub@db:5432/tourneyhub",
    )
    if database_url.startswith("sqlite"):
        print("SQLite database configured; skipping PostgreSQL TCP wait.")
        return
    host, port = _parse_db_target(database_url)
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None

    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=3.0):
                print(f"PostgreSQL reachable at {host}:{port}")
                return
        except OSError as exc:
            last_error = exc
            time.sleep(interval_seconds)

    raise RuntimeError(f"Timed out waiting for PostgreSQL at {host}:{port}: {last_error}")


if __name__ == "__main__":
    wait_for_postgres()
    sys.exit(0)
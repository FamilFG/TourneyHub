"""Automated Clean Architecture fitness functions verified via Python AST."""

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_ROOT = PROJECT_ROOT / "app"


def _extract_imported_modules(py_file: Path) -> set[str]:
    """Parse a Python source file and collect all imported module prefixes."""
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    return imported


def test_domain_layer_has_no_framework_or_outer_layer_imports() -> None:
    """Enforce Clean Architecture: app/domain/ must remain pure Python stdlib only."""
    forbidden_prefixes = (
        "fastapi",
        "starlette",
        "sqlalchemy",
        "alembic",
        "pydantic",
        "pydantic_settings",
        "httpx",
        "uvicorn",
        "jwt",
        "bcrypt",
        "app.api",
        "app.application",
        "app.infrastructure",
        "app.core",
        "app.schemas",
        "app.main",
    )
    domain_files = sorted((APP_ROOT / "domain").rglob("*.py"))
    assert domain_files, "Expected domain Python files under app/domain/"

    violations: list[str] = []
    for file_path in domain_files:
        for mod in _extract_imported_modules(file_path):
            if any(
                mod == prefix or mod.startswith(f"{prefix}.")
                for prefix in forbidden_prefixes
            ):
                rel = file_path.relative_to(PROJECT_ROOT)
                violations.append(f"{rel} imports forbidden module '{mod}'")

    assert not violations, "Clean Architecture violations found:\n" + "\n".join(violations)


def test_schemas_layer_has_no_outer_layer_imports() -> None:
    """Ensure Pydantic schemas remain decoupled from API, ORM, and use cases."""
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "app.api",
        "app.application",
        "app.infrastructure",
        "app.main",
    )
    schema_files = sorted((APP_ROOT / "schemas").rglob("*.py"))
    assert schema_files

    violations: list[str] = []
    for file_path in schema_files:
        for mod in _extract_imported_modules(file_path):
            if any(
                mod == prefix or mod.startswith(f"{prefix}.")
                for prefix in forbidden_prefixes
            ):
                rel = file_path.relative_to(PROJECT_ROOT)
                violations.append(f"{rel} imports forbidden module '{mod}'")

    assert not violations, "Schema layer dependency violations:\n" + "\n".join(violations)


def test_application_layer_does_not_import_api_endpoints_or_main() -> None:
    """Ensure application use cases do not depend on FastAPI endpoint routers or main."""
    forbidden_prefixes = ("app.api.v1.endpoints", "app.main")
    app_files = sorted((APP_ROOT / "application").rglob("*.py"))
    assert app_files

    violations: list[str] = []
    for file_path in app_files:
        for mod in _extract_imported_modules(file_path):
            if any(
                mod == prefix or mod.startswith(f"{prefix}.")
                for prefix in forbidden_prefixes
            ):
                rel = file_path.relative_to(PROJECT_ROOT)
                violations.append(f"{rel} imports forbidden module '{mod}'")

    assert not violations, "Application layer dependency violations:\n" + "\n".join(
        violations
    )


def test_all_v1_endpoint_modules_are_registered_in_router() -> None:
    """Ensure every endpoint module under app/api/v1/endpoints is wired into router.py."""
    endpoints_dir = APP_ROOT / "api" / "v1" / "endpoints"
    router_source = (APP_ROOT / "api" / "v1" / "router.py").read_text(encoding="utf-8")

    endpoint_modules = [
        path.stem for path in sorted(endpoints_dir.glob("*.py")) if path.stem != "__init__"
    ]
    assert endpoint_modules

    missing = [
        name for name in endpoint_modules if f"{name}.router" not in router_source
    ]
    assert not missing, f"Unregistered API v1 endpoint module(s): {missing}"

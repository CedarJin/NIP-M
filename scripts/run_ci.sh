#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> ruff check"
uv run ruff check src tests scripts

echo "==> ruff format --check"
uv run ruff format --check src tests scripts

echo "==> mypy"
uv run mypy src tests

echo "==> schema export check"
uv run python scripts/export_schemas.py --check

echo "==> registry lint"
uv run python scripts/lint_registry.py

echo "==> pytest"
uv run pytest

echo "==> CI passed"

#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

uv run ruff check src tests scripts
uv run mypy
uv run pytest -q

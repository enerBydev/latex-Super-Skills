#!/usr/bin/env bash
# Pipeline local: reproduce lo que CI ejecuta, en orden, y para al primer fallo.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"

echo "== validate"
"$PY" tools/kb.py validate

echo "== index"
"$PY" tools/kb.py index

echo "== eval"
"$PY" tools/kb.py eval

echo "== audit"
"$PY" tools/kb.py audit

echo "== doctor"
"$PY" tools/kb.py doctor

echo "== metrics"
"$PY" tools/kb.py metrics

if "$PY" -c "import coverage" >/dev/null 2>&1; then
  echo "== coverage"
  mkdir -p reports/coverage
  "$PY" -m coverage run -m pytest
  "$PY" -m coverage report
  "$PY" -m coverage xml -o reports/coverage/coverage.xml
  "$PY" -m coverage html -d reports/coverage/html
else
  echo "== pytest (coverage no instalado)"
  "$PY" -m pytest
fi

if command -v shellcheck >/dev/null 2>&1; then
  echo "== shellcheck"
  shellcheck scripts/*.sh
fi

if command -v ruff >/dev/null 2>&1; then
  echo "== ruff"
  ruff check tools tests scripts
fi

if command -v mypy >/dev/null 2>&1; then
  echo "== mypy"
  mypy
fi

echo "== pipeline OK"

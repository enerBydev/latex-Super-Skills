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

echo "== pytest"
"$PY" -m pytest

if command -v shellcheck >/dev/null 2>&1; then
  echo "== shellcheck"
  shellcheck scripts/*.sh
fi

echo "== pipeline OK"

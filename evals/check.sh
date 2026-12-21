#!/usr/bin/env bash
# Parseia grok -p --output-format json e afirma critérios de eval. Falhas não são escondidas.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  PYTHON=python
fi
exec "$PYTHON" "$ROOT/scripts/sdlc.py" eval "$@"

#!/usr/bin/env bash
# Agent OS installer (macOS / Linux). Usage: bash scripts/install.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null || { echo "python3 not found (macOS: xcode-select --install or brew install python)"; exit 1; }
python3 "$ROOT/scripts/os.py" install "$@"
python3 "$ROOT/scripts/os.py" doctor || true
echo
echo "Optional (recommended): python3 scripts/os.py settings   -> review, then add --apply"

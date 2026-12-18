#!/usr/bin/env bash
# Open the Agent OS Command Centre (macOS / Linux). Usage: bash scripts/cc.sh
cd "$(dirname "$0")/.." && exec python3 apps/command-centre/server.py "$@"

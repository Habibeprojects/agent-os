#!/usr/bin/env bash
# Smoke test for scripts/guard.mjs. Needs: node 18+, python3. Prints OK/FAIL per case; exit 1 on any FAIL.
G="$(cd "$(dirname "$0")/.." && pwd)/scripts/guard.mjs"
fail=0
check() { # expected-exit command
  local json; json=$(python3 -c 'import json,sys;print(json.dumps({"tool_input":{"command":sys.argv[1]}}))' "$2")
  printf '%s' "$json" | node "$G" 2>/dev/null; local got=$?
  if [ "$got" = "$1" ]; then echo "OK   ($got) $2"; else echo "FAIL (got $got, want $1) $2"; fail=1; fi
}
check 2 'cd data/awesome-seedance && npm install'
check 2 'cd "/a/prompt-vault/data/awesome-seedance"; bash scripts/sync.sh'
check 2 'bash data/awesome-seedance/scripts/sync.sh'
check 2 'node ~/.claude/skills/prompt-vault/data/awesome-seedance/scripts/build.mjs'
check 2 './data/awesome-seedance/scripts/x.sh'
check 2 'python3 data/awesome-gpt-image/scripts/gen.py'
check 0 'python3 "$V" search drone --kind video'
check 0 'python3 -I ~/.claude/skills/prompt-vault/scripts/vault.py show sd-0993'
check 0 'cd data/awesome-seedance && cat README.md'
check 0 'grep -rn bash data/awesome-seedance/README.md'
check 0 'npm run build'
exit $fail

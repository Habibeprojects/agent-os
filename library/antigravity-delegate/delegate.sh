#!/usr/bin/env bash
# Hand one well-scoped coding task to the Antigravity CLI (agy) in an isolated, detached git
# worktree. agy may only edit files there: no terminal commands, no .env files (untracked files
# are not in the worktree), no pushes or deploys. Claude reviews the patch, applies it where the
# tests run, and verifies.
#
#   delegate.sh run   <repo-dir> <slug> <prompt-file> [model]   # foreground; use run_in_background
#   delegate.sh clean <repo-dir> <slug>                         # remove the worktree when done
#
# Env: AGY_BASE (git ref to start from, default HEAD), AGY_TIMEOUT (default 1800s),
#      AGY_EFFORT (low|medium|high, optional).
set -euo pipefail

cmd="${1:-}"; repo="${2:-}"; slug="${3:-}"
[[ -n "$cmd" && -n "$repo" && -n "$slug" ]] || { sed -n 2,12p "$0"; exit 2; }
[[ "$slug" =~ ^[a-z0-9-]{1,40}$ ]] || { echo "slug must be a-z, 0-9 and dashes" >&2; exit 2; }

repo="$(cd "$repo" && git rev-parse --show-toplevel)"
name="$(basename "$repo" | tr -c 'a-zA-Z0-9\n' '-' | cut -c1-20)"
# Short root: Windows chokes on long paths once a worktree holds deep folders.
root="$HOME/agy-work/$name"
wt="$root/$slug"

case "$cmd" in
  clean)
    git -C "$repo" worktree remove --force "$wt" 2>/dev/null || true
    git -C "$repo" worktree prune
    echo "removed $wt"
    exit 0 ;;
  run) ;;
  *) echo "unknown command: $cmd" >&2; exit 2 ;;
esac

prompt_file="${4:-}"; model="${5:-gemini-3.8-flash-high}"
[[ -f "$prompt_file" ]] || { echo "prompt file not found: $prompt_file" >&2; exit 2; }
command -v agy >/dev/null || { echo "agy is not installed" >&2; exit 3; }

mkdir -p "$root"
if [[ -e "$wt" ]]; then echo "worktree exists, run clean first: $wt" >&2; exit 2; fi
git -C "$repo" worktree add -q --detach "$wt" "${AGY_BASE:-HEAD}"

rules="$(cat <<'EOF'
You are working in an isolated copy of a git repository. Another engineer (Claude) will review,
test and merge your changes, so:
- Only edit or create files. Do NOT run terminal commands of any kind.
- Never create or edit .env files, secrets, deploy or CI configuration unless the task says so.
- Change only what the task needs. Match the surrounding code style, naming and comment density.
- If the task asks for tests, write them next to the existing tests in the same style.
- If something is ambiguous, pick the simplest reasonable option and say so at the end.
- Finish with a short summary: files changed, what each change does, and anything you are unsure of.

THE TASK:
EOF
)"
prompt="$rules
$(cat "$prompt_file")"
if (( ${#prompt} > 24000 )); then echo "prompt too long (${#prompt} chars); point to files instead of pasting them" >&2; exit 2; fi

args=(-p "$prompt" --model "$model" --mode accept-edits --output-format json --print-timeout "${AGY_TIMEOUT:-1800s}")
[[ -n "${AGY_EFFORT:-}" ]] && args+=(--effort "$AGY_EFFORT")

out="$root/$slug.json"
start=$(date +%s)
( cd "$wt" && agy "${args[@]}" ) >"$out" 2>"$root/$slug.stderr" || true
secs=$(( $(date +%s) - start ))

# Include new files in the patch without staging their content.
git -C "$wt" add -A -N
git -C "$wt" diff --binary >"$root/$slug.patch"

echo "== agy finished in ${secs}s (model $model)"
python - "$out" <<'PY' || cat "$out"
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf8"))
except Exception as e:
    print("could not read agy output:", e); sys.exit(0)
print("status:", d.get("status"), "| turns:", d.get("num_turns"), "| tokens:", (d.get("usage") or {}).get("total_tokens"))
if d.get("denied_actions"): print("denied:", d["denied_actions"])
print("--- agy summary ---"); print((d.get("response") or "").strip()[:6000])
PY
[[ -s "$root/$slug.stderr" ]] && { echo "--- stderr ---"; tail -5 "$root/$slug.stderr"; }
echo "--- changes ---"
git -C "$wt" diff --stat | tail -30
echo "worktree: $wt"
echo "patch:    $root/$slug.patch"

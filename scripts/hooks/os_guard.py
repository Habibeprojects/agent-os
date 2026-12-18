#!/usr/bin/env python3
"""Claude Code PreToolUse hook — enforces the must-hold rules of AGENTS.md.
Blocks (exit 2, reason on stderr so the agent sees it):
  1. git commit messages with AI co-author lines (commit under the owner's own identity)
  2. `git add .` / `-A` / `--all` run from the root of a shared `workspace` folder (that .git belongs to one project only)
  3. any tool touching `do-not-touch` or `private-credentials`
Install: python scripts/os.py settings --apply   ·   Test: echo '{...}' | python os_guard.py
"""
import json
import re
import sys

OFF_LIMITS = ("do-not-touch", "private-credentials")


def norm(s):
    return re.sub(r"/+", "/", (s or "").replace("\\", "/")).lower()


def block(msg):
    sys.stderr.write("Blocked by Agent OS guard: " + msg + "\n")
    sys.exit(2)


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        sys.exit(0)  # never break the session on bad input
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    cwd = norm(data.get("cwd", ""))
    # only look at where the tool acts, not at text being written (AGENTS.md itself names these folders)
    blob = " ".join(norm(v) for k, v in ti.items() if k in ("file_path", "path", "notebook_path", "command", "cwd") and isinstance(v, str))
    for p in OFF_LIMITS:
        if p in blob:
            block(f"'{p}' is off-limits (AGENTS.md rule 10). Don't open, run or index it.")
    if tool in ("Bash", "PowerShell"):
        cmd = ti.get("command", "")
        low = cmd.lower()
        if re.search(r"\bgit\b[^|;&]*\bcommit\b", low) and "co-authored-by" in low:
            block("no AI co-author lines in commits (AGENTS.md rule 5). Remove the Co-Authored-By line.")
        if re.search(r"\bgit\s+add\s+(-a\b|--all\b|\.(\s|$))", low):
            here = cwd.rstrip("/")
            m = re.search(r"\bcd\s+[\"']?([^\"';&|]+)", cmd)
            if m:
                here = norm(m.group(1)).rstrip("/")
            if here.endswith("desktop/workspace"):
                block("never `git add` everything from the root of 'workspace' — that .git belongs to a single project. Stage exact paths.")
    sys.exit(0)


if __name__ == "__main__":
    main()

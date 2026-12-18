#!/bin/sh
# Install or update the meta-ads-morocco skill for Claude Code. Run it from anywhere:
#
#   sh install.sh                        copy the skill to ~/.claude/skills/meta-ads-morocco
#   sh install.sh --library "<folder>"   copy it to <folder>/meta-ads-morocco and link
#                                        ~/.claude/skills/meta-ads-morocco to that copy
# Options: --claude-home "<folder>" (default ~/.claude)   --no-venv   --dry-run
#
# It then copies agents/*.md to <claude-home>/agents/, builds .venv inside the installed skill with
# pillow, arabic-reshaper and python-bidi, and runs the self-test.
# It never deletes: what it replaces is moved beside the parent folder, to <parent>-backup/<date-time>/
# (for example ~/.claude/skills-backup/...), where no agent loads it as a second skill.
# Needs: sh, tar, python3 3.9+ (and network access for pip, unless --no-venv).
set -eu

NAME="meta-ads-morocco"
SRC=$(cd "$(dirname "$0")" && pwd -P)
CLAUDE_HOME="${HOME}/.claude"
LIBRARY=""
VENV=1
DRY=0

while [ $# -gt 0 ]; do
  case "$1" in
    --library) LIBRARY="$2"; shift 2 ;;
    --claude-home) CLAUDE_HOME="$2"; shift 2 ;;
    --no-venv) VENV=0; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "error: unknown option $1 (see: sh install.sh --help)" >&2; exit 2 ;;
  esac
done

[ -f "$SRC/SKILL.md" ] || { echo "error: $SRC has no SKILL.md; run the install.sh that sits beside SKILL.md" >&2; exit 2; }
command -v python3 >/dev/null 2>&1 || { echo "error: python3 not found; install Python 3.9 or newer first" >&2; exit 2; }

STAMP=$(date +%Y-%m-%d-%H%M%S)
LINK="$CLAUDE_HOME/skills/$NAME"
if [ -n "$LIBRARY" ]; then DEST="$LIBRARY/$NAME"; else DEST="$LINK"; fi

say() { echo "$*"; }
run() { if [ "$DRY" = 1 ]; then echo "  would run: $*"; else "$@"; fi; }
same_dir() { [ -d "$1" ] && [ -d "$2" ] && [ "$(cd "$1" && pwd -P)" = "$(cd "$2" && pwd -P)" ]; }
backup() {  # move $1 to <its parent folder>-backup/<stamp>/, outside any skills folder
  BDIR="$(dirname "$1")-backup/$STAMP"
  say "  kept the old one: $BDIR/$(basename "$1")"
  run mkdir -p "$BDIR"
  run mv "$1" "$BDIR/"
}

say "1. Skill folder -> $DEST"
if same_dir "$SRC" "$DEST"; then
  say "  already there; nothing to copy"
else
  OLD=""
  if [ -e "$DEST" ] || [ -L "$DEST" ]; then backup "$DEST"; OLD="$BDIR/$NAME"; fi
  run mkdir -p "$DEST"
  if [ "$DRY" = 1 ]; then
    echo "  would copy $SRC (without .venv, __pycache__, .claude, .DS_Store)"
  else
    (cd "$SRC" && tar -cf - --exclude './.venv' --exclude '__pycache__' --exclude './.claude' --exclude '.DS_Store' --exclude '*.pyc' .) \
      | (cd "$DEST" && tar -xf -)
    # an update keeps the packages already built (same path, so the venv stays valid)
    if [ -n "$OLD" ] && [ -d "$OLD/.venv" ]; then mv "$OLD/.venv" "$DEST/.venv"; fi
  fi
fi

if [ -n "$LIBRARY" ]; then
  say "2. Link $LINK -> $DEST"
  run mkdir -p "$CLAUDE_HOME/skills"
  if [ -L "$LINK" ] && same_dir "$LINK" "$DEST"; then
    say "  link already points there"
  else
    if [ -e "$LINK" ] || [ -L "$LINK" ]; then backup "$LINK"; fi
    run ln -s "$DEST" "$LINK"
  fi
else
  say "2. No --library given: the skill folder itself is in $CLAUDE_HOME/skills"
fi

say "3. Agents -> $CLAUDE_HOME/agents"
run mkdir -p "$CLAUDE_HOME/agents"
for f in "$SRC"/agents/*.md; do
  t="$CLAUDE_HOME/agents/$(basename "$f")"
  if [ -f "$t" ] && cmp -s "$f" "$t"; then continue; fi
  if [ -e "$t" ]; then
    run mkdir -p "$CLAUDE_HOME/agents-backup/$STAMP"
    run mv "$t" "$CLAUDE_HOME/agents-backup/$STAMP/"
    say "  kept the old $(basename "$f") in $CLAUDE_HOME/agents-backup/$STAMP"
  fi
  run cp "$f" "$t"
done

if [ "$VENV" = 1 ]; then
  say "4. Python packages for the image scripts -> $DEST/.venv"
  if [ "$DRY" = 1 ]; then
    echo "  would build $DEST/.venv with pillow, arabic-reshaper, python-bidi"
  elif [ -x "$DEST/.venv/bin/python" ] && "$DEST/.venv/bin/python" -c "import PIL, arabic_reshaper, bidi" 2>/dev/null; then
    say "  already built"
  elif python3 -m venv "$DEST/.venv" && "$DEST/.venv/bin/python" -m pip install --quiet pillow arabic-reshaper python-bidi; then
    say "  built"
  else
    say "  NOT BUILT (no network, or pip failed). text_overlay.py and creative_qa.py will not run until this works:"
    say "    python3 -m venv \"$DEST/.venv\" && \"$DEST/.venv/bin/python\" -m pip install pillow arabic-reshaper python-bidi"
  fi
else
  say "4. Skipped the Python packages (--no-venv)"
fi

say "5. Self-test"
if [ "$DRY" = 1 ]; then
  echo "  would run: python3 $DEST/evals/test_skill.py"
else
  python3 "$DEST/evals/test_skill.py" | tail -n 4
fi

say ""
say "Done. Start a new Claude Code session: skills, agents and the money guard load at session start."
say "The guard expects the skill at ~/.claude/skills/$NAME. If --claude-home was another folder, edit the"
say "two hook commands (SKILL.md and agents/ads-creative-producer.md) to match."

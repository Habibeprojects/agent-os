"""One source for the owner's own skills: library/<name>/ in this repo, linked into each agent's skills folder.

  python3 scripts/skills_library.py status                 what is where (library, Claude, Codex, ~/.agents)
  python3 scripts/skills_library.py import [--apply]       copy own skills from ~/.claude/skills into library/
  python3 scripts/skills_library.py link [--apply]         replace installed copies with links to library/

Without --apply nothing is written: the command prints what it would do.
- import skips the skills listed in library/skills.json "excluded" (third-party, held back), skips caches
  (__pycache__, node_modules, .DS_Store, .git), refuses files over 15 MB, and stops if it finds something that looks
  like a secret. A skill already in library/ is refreshed only when its copy in ~/.claude/skills is newer.
- link: ~/.claude/skills/<name> becomes a link for every library skill (created if missing). In ~/.codex/skills and
  ~/.agents/skills a link replaces an existing copy only when that copy is identical to library/ (nothing new is added
  there); a different copy is listed as SKIPPED, because it may hold edits made from Codex. Every replaced folder is moved,
  never deleted, to <folder>-backup/<date>/<name>. A Claude copy that differs from library/ is not replaced: run
  import first. On Windows the link is a directory junction.
Needs: python3 (stdlib only).
"""
import datetime
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "library"
HOME = Path.home()
TARGETS = {"claude": HOME / ".claude" / "skills", "codex": HOME / ".codex" / "skills", "agents": HOME / ".agents" / "skills"}
IGNORE = shutil.ignore_patterns("__pycache__", "node_modules", ".DS_Store", "*.pyc", ".git", "Thumbs.db")
IGNORED_NAMES = {"__pycache__", "node_modules", ".DS_Store", ".git", "Thumbs.db"}
MAX_BYTES = 15 * 1024 * 1024
SECRET = re.compile(
    r"(sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|AIza[0-9A-Za-z_-]{35}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}"
    r"|xox[bpoa]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16})")
TODAY = datetime.date.today().isoformat()


def config():
    return json.loads((LIB / "skills.json").read_text(encoding="utf-8"))


def skill_dirs(base):
    if not base.is_dir():
        return []
    return sorted(p for p in base.iterdir() if (p / "SKILL.md").is_file())


def files(tree):
    out = {}
    for dirpath, dirnames, filenames in os.walk(tree):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_NAMES]
        for f in filenames:
            if f in IGNORED_NAMES or f.endswith(".pyc"):
                continue
            p = Path(dirpath) / f
            out[p.relative_to(tree).as_posix()] = p
    return out


def same_tree(a, b):
    fa, fb = files(a), files(b)
    if fa.keys() != fb.keys():
        return False
    return all(filecmp.cmp(fa[k], fb[k], shallow=False) for k in fa)


def newest(tree):
    return max((p.stat().st_mtime for p in files(tree).values()), default=0)


def is_link_to_lib(p):
    try:
        return p.is_symlink() and p.resolve() == (LIB / p.name).resolve() or (
            os.name == "nt" and p.exists() and p.resolve() == (LIB / p.name).resolve())
    except OSError:
        return False


def make_link(link, target):
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        link.symlink_to(target, target_is_directory=True)


def cmd_status():
    cfg = config()
    lib = {p.name for p in skill_dirs(LIB)}
    claude = {p.name: p for p in skill_dirs(TARGETS["claude"])}
    print(f"library/: {len(lib)} skills · excluded by skills.json: {len(cfg['excluded'])}")
    rows = []
    for name in sorted(lib | set(claude)):
        states = []
        for key, base in TARGETS.items():
            p = base / name
            if is_link_to_lib(p):
                states.append(f"{key}=link")
            elif p.is_dir():
                if name in lib:
                    states.append(f"{key}={'copy-same' if same_tree(p, LIB / name) else 'copy-differs'}")
                else:
                    states.append(f"{key}=copy")
            else:
                states.append(f"{key}=-")
        where = "library" if name in lib else ("excluded" if name in cfg["excluded"] else "NOT IN LIBRARY")
        rows.append(f"{name:40s} {where:15s} {' '.join(states)}")
    print("\n".join(rows))


def cmd_import(apply):
    cfg = config()
    src = [p for p in skill_dirs(TARGETS["claude"]) if not is_link_to_lib(p) and p.name not in cfg["excluded"]]
    problems, plan = [], []
    for p in src:
        fl = files(p)
        big = [k for k, f in fl.items() if f.stat().st_size > MAX_BYTES]
        if big:
            problems.append(f"{p.name}: files over 15 MB: {', '.join(big)}")
        for k, f in fl.items():
            if f.stat().st_size > 2 * 1024 * 1024:
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            m = SECRET.search(text)
            if m:
                problems.append(f"{p.name}/{k}: looks like a secret ({m.group(0)[:8]}...)")
        dest = LIB / p.name
        if not dest.exists():
            plan.append((p, dest, "new"))
        elif not same_tree(p, dest):
            plan.append((p, dest, "refresh" if newest(p) >= newest(dest) else "SKIP: library copy is newer"))
    if problems:
        print("STOP, nothing copied:\n  " + "\n  ".join(problems))
        return 1
    for p, dest, what in plan:
        print(f"{what:28s} {p.name}  ({len(files(p))} files)")
    if not plan:
        print("library/ is up to date")
    if not apply:
        print(f"\nDry run: {sum(1 for x in plan if not x[2].startswith('SKIP'))} to copy. Run again with --apply.")
        return 0
    LIB.mkdir(exist_ok=True)
    for p, dest, what in plan:
        if what.startswith("SKIP"):
            continue
        if dest.exists():
            bak = ROOT / "archive" / f"library-{TODAY}" / p.name
            bak.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dest), str(bak))
        shutil.copytree(p, dest, ignore=IGNORE)
        if not same_tree(p, dest):
            print(f"FAIL copy differs after import: {p.name}")
            return 1
    print(f"Imported {sum(1 for x in plan if not x[2].startswith('SKIP'))} skills into {LIB}")
    write_manifest(cfg)
    return 0


def write_manifest(cfg):
    lib = skill_dirs(LIB)
    unknown = set(cfg.get("origin_not_recorded", []))
    lines = ["# Skills library manifest", "",
             f"Generated by `python3 scripts/skills_library.py import` on {TODAY}. Do not edit by hand.", "",
             "| Skill | Files | Origin |", "|---|---|---|"]
    for p in lib:
        lines.append(f"| `{p.name}` | {len(files(p))} | {'not recorded: check before sharing' if p.name in unknown else 'own'} |")
    lines += ["", "## Not in the library (library/skills.json)", "", "| Skill | Why | Source |", "|---|---|---|"]
    for name, v in sorted(cfg["excluded"].items()):
        lines.append(f"| `{name}` | {v['why']} | {v['source']} |")
    (LIB / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {LIB / 'MANIFEST.md'}")


def cmd_link(apply):
    lib = skill_dirs(LIB)
    if not lib:
        print("library/ is empty: run import first")
        return 1
    actions, refused, skipped = [], [], []
    for key, base in TARGETS.items():
        for s in lib:
            p = base / s.name
            if is_link_to_lib(p):
                continue
            if p.exists() or p.is_symlink():
                if key == "claude" and p.is_dir() and not p.is_symlink() and not same_tree(p, s):
                    refused.append(f"{key}/{s.name}: copy differs from library (run import first)")
                    continue
                if p.is_dir() and not p.is_symlink() and not same_tree(p, s):
                    side = "this copy is newer" if newest(p) > newest(s) else "library is newer"
                    skipped.append(f"{key}/{s.name}: copy differs ({side}); merge by hand, then link")
                    continue
                actions.append((key, base, s, "replace (identical copy)" if p.is_dir() and not p.is_symlink() else "replace"))
            elif key == "claude" and base.is_dir():
                actions.append((key, base, s, "add"))
    for key, base, s, what in actions:
        print(f"{key:7s} {what:45s} {s.name}")
    for r in refused:
        print("REFUSED " + r)
    for r in skipped:
        print("SKIPPED " + r)
    if not apply:
        print(f"\nDry run: {len(actions)} links. Backups go to <skills folder>-backup/{TODAY}/. Run again with --apply.")
        return 0
    for key, base, s, what in actions:
        p = base / s.name
        if p.exists() or p.is_symlink():
            bak = base.parent / f"{base.name}-backup" / TODAY / s.name
            bak.parent.mkdir(parents=True, exist_ok=True)
            if bak.exists():
                print(f"STOP backup already exists: {bak}")
                return 1
            shutil.move(str(p), str(bak))
        make_link(p, s)
        if not is_link_to_lib(p) or not (p / "SKILL.md").is_file():
            print(f"FAIL link does not resolve: {p}")
            return 1
    print(f"Linked {len(actions)} · refused {len(refused)} · skipped (differ) {len(skipped)}")
    write_manifest(config())
    return 1 if refused else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd, apply = (args[0] if args else "status"), "--apply" in args
    if cmd == "status":
        cmd_status()
    elif cmd == "import":
        sys.exit(cmd_import(apply))
    elif cmd == "link":
        sys.exit(cmd_link(apply))
    else:
        sys.exit(__doc__)

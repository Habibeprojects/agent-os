#!/usr/bin/env python3
"""Agent OS command line. Standard library only. Works on Windows, macOS and Linux (Python 3.8+).

Usage (run from anywhere):
  python scripts/os.py install [--global-skills] [--dry-run]   copy skills, add global pointers (backups made)
  python scripts/os.py doctor                                   check the OS and this machine
  python scripts/os.py settings [--apply]                       safe Claude Code settings (backup first)
  python scripts/os.py validate <dir> [--json]                  lint skills against the skill rules
  python scripts/os.py recall <words...> [-n 8] [--vault|--no-vault]  deterministic search of the OS, then the Obsidian vault; no model
  python scripts/os.py track [day|week|habits] [--date D] [--days N] [--write]  activity ledger from the agents' own logs (scripts/tracker.py)
  python scripts/os.py background [install|status|uninstall] [--dry-run]   macOS: tracker every 15 min + Command Centre always on + app icon
  python scripts/os.py store "<line>" --file <path> [--section "<heading>"]
  python scripts/os.py index --check | --gaps                   index coverage / unanswered gaps
  python scripts/os.py notes                                    open skill notes (calibrate)
  python scripts/os.py secrets                                  scan the repo for secrets
  python scripts/os.py brief                                    10-line daily brief (no model)
  python scripts/os.py sync                                     git pull + install (Mac or PC)
  python scripts/os.py split-skill <dir> --backup <folder>      turn a long skill into a skill tree
  python scripts/os.py test                                     run the OS self-tests
"""
import argparse
import datetime as _dt
import filecmp
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get("AGENT_OS_HOME") or Path.home())  # AGENT_OS_HOME lets tests use a fake home
TODAY = _dt.date.today().isoformat()
MARK_START, MARK_END = "<!-- AGENT OS:start -->", "<!-- AGENT OS:end -->"
SKIP_DIRS = {".git", "node_modules", "_private", "_inbox", ".claude", ".agents", "__pycache__", "runs", ".state"}

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ---------------------------------------------------------------- helpers
def read(p):
    try:
        return Path(p).read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeError):
        return ""


def write(p, text, dry=False):
    p = Path(p)
    if dry:
        print("  would write", p)
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def backup(p, dry=False):
    p = Path(p)
    if not p.exists():
        return None
    b = p.with_name(p.name + ".bak-" + TODAY.replace("-", ""))
    if not b.exists() and not dry:
        shutil.copy2(p, b)
    return b


def rel(p):
    try:
        return Path(p).resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(p)


def md_files(base=None):
    for dirpath, dirnames, filenames in os.walk(base or ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            if f.endswith(".md"):
                yield Path(dirpath) / f


def parse_tables(text):
    """Return a list of tables; each table is a list of dicts keyed by header."""
    tables, header, rows = [], None, []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if header is None:
                header = cells
            elif all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            else:
                rows.append(dict(zip(header, cells)))
        else:
            if header is not None:
                tables.append(rows)
            header, rows = None, []
    if header is not None:
        tables.append(rows)
    return tables


def frontmatter(text):
    """Line-based YAML-ish frontmatter parser (no regex backtracking). Returns (dict, body_lines)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, lines
    meta, key, end = {}, None, None
    for i in range(1, len(lines)):
        ln = lines[i]
        if ln.strip() == "---":
            end = i
            break
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", ln)
        if m and not ln.startswith((" ", "\t")):
            key, val = m.group(1), m.group(2).strip()
            meta[key] = "" if val in (">", "|", ">-", "|-") else val.strip("\"'")
        elif key and ln.startswith((" ", "\t")):
            meta[key] = (meta[key] + " " + ln.strip()).strip()
    if end is None:
        return {}, lines
    return meta, lines[end + 1:]


def which(cmd):
    return shutil.which(cmd) is not None


# ---------------------------------------------------------------- install
def os_skill_dirs():
    return sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())


def copy_skill(src, dest_root, dry=False, force=False):
    dest = dest_root / src.name
    if dest.exists() and not (dest / ".agent-os").exists() and not force:
        return "skip (a different skill with this name exists)"
    if dry:
        return "would copy"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("NOTES.md", "__pycache__"))
    (dest / ".agent-os").write_text("Copied from Agent OS skills/ — edit the source, not this copy.\n", encoding="utf-8")
    return "ok"


def global_block():
    r = ROOT.as_posix()
    return f"""{MARK_START}
## Agent OS (shared context for all agents)
the owner's agent OS lives at `{r}`. Before real work, read `{r}/AGENTS.md` (map + rules) and open only the files it points to.
Find anything: `python "{r}/scripts/os.py" recall <words>`.
Always: ask before commit, push, deploy, send, post, spend or saving into a client's Drive · never invent facts · no sensitive personal data · secrets stay out · commits under the owner's identity with no AI co-author lines · never touch `Desktop/do-not-touch/` or `private-credentials/`.
{MARK_END}"""


def put_block(path, dry=False):
    path = Path(path)
    old = read(path)
    block = global_block()
    if MARK_START in old and MARK_END in old:
        new = old[: old.index(MARK_START)] + block + old[old.index(MARK_END) + len(MARK_END):]
    else:
        new = (old.rstrip() + "\n\n" if old.strip() else "") + block + "\n"
    if new == old:
        return "unchanged"
    backup(path, dry)
    write(path, new, dry)
    return "updated"


def cmd_install(a):
    dry = a.dry_run
    print(f"Agent OS at {ROOT}")
    skills = os_skill_dirs()
    targets = [ROOT / ".claude" / "skills", ROOT / ".agents" / "skills"]
    if a.global_skills:
        targets += [HOME / ".claude" / "skills", HOME / ".agents" / "skills"]
    for t in targets:
        if not dry:
            t.mkdir(parents=True, exist_ok=True)
        local = ROOT in t.parents  # repo-local copies are always ours to replace
        res = [copy_skill(s, t, dry, force=local) for s in skills]
        skipped = [s.name for s, r in zip(skills, res) if r.startswith("skip")]
        print(f"  skills -> {t}: {len(skills) - len(skipped)} {'to copy' if dry else 'copied'}" + (f", skipped {skipped}" if skipped else ""))
    # files that remote tools can't write (dot folders) and old scripts replaced by os.py
    gh = ROOT / ".github" / "copilot-instructions.md"
    if not gh.exists():
        write(gh, "# Agent OS\n\nFollow `AGENTS.md` at the repo root. It is the single source of truth for rules, context and approval gates. Open the files it points to only when needed.\n", dry)
        print(f"  wrote {rel(gh)}")
    old = [ROOT / "scripts" / n for n in ("check-secrets.sh", "install-global.ps1", "install-global.sh", "sync-skills.ps1", "sync-skills.sh")]
    for o in old:
        if o.exists():
            dest = ROOT / "archive" / "scripts-2026-11-16" / o.name
            if not dry:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(o), str(dest))
            print(f"  archived old script {o.name} -> {rel(dest)}")
    write(HOME / ".agent-os", ROOT.as_posix() + "\n", dry)
    if not dry:
        print(f"  wrote {HOME / '.agent-os'}")
    for d, f in ((".claude", "CLAUDE.md"), (".codex", "AGENTS.md"), (".gemini", "GEMINI.md")):
        if (HOME / d).is_dir():
            print(f"  global pointer {HOME / d / f}: {put_block(HOME / d / f, dry)}")
        else:
            print(f"  global pointer ~/{d}/{f}: skipped ({d} not found — tool not installed)")
    if (HOME / ".codex").is_dir():
        for toml in sorted((ROOT / "codex" / "agents").glob("*.toml")):
            dest = HOME / ".codex" / "agents" / toml.name
            if dest.exists() and filecmp.cmp(toml, dest, shallow=False):
                continue
            backup(dest, dry)
            if not dry:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(toml, dest)
            print(f"  codex helper -> {dest}")
    if (HOME / ".claude").is_dir():
        for st in sorted((ROOT / "output-styles").glob("*.md")):
            dest = HOME / ".claude" / "output-styles" / st.name
            if not dry:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(st, dest)
            print(f"  output style -> {dest}  (turn on with /output-style)")
    print(f"  git hooks: {install_git_hooks(dry)}")
    print("\nHermes: add this folder to ~/.hermes/config.yaml →\n  skills:\n    external_dirs:\n      - " + (ROOT / "skills").as_posix())
    print("Next: python scripts/os.py doctor   ·   python scripts/os.py settings   (shows safe settings, --apply to write)")


# ---------------------------------------------------------------- settings
DENY = ["Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)", "Bash(rm -rf:*)",
        "Read(**/do-not-touch/**)", "Read(**/private-credentials/**)"]
ASK = ["Bash(git push:*)", "Bash(vercel --prod:*)", "Bash(vercel deploy --prod:*)", "Bash(netlify deploy --prod:*)",
       "Bash(gh repo create:*)", "Bash(npm publish:*)"]


def guard_command():
    py = ("py -3" if shutil.which("py") else "python") if os.name == "nt" else "python3"
    return f'{py} "{(ROOT / "scripts" / "hooks" / "os_guard.py").as_posix()}"'


def cmd_settings(a):
    path = HOME / ".claude" / "settings.json"
    raw = read(path)
    try:
        cfg = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as e:
        print(f"FAIL {path} is not valid JSON ({e}). Fix it by hand first; nothing changed.")
        return 1
    changes = []
    if int(cfg.get("cleanupPeriodDays", 30) or 30) < 365:
        cfg["cleanupPeriodDays"] = 365
        changes.append("cleanupPeriodDays: 365 (keep sessions a year instead of 30 days)")
    perms = cfg.setdefault("permissions", {})
    for key, rules in (("deny", DENY), ("ask", ASK)):
        lst = perms.setdefault(key, [])
        for r in rules:
            if r not in lst:
                lst.append(r)
                changes.append(f"permissions.{key} += {r}")
    hooks = cfg.setdefault("hooks", {}).setdefault("PreToolUse", [])
    if "os_guard.py" not in json.dumps(hooks):
        hooks.append({"matcher": "Bash|PowerShell|Read|Edit|Write|MultiEdit|Grep|Glob", "hooks": [{"type": "command", "command": guard_command()}]})
        changes.append("hooks.PreToolUse += os_guard.py (blocks AI co-author lines, root git add, off-limits folders)")
    if perms.get("defaultMode") == "bypassPermissions":
        changes.append("NOTE: defaultMode is bypassPermissions — change it by hand to 'acceptEdits' or 'auto' (not changed here)")
    if not changes:
        print(f"PASS {path} already has the safe settings.")
        return 0
    print(f"Proposed changes to {path}:")
    for c in changes:
        print("  - " + c)
    if not a.apply:
        print("\nNothing written. Run again with --apply (a dated .bak copy is made first).")
        return 0
    b = backup(path)
    write(path, json.dumps(cfg, indent=2) + "\n")
    print(f"\nWritten. Backup: {b}" if b else "\nWritten (new file).")
    print("Effort: set medium per session with /effort (or the model picker) — not changed here.")
    return 0


# ---------------------------------------------------------------- validate
REASONING = re.compile(r"think step by step|write out your (reasoning|thinking)|show your (reasoning|thinking)|explain your reasoning step", re.I)
PERSONAL = re.compile(r"[A-Za-z]:[\\/]Users[\\/]|/Users/[a-z]|/home/[a-z]")
RISKY = re.compile(r"\b(send|publish|deploy|push|post|spend|buy|purchase|delete)\b", re.I)
GATE = re.compile(r"\b(ask|approv|never|ok\b|draft|only after|without)", re.I)


def find_skills(base):
    base = Path(base).expanduser()
    if (base / "SKILL.md").is_file():
        return [base]
    out = []
    for p in sorted(base.iterdir()) if base.is_dir() else []:
        if p.name.startswith(".") or p.name == "_archive":
            continue
        if (p / "SKILL.md").is_file():
            out.append(p)
        elif p.is_dir():
            out += [q for q in sorted(p.iterdir()) if (q / "SKILL.md").is_file()]
    return out


def lint_skill(d):
    issues = []  # (level, rule, message)
    text = read(d / "SKILL.md")
    meta, body = frontmatter(text)
    name, desc = meta.get("name", ""), meta.get("description", "")
    add = lambda lvl, rule, msg: issues.append({"level": lvl, "rule": rule, "msg": msg})
    if not meta:
        add("FAIL", 5, "no frontmatter (--- name/description ---)")
    if not name:
        add("FAIL", 5, "missing name")
    elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        add("FAIL", 5, f"name '{name}' must be kebab-case, max 64 chars")
    elif name != d.name:
        add("WARN", 5, f"name '{name}' differs from folder '{d.name}'")
    if not desc:
        add("FAIL", 5, "missing description")
    else:
        if len(desc) > 1024:
            add("FAIL", 5, f"description is {len(desc)} chars (max 1024)")
        if "<" in desc or ">" in desc:
            add("FAIL", 5, "description contains angle brackets")
        if re.match(r"(use (this|when)|i |you |we )", desc.strip(), re.I):
            add("WARN", 5, "description should start with what the skill does (third person), then 'Use when …'")
        if not re.search(r"\bwhen\b", desc, re.I):
            add("WARN", 5, "description doesn't say when to use it")
    n = len(body)
    if n > 500:
        add("FAIL", 1, f"SKILL.md body is {n} lines (max 500) — split into a skill tree")
    elif n > 150:
        add("WARN", 1, f"SKILL.md body is {n} lines (aim < 120) — move detail to linked files")
    body_text = "\n".join(body)
    for f in sorted(d.rglob("*.md")):
        r = f.relative_to(d).as_posix()
        if r in ("SKILL.md", "NOTES.md") or r.startswith("evals/") or "/node_modules/" in r:
            continue
        if f.name not in body_text and r not in body_text:
            add("WARN", 1, f"{r} is not linked from SKILL.md (keep references one level deep)")
        lines = read(f).splitlines()
        if len(lines) > 100 and not any(re.match(r"#+\s*(contents|table of contents)", l, re.I) for l in lines[:20]):
            add("WARN", 2, f"{r} has {len(lines)} lines but no Contents list at the top")
    if REASONING.search(text):
        add("FAIL", 13, "asks the model to echo its reasoning — ask for the answer + a short explanation")
    if PERSONAL.search(text):
        add("WARN", 9, "contains a personal absolute path — use paths relative to the skill or OS root")
    if re.search(r"\w\\[\w.-]+\\[\w.-]+", body_text) and not re.search(r"[A-Za-z]:\\", body_text):
        add("WARN", 9, "backslash paths — use forward slashes")
    ev = d / "evals" / "prompts.md"
    if not ev.is_file():
        add("WARN", 11, "no evals/prompts.md (3 test prompts + baseline)")
    elif len(re.findall(r"^\s*\d+\.\s", read(ev), re.M)) < 3:
        add("WARN", 11, "evals/prompts.md has fewer than 3 numbered prompts")
    if RISKY.search(body_text):
        top = "\n".join([l for l in body if l.strip()][:8])
        if not GATE.search(top):
            add("WARN", 12, "can send/publish/deploy/spend but no approval rule in the first lines")
    caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", body_text) if w not in {"SKILL", "NOTES", "INDEX", "AGENTS", "CLAUDE", "GEMINI", "MEMORY", "the owner", "BUILT", "LEARNED", "NEXT", "JSON", "HTML", "HIPAA", "README", "TODO", "FAIL", "PASS", "WARN", "SELL", "LIVE", "LEARN", "BUILD", "SILENT", "ARMS", "OPENROUTER", "NPPES", "PATH", "HTTP", "API", "UTF"}]
    if len(caps) > 4:
        add("WARN", 4, f"{len(caps)} ALL-CAPS words — newer models over-react to shouting; use plain words + a reason")
    return {"skill": d.name, "path": d.as_posix(), "lines": n, "model": meta.get("model", ""), "issues": issues}


def cmd_validate(a):
    skills = find_skills(a.dir)
    if not skills:
        print(f"No skills found in {a.dir}")
        return 1
    res = [lint_skill(d) for d in skills]
    if a.json and a.out:
        Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    elif a.json:
        print(json.dumps(res, indent=2))
    else:
        for r in res:
            for i in r["issues"]:
                print(f"{i['level']} {r['skill']}: rule {i['rule']} — {i['msg']}")
    fails = sum(1 for r in res for i in r["issues"] if i["level"] == "FAIL")
    warns = sum(1 for r in res for i in r["issues"] if i["level"] == "WARN")
    clean = sum(1 for r in res if not r["issues"])
    msg = f"{len(res)} skills · {clean} clean · {fails} FAIL · {warns} WARN"
    print(msg, file=sys.stderr if a.json else sys.stdout)
    return 1 if fails else 0


# ---------------------------------------------------------------- recall / store / index
WORD = re.compile(r"[a-z0-9][a-z0-9&+.-]*")


def tokens(s):
    return [t.strip(".-") for t in WORD.findall(s.lower()) if len(t.strip(".-")) > 1]


def _score_lines(text, q, fname, weight_file=1, name_bonus=1):
    """Yield (score, line number, line) for every line that holds a query word. One scoring rule
    for the OS and the vault: headings count double, a line with every word gets a bonus, and
    words found in the file name add name_bonus each."""
    for i, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if not low.strip():
            continue
        found = {t for t in q if t in low}
        if not found:
            continue
        w = weight_file * (2 if line.lstrip().startswith("#") else 1)
        score = w * len(found) + (3 * w if len(found) == len(set(q)) else 0)
        score += name_bonus * sum(1 for t in q if t in fname)
        yield score, i, line.strip()


def _top(hits, n):
    hits.sort(key=lambda h: (-h[0], h[1], h[2]))
    seen, out = set(), []
    for h in hits:
        key = (h[1], h[3])
        if key in seen:
            continue
        seen.add(key)
        out.append(h)
        if len(out) >= n:
            break
    return out


def search(query, n=8):
    q = tokens(" ".join(query) if isinstance(query, list) else query)
    if not q:
        return []
    hits = []
    for f in md_files():
        rp = rel(f)
        if "/evals/" in rp or rp.startswith(("audits/", "brainstorms/")):
            continue
        weight_file = 3 if rp == "memory/INDEX.md" else 1
        hits.extend((s, rp, i, line) for s, i, line in _score_lines(read(f), q, rp.lower(), weight_file))
    return _top(hits, n)


# The Obsidian vault holds knowledge (books, courses, research, playbooks); the OS holds rules and
# current state (memory/README.md says which kind of fact lives where). recall searches both.
VAULT_SKIP = {"graphify-out", "Excalidraw"}


def vault_root():
    """The live vault, or None. AGENT_OS_VAULT overrides the default place; the marker file is the
    same one booklens checks, so a stale copy of the vault is never searched."""
    env = os.environ.get("AGENT_OS_VAULT")
    p = Path(env) if env else HOME / "Documents" / "Obsidian Vault"
    return p if (p / "90 System" / "CANONICAL-VAULT.md").exists() else None


def vault_notes(root):
    """Every note in the vault. Does not follow symlinks; skips dot-folders and generated output."""
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in VAULT_SKIP and not d.startswith("."))
        for fn in sorted(fns):
            if fn.endswith(".md"):
                yield Path(dp) / fn


def search_vault(query, n=3):
    """Best line of each matching note, at most one hit per note. Vault notes are named by topic,
    so a query word in the file name weighs more than in the OS."""
    q = tokens(" ".join(query) if isinstance(query, list) else query)
    root = vault_root()
    if not q or not root:
        return []
    best = {}
    for p in vault_notes(root):
        rp = p.relative_to(root).as_posix()
        for s, i, line in _score_lines(read(p), q, p.name.lower(), name_bonus=3):
            if rp not in best or s > best[rp][0]:
                best[rp] = (s, rp, i, line)
    return _top(list(best.values()), n)


def cmd_recall(a):
    only_vault, no_vault = getattr(a, "vault", False), getattr(a, "no_vault", False)
    hits = [] if only_vault else search(a.words, a.n)
    vhits = [] if no_vault else search_vault(a.words, a.n if only_vault else 3)
    if not hits and not vhits:
        if no_vault or not vault_root():
            print("Not in the OS. Next places: the project repo, Obsidian vault, past chats, Codex memories (memory/README.md).")
        else:
            print("Not in the OS or the vault. Next places: the project repo, past chats, Codex memories (memory/README.md).")
        return 1
    for s, p, i, t in hits:
        print(f"{p}:{i}  {t[:150]}")
    for s, p, i, t in vhits:
        print(f"vault:{p}:{i}  {t[:150]}")
    return 0


def cmd_store(a):
    root = ROOT.resolve()
    target = (root / a.file).resolve()
    if root not in target.parents:
        print("FAIL --file must be inside the OS folder")
        return 1
    line = a.text.strip()
    if not line.startswith(("-", "|")):
        line = "- " + line
    text = read(target)
    lines = text.splitlines()
    if a.section:
        idx = next((i for i, l in enumerate(lines) if l.lstrip("#").strip().lower() == a.section.lower() and l.startswith("#")), None)
        if idx is None:
            print(f"FAIL section '{a.section}' not found in {a.file}")
            return 1
        level = len(lines[idx]) - len(lines[idx].lstrip("#"))
        end = next((j for j in range(idx + 1, len(lines)) if lines[j].startswith("#") and len(lines[j]) - len(lines[j].lstrip("#")) <= level), len(lines))
        while end > idx + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(end, line)
        new = "\n".join(lines) + "\n"
    elif a.top or target.name == "decisions.md":
        first = next((i for i, l in enumerate(lines) if l.startswith("- ")), len(lines))
        lines.insert(first, line)
        new = "\n".join(lines) + "\n"
    else:
        new = (text.rstrip("\n") + "\n" if text else "") + line + "\n"
    write(target, new)
    idx_path = ROOT / "memory" / "INDEX.md"
    idx_text = read(idx_path)
    short = re.sub(r"^[-|\s]+", "", a.text.strip())[:100]
    entry = f"- {short} → {rel(target)}"
    if "## Stored memories" not in idx_text:
        idx_text = idx_text.rstrip("\n") + "\n\n## Stored memories\n"
    write(idx_path, idx_text.rstrip("\n") + "\n" + entry + "\n")
    print(f"Stored in {rel(target)} and indexed.")
    return 0


INDEX_SCOPE = ["context", "areas", "memory", "registry", "routines", "projects", "references"]


def cmd_index(a):
    idx = read(ROOT / "memory" / "INDEX.md")
    if a.gaps:
        pat = re.compile(r"_add|_not set_|\bTODO\b|confirm|\(fill in\)|\?\s*\|", re.I)
        n = 0
        for f in sorted(md_files()):
            rp = rel(f)
            if not rp.startswith(("context/", "areas/", "registry/", "skills/bank/", "projects/")):
                continue
            for i, l in enumerate(read(f).splitlines(), 1):
                if pat.search(l):
                    print(f"{rp}:{i}  {l.strip()[:140]}")
                    n += 1
        print(f"{n} gap lines")
        return 0
    missing = []
    for d in INDEX_SCOPE:
        for f in sorted((ROOT / d).glob("*.md")) if (ROOT / d).is_dir() else []:
            rp = rel(f)
            if rp not in idx and rp != "memory/INDEX.md":
                missing.append(rp)
    if (ROOT / "skills" / "README.md").exists() and "skills/README.md" not in idx:
        missing.append("skills/README.md")
    for m in missing:
        print("missing from INDEX:", m)
    print("index OK" if not missing else f"{len(missing)} files missing from memory/INDEX.md")
    return 1 if missing else 0


def cmd_notes(a):
    roots = [ROOT / "skills", HOME / ".agents" / "skills", HOME / ".claude" / "skills"]
    total = 0
    for r in roots:
        if not r.is_dir():
            continue
        for nf in sorted(r.glob("*/NOTES.md")):
            open_items = [l.strip() for l in read(nf).splitlines() if l.strip().startswith("- [ ]")]
            if open_items:
                print(f"{nf.parent.name} ({nf.as_posix()}):")
                for l in open_items:
                    print("   " + l)
                total += len(open_items)
    for t in parse_tables(read(ROOT / "memory" / "notes.md")):
        for row in t:
            if row.get("Status", "").lower().startswith("open"):
                print(f"{row.get('Skill')} (memory/notes.md): {row.get('Feedback')}")
                total += 1
    print(f"{total} open notes")
    return 0


# ---------------------------------------------------------------- secrets
SECRET_PATTERNS = [
    ("OpenAI/Anthropic-style key", re.compile(r"\bsk-(ant-)?[A-Za-z0-9_-]{24,}")),
    ("GitHub token", re.compile(r"\b(ghp|gho|ghu|ghs)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Private key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("Telegram bot token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b")),
    ("Stripe live key", re.compile(r"\b(sk|rk)_live_[A-Za-z0-9]{20,}")),
    ("Password assignment", re.compile(r"(password|passwd|api_key|secret)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]", re.I)),
]


def scan_secrets():
    found = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            p = Path(dirpath) / f
            if f.startswith(".env") and f != ".env.example":
                found.append((rel(p), 0, ".env file inside the OS"))
                continue
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico", ".webp", ".mp4"} or p.stat().st_size > 2_000_000:
                continue
            for i, line in enumerate(read(p).splitlines(), 1):
                for label, pat in SECRET_PATTERNS:
                    if pat.search(line) and "os.py" not in f:
                        found.append((rel(p), i, label))
    return found


def cmd_secrets(a):
    found = scan_secrets()
    for p, i, label in found:
        print(f"FAIL {p}:{i} — {label}")
    print("secrets: PASS (nothing found)" if not found else f"secrets: {len(found)} finding(s) — remove before committing")
    return 1 if found else 0


# ---------------------------------------------------------------- doctor
def routine_health(max_hours=26):
    """Is the Hermes scheduler alive? Its gateway rewrites cron/ticker_heartbeat every minute while it
    runs, so the file's age says when routines could last fire. jobs.json is not proof: it only lists
    what is scheduled. Returns None when Hermes is not installed on this machine."""
    cron = HOME / ".hermes" / "cron"
    if not cron.is_dir():
        return None
    hb = cron / "ticker_heartbeat"
    if not hb.exists():
        return ("WARN", "Hermes scheduler has never run on this machine (start it: hermes gateway install)")
    hours = (_dt.datetime.now() - _dt.datetime.fromtimestamp(hb.stat().st_mtime)).total_seconds() / 3600
    if hours <= max_hours:
        return ("PASS", f"Hermes scheduler alive (last tick {hours:.0f} h ago)")
    age = f"{hours / 24:.0f} days" if hours >= 48 else f"{hours:.0f} h"
    return ("WARN", f"Hermes scheduler stopped {age} ago: no routine has fired since (hermes gateway status; OL-24)")


def vault_health(max_changed=10):
    """Is the Obsidian vault joined to this OS and is its graph fresh? Read-only."""
    root = vault_root()
    if not root:
        return [("INFO", "no Obsidian vault found on this machine (set AGENT_OS_VAULT if it lives elsewhere)")]
    out = []
    m = re.search(r"^vault-path:\s*(.+)$", read(root / "90 System" / "CANONICAL-VAULT.md"), re.M)
    declared = m.group(1).strip().strip("\"'").replace("\\", "/").rstrip("/") if m else ""
    same = declared == root.as_posix().rstrip("/")
    out.append(("PASS" if same else "WARN", "vault CANONICAL-VAULT.md path matches this folder"
                + ("" if same else f" — it declares '{declared or 'nothing'}', so booklens will refuse to write")))
    g = root / "graphify-out" / "graph.json"
    if not g.exists():
        out.append(("INFO", "vault has no Graphify graph (recall searches the notes directly)"))
    else:
        built = g.stat().st_mtime
        days = int((_dt.datetime.now().timestamp() - built) // 86400)
        changed = sum(1 for p in vault_notes(root) if p.stat().st_mtime > built)
        stale = changed > max_changed
        out.append(("WARN" if stale else "PASS", f"vault graph is {days} days old, {changed} notes changed since"
                    + (" — a rebuild costs money, the owner decides (OL-27); recall searches the vault for free" if stale else "")))
    try:
        import importlib.util
        has = bool(which("graphify")) or importlib.util.find_spec("graphify") is not None
    except (ImportError, ValueError):
        has = bool(which("graphify"))
    out.append(("INFO", "graphify: " + ("found" if has else "not installed here (OL-26) — use: python scripts/os.py recall <words>")))
    return out


def cmd_doctor(a):
    out = []
    rep = lambda lvl, msg: out.append((lvl, msg))
    rh = routine_health()
    if rh:
        rep(*rh)
    for r in vault_health():
        rep(*r)
    rep(*ledger_health())
    if sys.platform == "darwin":
        bg = _background()
        have = [l for l, _ in bg.SERVICES if (bg.agents_dir(HOME) / f"{l}.plist").exists()]
        full = len(have) == len(bg.SERVICES)
        rep("PASS" if full else "INFO", f"background services: {len(have)} of {len(bg.SERVICES)} installed"
            + (" (python scripts/os.py background status)" if full else " — run: python scripts/os.py background install"))
    ag = ROOT / "AGENTS.md"
    n, size = len(read(ag).splitlines()), ag.stat().st_size if ag.exists() else 0
    rep("FAIL" if n > 200 else "WARN" if n > 150 else "PASS", f"AGENTS.md {n} lines, {size // 1024} KiB (map < 150 lines; Codex chain cap 32 KiB)")
    cl = read(ROOT / "CLAUDE.md")
    rep("PASS" if "@AGENTS.md" in cl else "FAIL", "CLAUDE.md imports @AGENTS.md (Claude Code ignores AGENTS.md when CLAUDE.md exists)")
    rep("PASS" if "# Compact instructions" in cl else "WARN", "CLAUDE.md has a '# Compact instructions' section")
    res = [lint_skill(d) for d in os_skill_dirs()]
    f = sum(1 for r in res for i in r["issues"] if i["level"] == "FAIL")
    w = sum(1 for r in res for i in r["issues"] if i["level"] == "WARN")
    rep("FAIL" if f else "WARN" if w else "PASS", f"OS skills: {len(res)} · {f} FAIL · {w} WARN (python scripts/os.py validate skills)")
    for t in (ROOT / ".claude" / "skills", ROOT / ".agents" / "skills"):
        stale = [s.name for s in os_skill_dirs() if not (t / s.name / "SKILL.md").exists() or read(t / s.name / "SKILL.md") != read(s / "SKILL.md")]
        rep("PASS" if not stale else "WARN", f"{rel(t)} in sync with skills/" + (f" — run install ({len(stale)} stale)" if stale else ""))
    pointer = read(HOME / ".agent-os").strip()
    rep("PASS" if pointer == ROOT.as_posix() else "WARN", f"~/.agent-os points here" + ("" if pointer == ROOT.as_posix() else f" (now: '{pointer or 'missing'}') — run install"))
    for d, fn in ((".claude", "CLAUDE.md"), (".codex", "AGENTS.md"), (".gemini", "GEMINI.md")):
        if not (HOME / d).is_dir():
            rep("INFO", f"~/{d} not found (tool not installed on this machine)")
            continue
        txt = read(HOME / d / fn)
        has = MARK_START in txt and ROOT.as_posix() in txt
        rep("PASS" if has else "WARN", f"~/{d}/{fn} has the Agent OS pointer" + ("" if has else " — run install"))
        if fn == "CLAUDE.md" and len(txt.splitlines()) > 200:
            rep("WARN", f"~/.claude/CLAUDE.md is {len(txt.splitlines())} lines (keep < 200, make it a router)")
        if fn == "AGENTS.md":
            if len(txt.encode("utf-8")) > 32 * 1024:
                rep("WARN", "~/.codex/AGENTS.md over 32 KiB — Codex cuts the chain")
        for ref in sorted(set(re.findall(r"^@(\S+)", txt, re.M))):
            p = Path(os.path.expanduser(ref.replace("\\", "/")))
            if not p.is_absolute():
                p = HOME / d / p
            if not p.exists():
                rep("WARN", f"~/{d}/{fn} imports a missing file: @{ref}")
    st_raw = read(HOME / ".claude" / "settings.json")
    if st_raw:
        try:
            st = json.loads(st_raw)
            cpd = int(st.get("cleanupPeriodDays", 30) or 30)
            rep("PASS" if cpd >= 365 else "WARN", f"cleanupPeriodDays = {cpd} (365 keeps a year of sessions)")
            pm = st.get("permissions", {})
            rep("PASS" if pm.get("deny") else "WARN", f"permissions.deny has {len(pm.get('deny', []))} rules (OL-14)")
            rep("FAIL" if pm.get("defaultMode") == "bypassPermissions" else "PASS", f"defaultMode = {pm.get('defaultMode', 'default')} (never bypassPermissions)")
            rep("PASS" if "os_guard.py" in json.dumps(st.get("hooks", {})) else "WARN", "os_guard hook installed (python scripts/os.py settings --apply)")
        except (json.JSONDecodeError, ValueError):
            rep("FAIL", "~/.claude/settings.json is not valid JSON")
    elif (HOME / ".claude").is_dir():
        rep("WARN", "no ~/.claude/settings.json — run python scripts/os.py settings --apply")
    cj = read(HOME / ".claude.json")
    if cj:
        try:
            mcps = list((json.loads(cj).get("mcpServers") or {}).keys())
            rep("PASS" if len(mcps) <= 3 else "WARN", f"{len(mcps)} global MCP servers" + (f" ({', '.join(mcps[:8])}) — move rarely used ones to project scope" if len(mcps) > 3 else ""))
        except json.JSONDecodeError:
            pass
    for lib in (HOME / ".agents" / "skills", HOME / ".claude" / "skills", HOME / ".codex" / "skills"):
        if lib.is_dir():
            c = sum(1 for p in lib.iterdir() if (p / "SKILL.md").exists())
            rep("PASS" if c <= 100 else "WARN", f"{c} skills in {lib} " + ("" if c <= 100 else "— descriptions load every session; run skill-audit (OL-06)"))
    pr = ROOT / "context" / "priorities.md"
    if pr.exists():
        age = (_dt.datetime.now() - _dt.datetime.fromtimestamp(pr.stat().st_mtime)).days
        rep("PASS" if age <= 14 else "WARN", f"context/priorities.md updated {age} days ago (refresh every 14)")
    loops = [r for t in parse_tables(read(ROOT / "memory" / "open-loops.md")) for r in t if r.get("Status", "").startswith(("open", "partly"))]
    rep("INFO", f"{len(loops)} open loops ({sum(1 for r in loops if r.get('Owner', '').startswith('H'))} owned by the owner)")
    sec = scan_secrets()
    rep("PASS" if not sec else "FAIL", "no secrets in the OS folder" + ("" if not sec else f" — {len(sec)} finding(s), run: python scripts/os.py secrets"))
    gi = read(ROOT / ".gitignore")
    rep("PASS" if "_inbox/" in gi else "WARN", "_inbox/ (private material) is gitignored")
    if (ROOT / ".git").exists() and which("git"):
        try:
            name = subprocess.run(["git", "-C", str(ROOT), "config", "user.name"], capture_output=True, text=True, timeout=10).stdout.strip()
            bot = name.lower() in ("", "claude", "codex", "gemini", "copilot", "agent", "ai")
            rep("WARN" if bot else "PASS", f"git user.name = '{name or 'not set'}'" + (" — set the owner's own identity: git config user.name / user.email" if bot else " (commits under the owner's identity)"))
            logb = subprocess.run(["git", "-C", str(ROOT), "log", "-20", "--format=%B"], capture_output=True, text=True, timeout=10).stdout
            rep("WARN" if re.search(r"co-authored-by", logb, re.I) else "PASS", "no AI co-author lines in the last 20 commits")
        except (OSError, subprocess.SubprocessError):
            pass
        hk = ROOT / ".git" / "hooks"
        ok = "Agent OS" in read(hk / "pre-commit") and "Agent OS" in read(hk / "commit-msg")
        rep("PASS" if ok else "WARN", "git pre-commit + commit-msg hooks installed" + ("" if ok else " — run install"))
    else:
        rep("INFO", "OS folder is not a git repo yet (OL-20)")
    for tool in ("claude", "codex", "gemini", "agy", "hermes", "git", "gh"):
        rep("INFO", f"{tool}: {'found' if which(tool) else 'not on PATH'}")
    order = {"FAIL": 0, "WARN": 1, "PASS": 2, "INFO": 3}
    for lvl, msg in sorted(out, key=lambda x: order[x[0]]):
        print(f"{lvl:4} {msg}")
    fails = sum(1 for l, _ in out if l == "FAIL")
    print(f"\n{fails} FAIL · {sum(1 for l, _ in out if l == 'WARN')} WARN")
    return 1 if fails else 0



# ---------------------------------------------------------------- split-skill (rule 1: skill tree)
KEEP_WORDS = re.compile(r"rule|read first|critical|important|must|never|safety|usage|purpose|when to use|quick ?start|authenticat|overview", re.I)
SPLIT_MARK = "<!-- split by agent-os os.py split-skill -->"


def _headings(lines):
    fence, out = False, []
    for i, l in enumerate(lines):
        if l.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else re.match(r"^(#{1,3})\s+(.+?)\s*#*\s*$", l)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def split_skill(d, backup=None, dry=False, keep_max=150):
    d = Path(d)
    text = read(d / "SKILL.md")
    if SPLIT_MARK in text:
        return "skip (already split)"
    lines = text.splitlines()
    end = 0
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), 0)
    head, body = lines[: end + 1] if end else [], lines[end + 1:] if end else lines
    if len(body) <= 500:
        return f"skip ({len(body)} lines, under 500)"
    hs = _headings(body)
    level = 1 if sum(1 for h in hs if h[1] == 1) >= 3 else 2
    cuts = [h for h in hs if h[1] == level]
    if len(cuts) < 2:
        return "skip (no clear sections to split on)"
    secs = []
    for k, (i, lv, title) in enumerate(cuts):
        j = cuts[k + 1][0] if k + 1 < len(cuts) else len(body)
        secs.append((title, body[i:j]))
    intro = body[: cuts[0][0]]
    if not "".join(intro).strip():  # first section is the title/intro
        intro, secs = secs[0][1], secs[1:]
    keep, move = list(intro), []
    for title, sl in secs:
        small = len(sl) <= 25
        if ((KEEP_WORDS.search(title) and len(sl) <= 80) or small) and len(keep) + len(sl) <= keep_max:
            keep += sl
        else:
            move.append((title, sl))
    if not move:
        return "skip (nothing to move)"
    groups = []  # merge neighbours so each file has >= 60 lines (avoids dozens of tiny files)
    for title, sl in move:
        if groups and len(groups[-1][2]) < 60:
            groups[-1][1] = title
            groups[-1][2] += sl
        else:
            groups.append([title, title, list(sl)])
    move = [((a if a == b else f"{a} … {b}"), sl) for a, b, sl in groups]
    main = max(move, key=lambda m: len(m[1]) if re.search(r"must do|workflow|steps|process|pipeline|invoked|how to", m[0], re.I) else 0)
    if not re.search(r"must do|workflow|steps|process|pipeline|invoked|how to", main[0], re.I):
        main = None
    rows, files, main_file = [], [], None
    for n, (title, sl) in enumerate(move, 1):
        slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[^\w\s-]", "", title.lower())).strip("-")[:40] or f"part-{n}"
        rp = f"reference/{n:02d}-{slug}.md"
        sub = [h for h in _headings(sl) if h[1] == level + 1]
        content = [SPLIT_MARK, "_Part of the skill: paths here are relative to the skill folder (one level up)._", ""]
        content += sl[:1]
        if len(sl) > 100 and sub:
            content += ["", "## Contents"] + [f"- {t}" for _, _, t in sub] + [""]
        content += sl[1:]
        files.append((rp, "\n".join(content).rstrip() + "\n"))
        start = " **(start here)**" if main and title == main[0] else ""
        rows.append(f"| {re.sub(r'[|`*]', '', title)[:70]}{start} | `{rp}` | {len(sl)} |")
        if start:
            main_file = rp
    router = ["", SPLIT_MARK, f"{'#' * level} Reference files — open only the one the task needs",
              "These parts were moved out of this file to keep it short (skill rule 1). Read the matching file before doing that part; they are listed in the original order.",
              ] + ([f"**For the main job, read `{main_file}` first and follow its steps in order.**"] if main_file else []) + ["", "| Part | File | Lines |", "|---|---|---|"] + rows
    new = "\n".join(head + keep + router).rstrip() + "\n"
    if dry:
        return f"would split: SKILL.md {len(body)} -> {len(keep) + len(router)} lines, {len(files)} reference files"
    if backup:
        bdir = Path(backup).expanduser() / d.name
        bdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(d / "SKILL.md", bdir / "SKILL.md")
    for rp, c in files:
        write(d / rp, c)
    write(d / "SKILL.md", new)
    return f"split: SKILL.md {len(body)} -> {len(keep) + len(router)} lines, {len(files)} reference files"


def cmd_split(a):
    for d in a.dirs:
        print(f"{Path(d).name}: {split_skill(d, a.backup, a.dry_run)}")
    return 0



# ---------------------------------------------------------------- brief (deterministic daily brief, no model)
def build_brief(max_loops=6):
    loops = [r for t in parse_tables(read(ROOT / "memory" / "open-loops.md")) for r in t
             if r.get("ID", "").startswith("OL-") and not r.get("Status", "").lower().startswith("done")]
    mine = [r for r in loops if r.get("Owner", "").startswith("H")]
    pr_path = ROOT / "context" / "priorities.md"
    pr = read(pr_path)
    m = re.search(r"## This month.*?\n(.*?)(\n## |\Z)", pr, re.S)
    prios = [re.sub(r"^\d+\.\s*", "", l).strip() for l in (m.group(1).splitlines() if m else []) if re.match(r"^\d+\.", l.strip())]
    proof = [l.strip().lstrip("- ") for l in read(ROOT / "memory" / "proof-log.md").splitlines() if re.match(r"^-?\s*\d{4}-\d{2}-\d{2}", l.strip())]
    notes = sum(1 for p in (ROOT / "skills").glob("*/NOTES.md") for l in read(p).splitlines() if l.strip().startswith("- [ ]"))
    age = (_dt.datetime.now() - _dt.datetime.fromtimestamp(pr_path.stat().st_mtime)).days if pr_path.exists() else None
    clean = lambda x: re.sub(r"[*`]", "", x)
    out = [f"Agent OS brief · {TODAY}"]
    if prios:
        out.append("Focus: " + clean(prios[0])[:140])
    out.append(f"Waiting on you: {len(mine)} open loops" + (":" if mine else ""))
    for r in mine[:max_loops]:
        out.append(f"  {r.get('ID')} {clean(r.get('Item', ''))[:110]}")
    if len(mine) > max_loops:
        out.append(f"  … +{len(mine) - max_loops} more (memory/open-loops.md)")
    if proof:
        out.append("Last proof: " + clean(proof[-1])[:150])
    rh = routine_health()
    if rh and rh[0] != "PASS":
        out.append("Routines: " + rh[1])
    try:
        act = _tracker().one_line(ROOT)
        if act:
            out.append(act[:170])
    except Exception:  # the brief must print even if the ledger is broken
        pass
    if notes:
        out.append(f"Parked skill notes: {notes} (say: apply notes)")
    if age is not None and age > 14:
        out.append(f"Priorities are {age} days old — refresh context/priorities.md")
    return "\n".join(out)


def cmd_brief(a):
    if not getattr(a, "no_track", False):
        try:  # keep the ledger fresh whenever the brief runs; unchanged logs are skipped, so this is quick
            _tracker().collect(ROOT, HOME)
        except Exception as e:  # the brief must print even when a log cannot be read
            print(f"(activity ledger not refreshed: {type(e).__name__})")
    print(build_brief(a.n))
    return 0


# ---------------------------------------------------------------- track (activity ledger, scripts/tracker.py)
def _tracker():
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import tracker
    return tracker


def ledger_health(max_hours=48):
    """When was the activity ledger last collected? None-safe: never raises, never creates the ledger."""
    try:
        tr = _tracker()
        con = tr.connect(ROOT, create=False)
        if not con:
            return ("INFO", "no activity ledger yet — run: python scripts/os.py track")
        row = con.execute("SELECT value FROM meta WHERE key = 'collected'").fetchone()
        n = con.execute("SELECT COUNT(*) FROM sessions WHERE agent IN ('claude', 'codex')").fetchone()[0]
        con.close()
        hours = (_dt.datetime.now() - _dt.datetime.fromisoformat(row[0])).total_seconds() / 3600 if row else 1e9
        return ("PASS" if hours <= max_hours else "WARN",
                f"activity ledger: {n} sessions, collected {hours:.0f} h ago" + ("" if hours <= max_hours else " — run: python scripts/os.py track"))
    except Exception as e:  # a broken ledger must never break doctor or brief
        return ("WARN", f"activity ledger unreadable ({type(e).__name__}) — delete ledger/ledger.db and run track")


def _background():
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import background
    return background


def cmd_background(a):
    """macOS background services: tracker every 15 minutes, Command Centre always on, app watcher, app icon."""
    bg = _background()
    if a.what == "install":
        return bg.install(ROOT, HOME, dry=a.dry_run)
    if a.what == "uninstall":
        return bg.uninstall(HOME)
    return bg.status(ROOT, HOME)


def cmd_track(a):
    tr = _tracker()
    if not a.no_collect:
        st = tr.collect(ROOT, HOME, full=a.full)
        line = (f"collected: {st['read']} session files read, {st['skipped']} unchanged · claude {st['claude']} · codex {st['codex']} · "
                f"hermes runs {st['hermes']} · antigravity {st['antigravity']} · commits {st.get('commits', 0)} · mac days {st.get('mac_days', 0)}")
        if getattr(a, "quiet", False):      # the background service: one dated line for its log, no report
            print(f"{_dt.datetime.now().isoformat(timespec='seconds')} {line}")
            return 0
        print(line + "\n")
    day = a.date or TODAY
    if a.what == "week":
        text = tr.week_report(ROOT, a.date, a.days or 7)
        if a.write:
            end = _dt.date.fromisoformat(a.date) if a.date else _dt.date.today()
            y, w, _ = end.isocalendar()
            out = ROOT / "ledger" / "reports" / f"{y}-W{w:02d}.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text + "\n", encoding="utf-8")
            print(f"saved {rel(out)}\n")
        print(text)
    elif a.what == "habits":
        con = tr.connect(ROOT, create=False)
        end = _dt.date.fromisoformat(day)
        for h in tr.habits(con, (end - _dt.timedelta(days=(a.days or 14) - 1)).isoformat(), end.isoformat()):
            print("- " + h)
        con.close()
    else:
        print(tr.day_report(ROOT, day))
    return 0


# ---------------------------------------------------------------- sync (pull + install on any machine)
def cmd_sync(a):
    if not (ROOT / ".git").exists() or not which("git"):
        print("FAIL this folder is not a git clone (or git is missing)")
        return 1
    run = lambda *c: subprocess.run(["git", "-C", str(ROOT), *c], capture_output=True, text=True)
    dirty = run("status", "--porcelain").stdout.strip()
    if dirty:
        print("Local changes present — commit or stash them first (nothing pulled):")
        print(dirty)
        return 1
    r = run("pull", "--ff-only")
    print(r.stdout.strip() or r.stderr.strip())
    if r.returncode:
        return 1
    a2 = argparse.Namespace(global_skills=False, dry_run=False)
    cmd_install(a2)
    return 0


# ---------------------------------------------------------------- git hooks for this repo
PRE_COMMIT = """#!/bin/sh
# Agent OS pre-commit: no secrets, skills pass, index complete. Installed by scripts/os.py install.
PY=python3; command -v python3 >/dev/null 2>&1 || PY=python; command -v py >/dev/null 2>&1 && PY="py -3"
$PY scripts/os.py secrets >/dev/null || { echo "Agent OS: secrets found — run: python scripts/os.py secrets"; exit 1; }
$PY scripts/os.py validate skills >/dev/null || { echo "Agent OS: a skill fails — run: python scripts/os.py validate skills"; exit 1; }
$PY scripts/os.py index --check >/dev/null || echo "Agent OS: note — some files are missing from memory/INDEX.md (python scripts/os.py index --check)"
exit 0
"""
COMMIT_MSG = """#!/bin/sh
# Agent OS commit-msg: commits are the owner's own — no AI co-author lines (AGENTS.md rule 5).
if grep -qi '^co-authored-by:' "$1"; then
  echo "Agent OS: remove the Co-Authored-By line (commits go under the owner's own identity)."; exit 1
fi
exit 0
"""


def install_git_hooks(dry=False):
    hooks = ROOT / ".git" / "hooks"
    if not hooks.is_dir():
        return "skipped (not a git repo)"
    for name, body in (("pre-commit", PRE_COMMIT), ("commit-msg", COMMIT_MSG)):
        p = hooks / name
        if read(p) == body:
            continue
        if p.exists() and "Agent OS" not in read(p):
            backup(p, dry)
        if not dry:
            p.write_text(body, encoding="utf-8", newline="\n")
            try:
                p.chmod(0o755)
            except OSError:
                pass
    return "ok (pre-commit, commit-msg)"


def cmd_test(a):
    import unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py", top_level_dir=str(ROOT / "tests"))
    r = unittest.TextTestRunner(verbosity=1 if a.quiet else 2).run(suite)
    return 0 if r.wasSuccessful() else 1


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(prog="os.py", description="Agent OS tools (stdlib only)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("install"); p.add_argument("--global-skills", action="store_true"); p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_install)
    p = sp.add_parser("doctor"); p.set_defaults(fn=cmd_doctor)
    p = sp.add_parser("settings"); p.add_argument("--apply", action="store_true"); p.set_defaults(fn=cmd_settings)
    p = sp.add_parser("validate"); p.add_argument("dir"); p.add_argument("--json", action="store_true"); p.add_argument("--out", help="write the JSON to this file (UTF-8)"); p.set_defaults(fn=cmd_validate)
    p = sp.add_parser("recall"); p.add_argument("words", nargs="+"); p.add_argument("-n", type=int, default=8)
    p.add_argument("--vault", action="store_true", help="search only the Obsidian vault")
    p.add_argument("--no-vault", action="store_true", help="search only the OS"); p.set_defaults(fn=cmd_recall)
    p = sp.add_parser("store"); p.add_argument("text"); p.add_argument("--file", required=True); p.add_argument("--section"); p.add_argument("--top", action="store_true", help="insert before the first list item (newest-first files)"); p.set_defaults(fn=cmd_store)
    p = sp.add_parser("index"); g = p.add_mutually_exclusive_group(); g.add_argument("--check", action="store_true"); g.add_argument("--gaps", action="store_true"); p.set_defaults(fn=cmd_index)
    p = sp.add_parser("notes"); p.set_defaults(fn=cmd_notes)
    p = sp.add_parser("secrets"); p.set_defaults(fn=cmd_secrets)
    p = sp.add_parser("brief"); p.add_argument("-n", type=int, default=6)
    p.add_argument("--no-track", action="store_true", help="do not refresh the activity ledger first"); p.set_defaults(fn=cmd_brief)
    p = sp.add_parser("track"); p.add_argument("what", nargs="?", default="day", choices=["day", "week", "habits"])
    p.add_argument("--date", help="YYYY-MM-DD (default: today)"); p.add_argument("--days", type=int)
    p.add_argument("--write", action="store_true", help="week: also save ledger/reports/<year>-W<week>.md")
    p.add_argument("--full", action="store_true", help="re-read every log, not only changed ones")
    p.add_argument("--quiet", action="store_true", help="collect only, print one line (used by the background service)")
    p.add_argument("--no-collect", action="store_true", help="report from the ledger as it is"); p.set_defaults(fn=cmd_track)
    p = sp.add_parser("background"); p.add_argument("what", nargs="?", default="status", choices=["install", "status", "uninstall"])
    p.add_argument("--dry-run", action="store_true", help="install: show what would be written, change nothing"); p.set_defaults(fn=cmd_background)
    p = sp.add_parser("sync"); p.set_defaults(fn=cmd_sync)
    p = sp.add_parser("test"); p.add_argument("--quiet", action="store_true"); p.set_defaults(fn=cmd_test)
    p = sp.add_parser("split-skill"); p.add_argument("dirs", nargs="+"); p.add_argument("--backup", help="copy the original SKILL.md here first"); p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_split)
    a = ap.parse_args(argv)
    if a.cmd == "validate" and not Path(a.dir).expanduser().is_absolute() and not Path(a.dir).exists():
        a.dir = str(ROOT / a.dir)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Agent OS Command Centre v2 — local mission control for the owner and all your coding agents.

Remixes ideas from community courses, Nate Herk AIS-OS + token-dashboard + claude-code-mods,
and top GitHub agent command centers (Vibe Kanban, Mission Control, Emdash, Minions, Codeman).

Run:  python3 apps/command-centre/server.py   ->  http://127.0.0.1:8765
Strictly binds to 127.0.0.1, requires Host validation + X-Token CSRF header for writes, blocks all
off-limits folders and sensitive files, protects root `workspace/.git`, and keeps human-in-the-loop
Review gates before any task is marked Done. Standard library only (macOS + Windows).
"""
import datetime as _dt
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DESKTOP = ROOT.parent
PORT = int(os.environ.get("AGENT_OS_CC_PORT", "8765"))
TOKEN = secrets.token_urlsafe(24)
RUNS = HERE / "runs"


def _augment_path():
    """Include fnm/nvm/Homebrew/user bins so `claude -p` works inside macOS launchd services."""
    home = Path.home()
    extra = [
        home / ".local" / "bin",
        Path("/opt/homebrew/bin"),
        Path("/usr/local/bin"),
        *sorted((home / "Library" / "Application Support" / "fnm" / "node-versions").glob("*/installation/bin"), reverse=True),
        *sorted((home / ".local" / "share" / "fnm" / "node-versions").glob("*/installation/bin"), reverse=True),
        *sorted((home / ".nvm" / "versions" / "node").glob("*/bin"), reverse=True),
    ]
    cur = os.environ.get("PATH", "").split(os.pathsep)
    merged = list(dict.fromkeys([str(p) for p in extra if p.is_dir()] + [p for p in cur if p]))
    os.environ["PATH"] = os.pathsep.join(merged)


_augment_path()

spec = importlib.util.spec_from_file_location("agent_os", ROOT / "scripts" / "os.py")
hos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hos)

ALLOWED_OS_TOOLS = "Read,Grep,Glob,Edit,Write,Bash(python scripts/os.py:*),Bash(python3 scripts/os.py:*)"
ALLOWED_PROJECT_READ_TOOLS = "Read,Grep,Glob"
ALLOWED_PROJECT_DRAFT_TOOLS = "Read,Grep,Glob,Edit,Write,Bash(npm test:*),Bash(npm run build:*),Bash(npm run lint:*),Bash(npx tsc:*),Bash(pytest:*),Bash(python3 -m unittest:*),Bash(git status:*),Bash(git diff:*)"

MODELS = ("default", "haiku", "sonnet", "opus")
EFFORTS = ("low", "medium", "high")
STAGES = ("backlog", "scoped", "in_progress", "review", "done")
OFF_LIMIT_PARTS = ("do-not-touch", "private-credentials")
BLOCKED_FILE_PAT = re.compile(
    r"(^\.env($|\.)|auth\.json$|cookies\.json$|oauth_creds\.json$|\.pem$|\.key$|\.p12$|credentials|leads?.*\.csv$)",
    re.I,
)

ACTIONS = {
    "brief": {"label": "Today's brief", "kind": "local", "args": ["brief"]},
    "doctor": {"label": "Check setup (doctor)", "kind": "local", "args": ["doctor"]},
    "test": {"label": "Self-tests", "kind": "local", "args": ["test", "--quiet"]},
    "validate": {"label": "Lint OS skills", "kind": "local", "args": ["validate", "skills"]},
    "notes": {"label": "List parked notes", "kind": "local", "args": ["notes"]},
    "gaps": {"label": "Find context gaps", "kind": "local", "args": ["index", "--gaps"]},
    "secrets": {"label": "Scan for secrets", "kind": "local", "args": ["secrets"]},
    "track": {"label": "Collect activity (today)", "kind": "local", "args": ["track"]},
    "track-week": {"label": "Weekly activity report", "kind": "local", "args": ["track", "week", "--write"]},
    "os-audit": {
        "label": "Run os-audit",
        "kind": "claude",
        "prompt": "Run the os-audit skill in this folder. Report only. Change nothing except the audits folder and status cells in memory/open-loops.md.",
    },
    "routine-scout": {
        "label": "Routine scout",
        "kind": "claude",
        "prompt": "Run the routine-audit skill in scout mode for the last 7 days. Write the cards to routines/recos.json as a JSON list with keys id, name, trigger, runner, passive, cap, hours_saved, why. Schedule nothing.",
    },
    "skill-audit": {
        "label": "Audit OS skills",
        "kind": "claude",
        "prompt": "Run the skill-audit skill on the skills folder of this OS. Write the report to the audits folder. Change no skill.",
    },
    "apply-notes": {
        "label": "Prepare notes diffs",
        "kind": "claude",
        "prompt": "Run the calibrate skill in apply mode but only PREPARE the diffs into audits/notes-diffs.md. Do not edit any skill.",
    },
}
JOBS = {}
LOCK = threading.Lock()


# ---------------------------------------------------------------- safety & path helpers
def is_off_limits(path_or_str):
    low = str(path_or_str or "").replace("\\", "/").lower()
    if any(part in low for part in OFF_LIMIT_PARTS):
        return True
    name = low.rsplit("/", 1)[-1]
    return bool(BLOCKED_FILE_PAT.search(name))


def redact_text(text):
    out = str(text or "")
    for label, pat in hos.SECRET_PATTERNS:
        out = pat.sub(f"[REDACTED:{label}]", out)
    return out


def md(path, root=None):
    return hos.read(Path(root or ROOT) / path)


def today_iso():
    return _dt.date.today().isoformat()


def resolve_project_path(folder, root=None, desktop=None):
    """Resolve a project folder from PROJECTS.md safely inside Desktop or ROOT."""
    root = Path(root or ROOT).resolve()
    desktop = Path(desktop or root.parent).resolve()
    raw = str(folder or "").strip()
    if not raw or raw in ("—", "-"):
        return None
    clean = raw.split("(+")[0].split("(")[0].split(",")[0].strip()
    if clean in ("agent-os", "agent-os", "."):
        cand = root
    elif clean.lower().startswith("desktop/"):
        sub = clean[len("desktop/"):]
        cand = desktop / sub
        if not cand.exists() and (desktop / (sub + " ")).exists():
            cand = desktop / (sub + " ")
    else:
        cand = desktop / clean
    try:
        resolved = cand.resolve()
    except OSError:
        return None
    if is_off_limits(resolved):
        return None
    if resolved != root and desktop not in resolved.parents and root not in resolved.parents:
        return None
    return resolved


def safe_os_doc(rel_path, root=None):
    """Validate and resolve a markdown/json doc strictly inside the OS folder."""
    root = Path(root or ROOT).resolve()
    raw = str(rel_path or "").strip().lstrip("/")
    if not raw or is_off_limits(raw):
        return None
    try:
        target = (root / raw).resolve()
    except OSError:
        return None
    if root not in target.parents or not target.is_file():
        return None
    rel_posix = target.relative_to(root).as_posix()
    if rel_posix.startswith(("_private/", "_inbox/", ".git/", "ledger/")):
        return None
    if target.suffix.lower() not in (".md", ".json", ".txt", ".toml", ".html"):
        return None
    if is_off_limits(target):
        return None
    return target


# ---------------------------------------------------------------- readers
def read_routines(root=None, home=None):
    """Read routine metadata from ~/.hermes/cron/jobs.json or fallback to registry/routines.md."""
    root = Path(root or ROOT)
    home = Path(home or hos.HOME)
    out = []
    hermes_jobs = home / ".hermes" / "cron" / "jobs.json"
    if hermes_jobs.is_file():
        try:
            data = json.loads(hos.read(hermes_jobs) or "{}")
            items = data.get("jobs", data)
            items = list(items.values()) if isinstance(items, dict) else (items if isinstance(items, list) else [])
            for j in items:
                if not isinstance(j, dict):
                    continue
                p = str(j.get("prompt") or j.get("message") or "")
                mode = "passive" if ("SILENT" in p or "passive" in p.lower()) else "active"
                cap_m = re.search(r"Cap:\s*([^\].\n]+)", p, re.I)
                cap = cap_m.group(1).strip() if cap_m else ("capped" if re.search(r"\bcap\b|\bbudget\b", p, re.I) else "unset")
                out.append({
                    "name": str(j.get("name", ""))[:60],
                    "when": str((j.get("schedule") or {}).get("expr") or ""),
                    "model": str(j.get("model") or "default"),
                    "mode": mode,
                    "cap": cap[:45],
                })
        except (ValueError, OSError):
            pass
    if not out:
        for t in hos.parse_tables(md("registry/routines.md", root)):
            if t and "Cron (local time)" in t[0]:
                for r in t:
                    out.append({
                        "name": re.sub(r"[`*]", "", r.get("Name", "")),
                        "when": re.sub(r"[`*]", "", r.get("Cron (local time)", "")),
                        "model": re.sub(r"[`*]", "", r.get("Model", "")),
                        "mode": "passive" if "passive" in r.get("Mode", "").lower() else "active",
                        "cap": r.get("Cap", ""),
                    })
                break
    return out


def parse_all_projects(root=None):
    """Parse all project groups from projects/PROJECTS.md with lightweight filesystem metadata."""
    root = Path(root or ROOT).resolve()
    desktop = root.parent
    text = md("projects/PROJECTS.md", root)
    out = [{"group": "0. Core OS", "what": "Agent OS (shared brain & Command Centre)", "folder": "agent-os",
            "status": "active", "where": "<your-github>/agent-os", "exists": True,
            "has_claude_md": (root / "CLAUDE.md").is_file(), "has_agents_md": (root / "AGENTS.md").is_file(),
            "live_url": "", "area": "ops"}]
    areas_map = {}
    try:
        areas_map = json.loads(md("registry/project-areas.json", root) or "{}").get("areas", {})
    except ValueError:
        pass

    current_group = "Projects"
    header, rows = None, []

    def flush(group_name, table_rows):
        for r in table_rows:
            folder = r.get("Folder", "").strip()
            what = re.sub(r"\*\*", "", r.get("What", "")).strip()
            if not what or is_off_limits(folder) or is_off_limits(what):
                continue
            where = (r.get("Repo / live") or r.get("Repo") or "").strip()
            p = resolve_project_path(folder, root=root, desktop=desktop)
            exists = bool(p and p.is_dir())
            url_m = re.search(r"(https?://[^\s·)]+|[a-z0-9-]+\.(?:com|dev|app)(?:/[^\s·)]*)?)", where, re.I)
            live_url = ""
            if url_m:
                u = url_m.group(1)
                if "github.com" not in u and not u.endswith(".git"):
                    live_url = u if u.startswith("http") else f"https://{u}"
            area = "other"
            probe = f"{group_name} {folder} {what}".lower()
            for a_name, words in areas_map.items():
                if any(w.lower() in probe for w in words):
                    area = a_name
                    break
            if area == "other":
                if "client" in probe:
                    area = "clients"
                elif "business" in probe:
                    area = "sales"
                elif "career" in probe or "learning" in probe:
                    area = "career"
                else:
                    area = "product"
            out.append({
                "group": group_name,
                "what": what[:110],
                "folder": folder,
                "status": r.get("Status", "").strip() or "—",
                "where": where[:110],
                "exists": exists,
                "has_claude_md": bool(exists and (p / "CLAUDE.md").is_file()),
                "has_agents_md": bool(exists and (p / "AGENTS.md").is_file()),
                "live_url": live_url,
                "area": area,
            })

    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            if header and rows:
                flush(current_group, rows)
            header, rows = None, []
            current_group = s[3:].strip()
        elif s.startswith("|") and s.endswith("|") and re.match(r"^\d+\.", current_group):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if header is None:
                header = cells
            elif all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            else:
                rows.append(dict(zip(header, cells)))
        else:
            if header and rows:
                flush(current_group, rows)
            header, rows = None, []
    if header and rows:
        flush(current_group, rows)
    return out


def read_features(root=None):
    root = Path(root or ROOT)
    p = root / "projects" / "features.json"
    if not p.is_file():
        return []
    try:
        items = json.loads(hos.read(p) or "[]")
        return [x for x in items if isinstance(x, dict) and x.get("stage") != "archived"]
    except ValueError:
        return []


def write_features(items, root=None):
    root = Path(root or ROOT)
    p = root / "projects" / "features.json"
    hos.write(p, json.dumps(items, indent=2, ensure_ascii=False) + "\n")


def token_insights(root=None):
    """Read local SQLite ledger (nateherkai/token-dashboard style) with zero prompt text."""
    root = Path(root or ROOT)
    try:
        tr = hos._tracker()
        con = tr.connect(root, create=False)
    except Exception:
        con = None
    if not con:
        return None
    try:
        row = con.execute(
            "SELECT COUNT(*) AS sessions, COALESCE(SUM(prompts),0) AS prompts, COALESCE(SUM(tool_calls),0) AS tool_calls, "
            "COALESCE(SUM(subagents),0) AS subagents, COALESCE(SUM(in_tok),0) AS in_tok, COALESCE(SUM(out_tok),0) AS out_tok, "
            "COALESCE(SUM(cache_read),0) AS cache_read, COALESCE(SUM(cache_write),0) AS cache_write, "
            "COALESCE(SUM(cold_turns),0) AS cold_turns, COALESCE(SUM(cold_tok),0) AS cold_tok, "
            "COALESCE(SUM(corrections),0) AS corrections, COALESCE(SUM(interrupts),0) AS interrupts, "
            "COALESCE(SUM(compactions),0) AS compactions FROM sessions WHERE agent IN ('claude','codex')"
        ).fetchone()
        totals = dict(row) if row else {}
        denom = (totals.get("cache_read", 0) + totals.get("cache_write", 0) + totals.get("in_tok", 0)) or 0
        totals["cache_hit_pct"] = round(totals["cache_read"] * 100 / denom, 1) if denom else 0.0

        models, tools, skills = {}, {}, {}
        for r in con.execute("SELECT models, tools, skills FROM sessions WHERE agent IN ('claude','codex')"):
            for m, v in json.loads(r["models"] or "{}").items():
                if not m.startswith("<"):
                    models[m] = models.get(m, 0) + int(v or 0)
            for t_name, v in json.loads(r["tools"] or "{}").items():
                tools[t_name] = tools.get(t_name, 0) + int(v or 0)
            for s_name, v in json.loads(r["skills"] or "{}").items():
                skills[s_name] = skills.get(s_name, 0) + int(v or 0)

        top_proj = [
            dict(r) for r in con.execute(
                "SELECT project, area, COUNT(*) AS sessions, ROUND(SUM(active_min),1) AS active_min, "
                "COALESCE(SUM(out_tok),0) AS out_tok, COALESCE(SUM(cold_turns),0) AS cold_turns "
                "FROM sessions WHERE agent IN ('claude','codex') GROUP BY project "
                "ORDER BY out_tok DESC, active_min DESC LIMIT 12"
            ).fetchall()
        ]
        recent = [
            dict(r) for r in con.execute(
                "SELECT agent, project, area, title, start, end, ROUND(active_min,1) AS active_min, "
                "prompts, out_tok, cold_turns, compactions FROM sessions "
                "WHERE agent IN ('claude','codex') ORDER BY end DESC LIMIT 18"
            ).fetchall()
        ]
        last_claude = con.execute(
            "SELECT end, project, title FROM sessions WHERE agent = 'claude' ORDER BY end DESC LIMIT 1"
        ).fetchone()
        cache_state = {"warm": False, "age_min": None, "mins_left": 0, "last_project": ""}
        if last_claude and last_claude["end"]:
            dt_end = tr.to_local(last_claude["end"])
            if dt_end:
                age = max(0, int((_dt.datetime.now().astimezone() - dt_end).total_seconds() // 60))
                cache_state = {
                    "warm": age < 60,
                    "age_min": age,
                    "mins_left": max(0, 60 - age),
                    "last_project": last_claude["project"] or "",
                }
        end = _dt.date.today()
        start = (end - _dt.timedelta(days=13)).isoformat()
        habit_lines = tr.habits(con, start, end.isoformat())
        con.close()
        top_n = lambda d, n=10: dict(sorted(d.items(), key=lambda kv: -kv[1])[:n])
        return {
            "totals": totals,
            "models": top_n(models, 8),
            "top_tools": top_n(tools, 10),
            "top_skills": top_n(skills, 10),
            "top_projects": top_proj,
            "recent_sessions": recent,
            "cache": cache_state,
            "habits": habit_lines,
        }
    except Exception:
        try:
            con.close()
        except Exception:
            pass
        return None


def skills_catalog(root=None):
    root = Path(root or ROOT)
    arms_lookup = {}
    for t in hos.parse_tables(md("skills/README.md", root)):
        for r in t:
            sk = re.sub(r"[`*]", "", r.get("Skill", "")).strip()
            if sk:
                arms_lookup[sk] = {"arms": r.get("ARMS level", ""), "one_line": r.get("One line", ""), "model": r.get("Model", "default")}
    os_skills = []
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for d in sorted(p for p in skills_dir.iterdir() if (p / "SKILL.md").is_file()):
            meta, _ = hos.frontmatter(hos.read(d / "SKILL.md"))
            notes_f = d / "NOTES.md"
            open_n = sum(1 for l in hos.read(notes_f).splitlines() if l.strip().startswith("- [ ]")) if notes_f.is_file() else 0
            info = arms_lookup.get(d.name, {})
            os_skills.append({
                "name": d.name,
                "description": meta.get("description", ""),
                "arms": info.get("arms", "OS"),
                "one_line": info.get("one_line", ""),
                "model": meta.get("model") or info.get("model", "default"),
                "open_notes": open_n,
            })
    lib_dir = root / "library"
    lib_skills = []
    if lib_dir.is_dir():
        for d in sorted(p for p in lib_dir.iterdir() if (p / "SKILL.md").is_file()):
            meta, _ = hos.frontmatter(hos.read(d / "SKILL.md"))
            lib_skills.append({"name": d.name, "description": (meta.get("description") or "")[:180]})
    return {"os_skills": os_skills, "library_skills": lib_skills, "library_count": len(lib_skills)}


def read_bank(root=None):
    root = Path(root or ROOT)
    base = root / "skills" / "bank" / "db"
    out = {}
    for key in ("offers", "links", "hooks", "voice"):
        tables = hos.parse_tables(hos.read(base / f"{key}.md"))
        out[key] = tables[0] if tables else []
    return out


def list_safe_docs(root=None):
    root = Path(root or ROOT).resolve()
    docs = []
    for top in ("AGENTS.md", "README.md", "CHANGELOG.md"):
        if (root / top).is_file():
            docs.append({"path": top, "group": "root"})
    for folder in ("context", "areas", "memory", "registry", "references", "routines", "specs", "audits", "projects"):
        d = root / folder
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            rp = f.relative_to(root).as_posix()
            if not is_off_limits(rp):
                docs.append({"path": rp, "group": folder})
    return docs


def build_constellation(all_projects, catalog, loops_open):
    """Build force-graph nodes & links (AIS-OS 3d-brain + RUBRIC Skill Tree)."""
    nodes, links = [], []
    seen = set()

    def add_node(nid, label, kind, group="", detail=""):
        if nid in seen:
            return
        seen.add(nid)
        nodes.append({"id": nid, "label": label[:32], "kind": kind, "group": group, "detail": detail[:180]})

    add_node("hub:os", "AGENT OS", "hub", "ops", "Canonical map & rules for Claude, Codex, Antigravity & Hermes.")
    areas = ("clients", "sales", "product", "content", "career", "ops")
    for a in areas:
        add_node(f"area:{a}", a.upper(), "area", a, f"Department router areas/{a}.md")
        links.append({"source": "hub:os", "target": f"area:{a}"})

    skill_area = {
        "bank": "sales", "brand-artifacts": "content", "dashboard-brief": "clients",
        "routine-designer": "ops", "routine-audit": "ops", "os-audit": "ops",
        "os-start": "ops", "os-close": "ops", "os-link": "ops", "recall": "ops",
        "calibrate": "ops", "skill-audit": "ops", "vet-install": "ops", "connect-app": "ops",
        "build-delegate": "product", "align": "product", "grill-me": "clients",
        "level-up": "sales", "proof-log": "content", "arms-ingest": "career",
    }
    for sk in catalog.get("os_skills", []):
        sid = f"skill:{sk['name']}"
        ar = skill_area.get(sk["name"], "ops")
        add_node(sid, sk["name"], "skill", ar, sk.get("one_line") or sk.get("description", ""))
        links.append({"source": f"area:{ar}", "target": sid})

    for p in all_projects:
        if not str(p.get("status", "")).lower().startswith("active"):
            continue
        pid = f"proj:{p['folder'] or p['what']}"
        ar = p.get("area") if p.get("area") in areas else "product"
        add_node(pid, p["what"].split("(")[0].strip(), "project", ar, f"{p['folder']} · {p['where']}")
        links.append({"source": f"area:{ar}", "target": pid})

    for r in loops_open[:10]:
        lid = f"loop:{r['ID']}"
        add_node(lid, r["ID"], "loop", "ops", r.get("Item", ""))
        links.append({"source": "area:ops", "target": lid})

    return {"nodes": nodes, "links": links}


def recent_runs(runs_dir=None):
    d = Path(runs_dir or RUNS)
    if not d.is_dir():
        return []
    files = sorted(d.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)[:18]
    out = []
    for f in files:
        txt = hos.read(f)
        m = re.search(r"--- finished in ([0-9.]+)s \(exit (-?\d+)\) ---", txt)
        out.append({
            "name": f.name,
            "size": f.stat().st_size,
            "mtime": _dt.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            "elapsed": m.group(1) + "s" if m else "running/stopped",
            "exit": int(m.group(2)) if m else None,
        })
    return out


# ---------------------------------------------------------------- main state
def state(root=None, home=None):
    root = Path(root or ROOT).resolve()
    home = Path(home or hos.HOME).resolve()

    loops_all = [r for t in hos.parse_tables(md("memory/open-loops.md", root)) for r in t if r.get("ID", "").startswith("OL-")]
    open_loops = [r for r in loops_all if not r.get("Status", "").lower().startswith("done")]
    open_loops.sort(key=lambda r: (0 if r.get("Owner", "").startswith("H") else 1, r.get("ID", "")))

    pr = md("context/priorities.md", root)
    month = re.search(r"## This month.*?\n(.*?)(\n## |\Z)", pr, re.S)
    priorities = [re.sub(r"^\d+\.\s*", "", l).strip() for l in (month.group(1).splitlines() if month else []) if re.match(r"^\d+\.", l.strip())]

    all_projects = parse_all_projects(root)
    active_projects = [
        {"what": p["what"][:90], "folder": p["folder"], "status": p["status"], "where": p["where"]}
        for p in all_projects if p["status"].lower().startswith("active") and p["folder"] != "agent-os"
    ]

    artifacts = []
    for t in hos.parse_tables(md("artifacts/INDEX.md", root)):
        for r in t:
            slug = r.get("Slug", "")
            note = r.get("Note", "")
            m = re.search(r"`([^`]+\.html)`", note)
            link = m.group(1) if m else f"artifacts/{r.get('Date', '')}-{slug}/index.html"
            artifacts.append({**r, "link": "/files/" + link if (root / link).exists() else ""})

    proof = [l[2:] if l.startswith("- ") else l for l in md("memory/proof-log.md", root).splitlines() if re.match(r"^-?\s*\d{4}-\d{2}-\d{2}", l.strip())][-8:]
    recos = []
    try:
        recos = json.loads(md("routines/recos.json", root) or "[]")
    except ValueError:
        pass

    routines = read_routines(root, home)
    notes_open = sum(1 for p in (root / "skills").glob("*/NOTES.md") for l in hos.read(p).splitlines() if l.strip().startswith("- [ ]")) if (root / "skills").is_dir() else 0
    scoreboard_rows = next((t for t in hos.parse_tables(pr) if t and "Outreach sent" in t[0]), [])

    try:
        activity = hos._tracker().state(root)
    except Exception:
        activity = None

    tokens = token_insights(root)
    catalog = skills_catalog(root)
    features = read_features(root)

    # Goal Meter (Clients + Sales vs Ops + Other)
    money_min = ops_min = total_min = 0
    if activity and activity.get("by_area"):
        by_a = activity["by_area"]
        total_min = sum(by_a.values()) or 0
        money_min = by_a.get("clients", 0) + by_a.get("sales", 0)
        ops_min = by_a.get("ops", 0) + by_a.get("other", 0)
    money_pct = round(money_min * 100 / total_min) if total_min else 0
    ops_pct = round(ops_min * 100 / total_min) if total_min else 0

    rh = hos.routine_health() if root == ROOT.resolve() else None
    vh = hos.vault_health() if root == ROOT.resolve() else [("INFO", "")]
    fleet = {t: bool(shutil.which(t)) for t in ("claude", "agy", "codex", "gemini", "hermes", "git", "gh")}

    return {
        "loops": open_loops,
        "loops_all": loops_all,
        "loops_h": sum(1 for r in open_loops if r.get("Owner", "").startswith("H")),
        "priorities": priorities,
        "projects": active_projects[:14],
        "all_projects": all_projects,
        "features": features,
        "stages": list(STAGES),
        "artifacts": artifacts[-12:][::-1],
        "proof": proof[::-1],
        "recos": recos,
        "routines": routines,
        "routines_passive": sum(1 for r in routines if r["mode"] == "passive"),
        "notes_open": notes_open,
        "scoreboard": scoreboard_rows[-1] if scoreboard_rows else {},
        "activity": activity,
        "tokens": tokens,
        "skills_catalog": catalog,
        "bank": read_bank(root),
        "docs_list": list_safe_docs(root),
        "graph": build_constellation(all_projects, catalog, open_loops),
        "ribbon": {
            "cache": (tokens or {}).get("cache") or {"warm": False, "age_min": None, "mins_left": 0, "last_project": ""},
            "goal": {"money_min": money_min, "ops_min": ops_min, "total_min": total_min, "money_pct": money_pct, "ops_pct": ops_pct},
            "hermes": {"level": rh[0], "msg": rh[1]} if rh else {"level": "INFO", "msg": "Hermes not detected"},
            "vault": {"level": vh[0][0], "msg": vh[0][1]} if vh else {"level": "INFO", "msg": ""},
        },
        "fleet": fleet,
        "runs_recent": recent_runs(root / "apps" / "command-centre" / "runs"),
        "actions": {k: {"label": v["label"], "kind": v["kind"]} for k, v in ACTIONS.items()},
        "models": list(MODELS),
        "efforts": list(EFFORTS),
        "claude": fleet["claude"],
        "root": root.as_posix(),
    }


# ---------------------------------------------------------------- git & project inspection
def _git(cwd, *args, timeout=5):
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout, errors="replace")
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)


def is_shared_all_projects_root(proj_path, git_top, desktop=None):
    """Rule 5: `Desktop/workspace/.git` belongs ONLY to `main-site` (one shared parent repo; edit the names to match your layout)."""
    desktop = Path(desktop or DESKTOP).resolve()
    all_proj = (desktop / "workspace").resolve()
    jay_web = (all_proj / "main-site").resolve()
    try:
        gt = Path(git_top).resolve()
        pp = Path(proj_path).resolve()
    except OSError:
        return False
    return gt == all_proj and pp != jay_web and jay_web not in pp.parents


def scan_projects_git(root=None):
    root = Path(root or ROOT).resolve()
    desktop = root.parent
    out = {}
    if not shutil.which("git"):
        return out
    for p in parse_all_projects(root)[:32]:
        folder = p["folder"]
        path = resolve_project_path(folder, root=root, desktop=desktop)
        if not path or not path.is_dir():
            continue
        rc, top, _ = _git(path, "rev-parse", "--show-toplevel", timeout=3)
        if rc != 0 or not top:
            out[folder] = {"git": False}
            continue
        shared_root = is_shared_all_projects_root(path, top, desktop=desktop)
        if shared_root:
            out[folder] = {"git": False, "shared_root_warning": True}
            continue
        _, branch, _ = _git(path, "rev-parse", "--abbrev-ref", "HEAD", timeout=3)
        _, status_txt, _ = _git(path, "status", "--porcelain", timeout=4)
        dirty = len([l for l in status_txt.splitlines() if l.strip()])
        _, wt_txt, _ = _git(path, "worktree", "list", "--porcelain", timeout=3)
        wt_count = sum(1 for l in wt_txt.splitlines() if l.startswith("worktree "))
        _, last_c, _ = _git(path, "log", "-1", "--format=%cr · %s", timeout=3)
        out[folder] = {
            "git": True,
            "branch": branch or "HEAD",
            "dirty": dirty,
            "worktrees": max(1, wt_count),
            "last_commit": last_c[:90],
        }
    return out


def inspect_project(folder, root=None):
    root = Path(root or ROOT).resolve()
    desktop = root.parent
    path = resolve_project_path(folder, root=root, desktop=desktop)
    if not path or not path.is_dir():
        return None, "Project folder not found on this machine (or off-limits)."
    info = {
        "folder": folder,
        "abs_path": path.as_posix(),
        "git": False,
        "shared_root_warning": False,
        "branch": "",
        "status_lines": [],
        "commits": [],
        "worktrees": [],
        "manual_excerpt": "",
        "loops": [],
        "features": [],
    }
    for doc_name in ("CLAUDE.md", "AGENTS.md", "README.md"):
        df = path / doc_name
        if df.is_file() and not is_off_limits(df):
            lines = hos.read(df).splitlines()[:55]
            info["manual_file"] = doc_name
            info["manual_excerpt"] = redact_text("\n".join(lines))
            break

    if shutil.which("git"):
        rc, top, _ = _git(path, "rev-parse", "--show-toplevel")
        if rc == 0 and top:
            if is_shared_all_projects_root(path, top, desktop=desktop):
                info["shared_root_warning"] = True
            else:
                info["git"] = True
                _, info["branch"], _ = _git(path, "rev-parse", "--abbrev-ref", "HEAD")
                _, st_s, _ = _git(path, "status", "--short")
                info["status_lines"] = [l for l in st_s.splitlines()[:25] if not is_off_limits(l)]
                _, log_s, _ = _git(path, "log", "-8", "--format=%h · %cr · %s")
                info["commits"] = log_s.splitlines() if log_s else []
                _, wt_s, _ = _git(path, "worktree", "list")
                info["worktrees"] = wt_s.splitlines() if wt_s else []

    needle = folder.split("/")[-1].strip().lower()
    if needle:
        for t in hos.parse_tables(md("memory/open-loops.md", root)):
            for r in t:
                if needle in (r.get("Item", "") + " " + r.get("From", "")).lower():
                    info["loops"].append(r)
        info["features"] = [f for f in read_features(root) if needle in (f.get("project", "") + " " + f.get("title", "")).lower()]
    return info, None


def create_worktree(folder, slug, root=None):
    """Create `<project>/.worktrees/<slug>` on branch `feat/<slug>`, blocking root `workspace/.git`."""
    root = Path(root or ROOT).resolve()
    desktop = root.parent
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", str(slug or "").lower()).strip("-")[:36]
    if not clean_slug:
        return None, "Provide a short feature slug (letters/numbers)."
    path = resolve_project_path(folder, root=root, desktop=desktop)
    if not path or not path.is_dir():
        return None, "Project folder not found or off-limits."
    if not shutil.which("git"):
        return None, "git is not installed on PATH."
    rc, top, err = _git(path, "rev-parse", "--show-toplevel")
    if rc != 0 or not top:
        return None, f"Folder is not a git repository ({err or 'init git first'})."
    if is_shared_all_projects_root(path, top, desktop=desktop):
        return None, "Blocked by Rule 5: `Desktop/workspace/.git` belongs to the `main-site` project only. Initialize a separate git repo inside this subfolder first."
    wt_dir = path / ".worktrees" / clean_slug
    branch = f"feat/{clean_slug}"
    if wt_dir.exists():
        return {"worktree": wt_dir.as_posix(), "branch": branch, "reused": True}, None
    wt_dir.parent.mkdir(parents=True, exist_ok=True)
    rc, _, err = _git(path, "worktree", "add", "-b", branch, str(wt_dir))
    if rc != 0:
        rc2, _, err2 = _git(path, "worktree", "add", str(wt_dir), branch)
        if rc2 != 0:
            return None, f"git worktree failed: {err2 or err}"
    return {"worktree": wt_dir.as_posix(), "branch": branch, "reused": False}, None


# ---------------------------------------------------------------- two-way file mutations
def mutate_open_loop(body, root=None):
    """Toggle status (`done YYYY-MM-DD` / `open`) or append a new `OL-xx` row in `memory/open-loops.md`."""
    root = Path(root or ROOT).resolve()
    path = root / "memory" / "open-loops.md"
    if not path.is_file():
        return None, "memory/open-loops.md missing"
    with LOCK:
        hos.backup(path)
        lines = hos.read(path).splitlines()
        op = body.get("op", "toggle")
        if op == "add":
            item = re.sub(r"[\r\n|]+", " ", str(body.get("item") or "").strip())[:220]
            owner = str(body.get("owner") or "H").strip()[:8]
            src = re.sub(r"[\r\n|]+", " ", str(body.get("from") or today_iso()).strip())[:40]
            if not item:
                return None, "Loop description is required."
            nums = [int(m.group(1)) for l in lines for m in [re.match(r"^\|\s*OL-(\d+)\s*\|", l)] if m]
            nxt = f"OL-{(max(nums) + 1 if nums else 1):02d}"
            last_row = max((i for i, l in enumerate(lines) if l.strip().startswith("|")), default=len(lines) - 1)
            lines.insert(last_row + 1, f"| {nxt} | {item} | {src} | {owner} | open |")
            hos.write(path, "\n".join(lines) + "\n")
            return {"id": nxt, "status": "open"}, None

        oid = str(body.get("id") or "").strip()
        new_status = str(body.get("status") or "").strip()
        updated = None
        for i, l in enumerate(lines):
            if re.match(rf"^\|\s*{re.escape(oid)}\s*\|", l):
                cells = [c.strip() for c in l.strip().strip("|").split("|")]
                if len(cells) >= 5:
                    cur = cells[4].lower()
                    if not new_status:
                        new_status = "open" if cur.startswith("done") else f"done {today_iso()}"
                    cells[4] = re.sub(r"[\r\n|]+", " ", new_status)[:60]
                    lines[i] = "| " + " | ".join(cells) + " |"
                    updated = {"id": oid, "status": cells[4]}
                    break
        if not updated:
            return None, f"{oid} not found"
        hos.write(path, "\n".join(lines) + "\n")
        return updated, None


def mutate_scoreboard(scores, root=None):
    """Update the last scoreboard row in `context/priorities.md`."""
    root = Path(root or ROOT).resolve()
    path = root / "context" / "priorities.md"
    if not path.is_file():
        return None, "context/priorities.md missing"
    cols = ("Outreach sent", "Calls", "Proposals", "Paid", "Shipped for clients", "Study hours")
    with LOCK:
        hos.backup(path)
        lines = hos.read(path).splitlines()
        hdr_idx = next((i for i, l in enumerate(lines) if "Outreach sent" in l and l.strip().startswith("|")), None)
        if hdr_idx is None:
            return None, "Weekly scoreboard table not found in context/priorities.md"
        row_idx = None
        for j in range(hdr_idx + 2, len(lines)):
            if lines[j].strip().startswith("|"):
                row_idx = j
            else:
                break
        week_label = str(scores.get("Week") or today_iso())[:20]
        vals = [re.sub(r"[\r\n|]+", "", str(scores.get(c, ""))).strip()[:24] for c in cols]
        row_str = "| " + " | ".join([week_label] + vals) + " |"
        if row_idx is not None:
            cells = [c.strip() for c in lines[row_idx].strip().strip("|").split("|")]
            if cells and cells[0] and "Week" not in scores:
                week_label = cells[0]
                row_str = "| " + " | ".join([week_label] + vals) + " |"
            lines[row_idx] = row_str
        else:
            lines.insert(hdr_idx + 2, row_str)
        hos.write(path, "\n".join(lines) + "\n")
        return {"Week": week_label, **dict(zip(cols, vals))}, None


def append_proof(body, root=None):
    """Append `YYYY-MM-DD · project · BUILT ... · LEARNED ... · NEXT ...` to `memory/proof-log.md`."""
    root = Path(root or ROOT).resolve()
    proj = re.sub(r"[\r\n]+", " ", str(body.get("project") or "agent-os").strip())[:40]
    built = re.sub(r"[\r\n]+", " ", str(body.get("built") or "").strip())[:200]
    learned = re.sub(r"[\r\n]+", " ", str(body.get("learned") or "—").strip())[:180]
    nxt = re.sub(r"[\r\n]+", " ", str(body.get("next") or "—").strip())[:180]
    if not built:
        return None, "Write what you BUILT before logging."
    line = f"{today_iso()} · {proj} · BUILT {built} · LEARNED {learned} · NEXT {nxt}"
    path = root / "memory" / "proof-log.md"
    with LOCK:
        old = hos.read(path)
        hos.write(path, (old.rstrip("\n") + "\n" if old else "# Proof log\n") + line + "\n")
    return {"line": line}, None


def park_skill_note(body, root=None):
    """Park a `calibrate` note (`- [ ] YYYY-MM-DD — ...`) in `skills/<skill>/NOTES.md`."""
    root = Path(root or ROOT).resolve()
    skill_name = re.sub(r"[^a-z0-9-]+", "", str(body.get("skill") or "").lower())
    note = re.sub(r"[\r\n]+", " ", str(body.get("note") or "").strip())[:240]
    if not skill_name or not note:
        return None, "Pick an OS skill and write a short feedback note."
    sdir = root / "skills" / skill_name
    if not (sdir / "SKILL.md").is_file():
        return None, f"Unknown OS skill: {skill_name}"
    nf = sdir / "NOTES.md"
    entry = f"- [ ] {today_iso()} — {note}"
    with LOCK:
        old = hos.read(nf)
        head = f"# Parked notes for `{skill_name}`\n" if not old.strip() else old.rstrip("\n") + "\n"
        hos.write(nf, head + entry + "\n")
    return {"skill": skill_name, "entry": entry}, None


def mutate_feature(body, root=None):
    """Create, update, move stage, or archive a feature card in `projects/features.json`."""
    root = Path(root or ROOT).resolve()
    with LOCK:
        p = root / "projects" / "features.json"
        try:
            items = json.loads(hos.read(p) or "[]")
        except ValueError:
            items = []
        op = body.get("op", "upsert")
        fid = str(body.get("id") or "").strip()
        if op == "archive":
            for it in items:
                if it.get("id") == fid:
                    it["stage"] = "archived"
                    it["updated"] = today_iso()
                    write_features(items, root)
                    return {"id": fid, "stage": "archived"}, None
            return None, "Feature card not found."

        if op == "move":
            stage = str(body.get("stage") or "").strip()
            if stage not in STAGES:
                return None, "Invalid stage."
            for it in items:
                if it.get("id") == fid:
                    it["stage"] = stage
                    it["updated"] = today_iso()
                    write_features(items, root)
                    return it, None
            return None, "Feature card not found."

        title = str(body.get("title") or "").strip()[:140]
        if not title:
            return None, "Feature title is required."
        stage = str(body.get("stage") or "backlog").strip()
        if stage not in STAGES:
            stage = "backlog"
        card = {
            "id": fid or ("feat-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:24] + "-" + secrets.token_hex(2)),
            "title": title,
            "project": str(body.get("project") or "agent-os").strip()[:90],
            "area": str(body.get("area") or "product").strip()[:24],
            "stage": stage,
            "priority": str(body.get("priority") or "medium").strip()[:16],
            "agent": str(body.get("agent") or "claude").strip()[:20],
            "model": str(body.get("model") or "sonnet").strip()[:20],
            "effort": str(body.get("effort") or "medium").strip()[:16],
            "branch": str(body.get("branch") or "").strip()[:80],
            "worktree": str(body.get("worktree") or "").strip()[:200],
            "done_when": str(body.get("done_when") or "Tests, build and smoke check verified.").strip()[:240],
            "notes": str(body.get("notes") or "").strip()[:300],
            "updated": today_iso(),
        }
        replaced = False
        for idx, it in enumerate(items):
            if it.get("id") == card["id"]:
                card["last_job"] = it.get("last_job", "")
                items[idx] = card
                replaced = True
                break
        if not replaced:
            items.insert(0, card)
        write_features(items, root)
        return card, None


def add_bank_entry(body, root=None):
    """Append a confirmed hook or link to `skills/bank/db/{hooks,links}.md`."""
    root = Path(root or ROOT).resolve()
    kind = str(body.get("kind") or "").strip()
    clean = lambda s, n=140: re.sub(r"[\r\n|]+", " ", str(s or "").strip())[:n]
    if kind == "hook":
        path = root / "skills" / "bank" / "db" / "hooks.md"
        text = clean(body.get("text"), 180)
        channel = clean(body.get("channel") or "LinkedIn", 30)
        result = clean(body.get("result") or "confirmed", 50)
        why = clean(body.get("why") or "—", 100)
        if not text:
            return None, "Hook text is required."
        row = f"| {today_iso()} | {text} | {channel} | {result} | {why} |"
    elif kind == "link":
        path = root / "skills" / "bank" / "db" / "links.md"
        what = clean(body.get("what"), 80)
        url = clean(body.get("url"), 160)
        notes = clean(body.get("notes"), 100)
        if not what or not url:
            return None, "Both label and URL are required."
        row = f"| {what} | {url} | {notes} |"
    else:
        return None, "Unsupported bank table."
    with LOCK:
        hos.backup(path)
        old = hos.read(path).rstrip("\n")
        hos.write(path, old + "\n" + row + "\n")
    return {"row": row}, None


# ---------------------------------------------------------------- headless runner
def run_job(job_id, cmd, cwd=None, feature_id=None, root=None):
    root = Path(root or ROOT).resolve()
    runs_dir = root / "apps" / "command-centre" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    log = runs_dir / f"{job_id}.log"
    JOBS[job_id]["status"] = "running"
    t0 = time.time()
    work_cwd = str(cwd or root)
    try:
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(f"# cwd: {work_cwd}\n$ " + " ".join(cmd) + "\n\n")
            fh.flush()
            p = subprocess.run(cmd, cwd=work_cwd, stdout=fh, stderr=subprocess.STDOUT, text=True, timeout=1800,
                               encoding="utf-8", errors="replace")
            elapsed = round(time.time() - t0, 1)
            if feature_id and shutil.which("git"):
                rc, diff_stat, _ = _git(work_cwd, "status", "--short")
                if rc == 0 and diff_stat:
                    fh.write("\n--- working tree changes (human review required before commit) ---\n" + diff_stat + "\n")
            fh.write(f"\n--- finished in {elapsed}s (exit {p.returncode}) ---\n")
        JOBS[job_id]["status"] = "done" if p.returncode == 0 else f"exit {p.returncode}"
        if feature_id:
            # Minions human-in-the-loop rule: finished agent runs move to `review`, NEVER `done`.
            with LOCK:
                fp = root / "projects" / "features.json"
                try:
                    items = json.loads(hos.read(fp) or "[]")
                    for it in items:
                        if it.get("id") == feature_id:
                            it["last_job"] = job_id
                            if p.returncode == 0 and it.get("stage") in ("backlog", "scoped", "in_progress"):
                                it["stage"] = "review"
                            it["updated"] = today_iso()
                    write_features(items, root)
                except ValueError:
                    pass
    except subprocess.TimeoutExpired:
        JOBS[job_id]["status"] = "timeout (30 min)"
    except OSError as e:
        JOBS[job_id]["status"] = f"error: {e}"


def start(action, extra=None, model="default", effort="medium", root=None):
    root = Path(root or ROOT).resolve()
    a = ACTIONS[action]
    model = model if model in MODELS else "default"
    effort = effort if effort in EFFORTS else "medium"
    if a["kind"] == "local":
        cmd = [sys.executable, str(root / "scripts" / "os.py")] + a["args"]
    else:
        exe = shutil.which("claude")
        if not exe:
            return None, "claude CLI not found on PATH"
        prompt = a["prompt"] + (f" Cards picked by the owner: {extra}." if extra else "")
        cmd = [exe, "-p", prompt, "--allowedTools", ALLOWED_OS_TOOLS, "--effort", effort]
        if model != "default":
            cmd += ["--model", model]
    job_id = time.strftime("%Y%m%d-%H%M%S") + "-" + action
    JOBS[job_id] = {"action": action, "status": "queued", "started": time.strftime("%H:%M:%S"),
                    "model": model, "effort": effort}
    threading.Thread(target=run_job, args=(job_id, cmd, root, None, root), daemon=True).start()
    return job_id, None


def start_feature_job(feature_id, mode="spec", root=None):
    """Run a scoped `spec` (read-only) or `draft` (workspace edit, no git push/deploy) job on a feature card."""
    root = Path(root or ROOT).resolve()
    desktop = root.parent
    cards = read_features(root)
    card = next((c for c in cards if c.get("id") == feature_id), None)
    if not card:
        return None, "Feature card not found."
    wt = card.get("worktree", "").strip()
    target_dir = Path(wt).resolve() if wt else resolve_project_path(card.get("project", ""), root=root, desktop=desktop)
    if not target_dir or not target_dir.is_dir() or is_off_limits(target_dir):
        return None, f"Project folder '{card.get('project')}' does not exist locally or is off-limits."

    exe = shutil.which("claude")
    if not exe:
        return None, "claude CLI not found on PATH — use 'Copy Prompt' on the card to run in Antigravity or Claude app."

    model = card.get("model") if card.get("model") in MODELS else "default"
    effort = card.get("effort") if card.get("effort") in EFFORTS else "medium"
    rules_prefix = (
        f"Read {root.as_posix()}/AGENTS.md and this project's CLAUDE.md/AGENTS.md first. "
        "Non-negotiable: NEVER commit, push, deploy, send, spend, or touch off-limits folders. No patient data. Never invent facts. "
    )
    if mode == "draft":
        tools = ALLOWED_PROJECT_DRAFT_TOOLS
        task_prompt = (
            rules_prefix
            + f"Feature: {card['title']}. Done when: {card.get('done_when', '')}. Notes: {card.get('notes', '')}. "
            "Implement a clean local draft in this workspace, run available local lint/tests/typecheck, and summarize what changed and how to verify for the owner's review."
        )
        mutate_feature({"op": "move", "id": feature_id, "stage": "in_progress"}, root=root)
    else:
        tools = ALLOWED_PROJECT_READ_TOOLS
        task_prompt = (
            rules_prefix
            + f"Inspect this project and produce a concise 1-page implementation plan for Feature: '{card['title']}' "
            f"(Done when: {card.get('done_when', '')}). List exact files to touch, risks, verification commands, and approval gates. Modify no files."
        )

    cmd = [exe, "-p", task_prompt, "--allowedTools", tools, "--effort", effort]
    if model != "default":
        cmd += ["--model", model]
    job_id = time.strftime("%Y%m%d-%H%M%S") + f"-{mode}-" + re.sub(r"[^a-z0-9-]+", "", feature_id.lower())[:20]
    JOBS[job_id] = {"action": f"{mode}:{card['title'][:36]}", "status": "queued", "started": time.strftime("%H:%M:%S"),
                    "model": model, "effort": effort, "feature_id": feature_id}
    threading.Thread(target=run_job, args=(job_id, cmd, target_dir, feature_id if mode == "draft" else None, root), daemon=True).start()
    return job_id, None


def open_local_project(folder, target="finder", root=None):
    root = Path(root or ROOT).resolve()
    path = resolve_project_path(folder, root=root, desktop=root.parent)
    if not path or not path.is_dir():
        return None, "Folder not found or off-limits."
    target = str(target or "finder").lower()
    try:
        if target == "finder":
            cmd = ["open", str(path)] if sys.platform == "darwin" else (["explorer", str(path)] if os.name == "nt" else ["xdg-open", str(path)])
        elif target == "terminal":
            cmd = ["open", "-a", "Terminal", str(path)] if sys.platform == "darwin" else None
        elif target in ("agy", "cursor", "code"):
            exe = shutil.which(target)
            if not exe:
                return None, f"'{target}' CLI is not on PATH."
            cmd = [exe, str(path)]
        else:
            return None, "Unsupported open target."
        if not cmd:
            return None, "Action not supported on this OS."
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"opened": path.as_posix(), "with": target}, None
    except OSError as e:
        return None, str(e)


# ---------------------------------------------------------------- HTTP server
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def ok_host(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else (json.dumps(body) if ctype == "application/json" else body).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if "text" in ctype or "json" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if not self.ok_host():
            return self.send(403, {"error": "bad host"})
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/":
            html = (HERE / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
            return self.send(200, html, "text/html")
        if u.path == "/ui-kit.css":
            css = HERE.parent / "ui-kit.css"
            return self.send(200, css.read_text(encoding="utf-8") if css.is_file() else "", "text/css")
        if u.path == "/api/state":
            return self.send(200, state())
        if u.path == "/api/projects/git":
            return self.send(200, scan_projects_git())
        if u.path == "/api/project":
            folder = (qs.get("folder") or [""])[0]
            info, err = inspect_project(folder)
            return self.send(200 if info else 404, info if info else {"error": err})
        if u.path == "/api/doc":
            rel_p = (qs.get("path") or [""])[0]
            target = safe_os_doc(rel_p)
            if not target:
                return self.send(403, {"error": "Document unavailable or off-limits."})
            return self.send(200, {"path": target.relative_to(ROOT.resolve()).as_posix(), "content": redact_text(hos.read(target))})
        if u.path == "/api/recall":
            q = (qs.get("q") or [""])[0].strip()
            if not q:
                return self.send(200, {"os": [], "vault": []})
            inc_vault = (qs.get("vault") or ["1"])[0] != "0"
            words = q.split()
            os_hits = [{"score": s, "path": p, "line": i, "text": redact_text(t)[:180]} for s, p, i, t in hos.search(words, 12) if not is_off_limits(p)]
            v_hits = [{"score": s, "path": p, "line": i, "text": redact_text(t)[:180]} for s, p, i, t in (hos.search_vault(words, 6) if inc_vault else []) if not is_off_limits(p)]
            return self.send(200, {"os": os_hits, "vault": v_hits})
        if u.path.startswith("/api/job/"):
            jid = u.path.rsplit("/", 1)[-1]
            if jid not in JOBS:
                return self.send(404, {"error": "no job"})
            log = RUNS / f"{jid}.log"
            return self.send(200, {**JOBS[jid], "log": redact_text(hos.read(log)[-25000:])})
        if u.path == "/api/run-log":
            name = Path((qs.get("name") or [""])[0]).name
            log = (RUNS / name).resolve()
            if not name.endswith(".log") or RUNS.resolve() not in log.parents or not log.is_file():
                return self.send(404, {"error": "log not found"})
            return self.send(200, {"name": name, "log": redact_text(hos.read(log)[-30000:])})
        if u.path.startswith("/files/"):
            target = (ROOT / unquote(u.path[len("/files/"):])).resolve()
            allowed = [(ROOT / "artifacts").resolve(), (ROOT / "brand").resolve()]
            if not any(a == target or a in target.parents for a in allowed) or not target.is_file() or is_off_limits(target):
                return self.send(404, {"error": "not found"})
            ctype = {".html": "text/html", ".png": "image/png", ".jpg": "image/jpeg", ".pdf": "application/pdf",
                     ".svg": "image/svg+xml", ".css": "text/css"}.get(target.suffix.lower(), "application/octet-stream")
            return self.send(200, target.read_bytes(), ctype)
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.ok_host() or self.headers.get("X-Token") != TOKEN:
            return self.send(403, {"error": "forbidden"})
        path = urlparse(self.path).path
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 25000)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "bad json"})

        if path == "/api/run":
            action = body.get("action")
            model = str(body.get("model", "default"))
            effort = str(body.get("effort", "medium"))
            if action == "build-recos":
                ids = [str(i) for i in body.get("ids", []) if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(i))][:5]
                if not ids:
                    return self.send(400, {"error": "pick at least one card"})
                ACTIONS.setdefault(
                    "build-recos",
                    {
                        "label": "Build picked routines",
                        "kind": "claude",
                        "prompt": "Use the routine-designer skill for the cards in routines/recos.json listed below. Write each routine prompt to the routines folder and run the hand test, then STOP before scheduling anything and show the results.",
                    },
                )
                job, err = start("build-recos", ", ".join(ids), model=model, effort=effort)
            elif action in ACTIONS:
                job, err = start(action, model=model, effort=effort)
            else:
                return self.send(400, {"error": "unknown action"})
            return self.send(200 if job else 500, {"job": job, "error": err})

        if path == "/api/feature":
            res, err = mutate_feature(body)
            return self.send(200 if res else 400, {"feature": res, "error": err})

        if path == "/api/feature/run":
            fid = str(body.get("id") or "")
            mode = str(body.get("mode") or "spec")
            if mode not in ("spec", "draft"):
                return self.send(400, {"error": "mode must be spec or draft"})
            job, err = start_feature_job(fid, mode=mode)
            return self.send(200 if job else 400, {"job": job, "error": err})

        if path == "/api/worktree":
            res, err = create_worktree(body.get("folder"), body.get("slug"))
            return self.send(200 if res else 400, {"result": res, "error": err})

        if path == "/api/open-project":
            res, err = open_local_project(body.get("folder"), body.get("target", "finder"))
            return self.send(200 if res else 400, {"result": res, "error": err})

        if path == "/api/loop":
            res, err = mutate_open_loop(body)
            return self.send(200 if res else 400, {"loop": res, "error": err})

        if path == "/api/scoreboard":
            res, err = mutate_scoreboard(body)
            return self.send(200 if res else 400, {"scoreboard": res, "error": err})

        if path == "/api/proof":
            res, err = append_proof(body)
            return self.send(200 if res else 400, {"proof": res, "error": err})

        if path == "/api/skill-note":
            res, err = park_skill_note(body)
            return self.send(200 if res else 400, {"note": res, "error": err})

        if path == "/api/store":
            txt = str(body.get("text") or "").strip()[:240]
            target_f = str(body.get("file") or "memory/lessons.md").strip()
            section = str(body.get("section") or "").strip() or None
            if target_f not in ("memory/lessons.md", "memory/decisions.md"):
                return self.send(400, {"error": "Store target must be memory/lessons.md or memory/decisions.md"})
            if not txt:
                return self.send(400, {"error": "Memory text is required"})
            ns = type("A", (), {"text": txt, "file": target_f, "section": section, "top": target_f == "memory/decisions.md"})
            with LOCK:
                rc = hos.cmd_store(ns)
            return self.send(200 if rc == 0 else 400, {"stored": rc == 0, "file": target_f})

        if path == "/api/bank":
            res, err = add_bank_entry(body)
            return self.send(200 if res else 400, {"bank": res, "error": err})

        return self.send(404, {"error": "not found"})


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Command Centre v2 on {url}  (Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

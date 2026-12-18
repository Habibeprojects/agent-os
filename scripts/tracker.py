"""Agent OS activity ledger: what the owner and his agents did, read from the logs the agents already write.

Nothing here records the screen, the keyboard or the text of a prompt. It reads session logs that
Claude Code, Codex, Hermes and Antigravity keep on this machine anyway, plus git history, and stores
numbers and titles in one local SQLite file (ledger/ledger.db, gitignored). The ledger is a cache:
delete it and `python scripts/os.py track` rebuilds it from the logs.

Standard library only. Used by scripts/os.py (track, brief, doctor) and the Command Centre.
"""
import datetime as _dt
import json
import re
import sqlite3
import subprocess
from pathlib import Path

GAP_MIN = 5      # a pause longer than this does not count as active time
COLD_MIN = 60    # prompt-cache lifetime: the first turn after a longer pause re-reads the context at full price
LONG_PROMPTS = 25  # a session with more of the owner's prompts than this is "long" (one task per session rule)
OFF_LIMITS = ("do-not-touch", "private-credentials")
TIMED_AGENTS = ("claude", "codex")   # the owner is in the loop and the log has event times. Hermes runs on its own;
#                                     Antigravity stores conversations in a binary format, so only a count is kept.

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  agent TEXT, session_id TEXT, project TEXT, area TEXT, cwd TEXT, title TEXT,
  start TEXT, end TEXT, active_min REAL, prompts INT, turns INT, tool_calls INT, subagents INT,
  compactions INT, interrupts INT, corrections INT, cold_turns INT, cold_tok INT,
  in_tok INT, out_tok INT, cache_read INT, cache_write INT,
  models TEXT, tools TEXT, skills TEXT, entrypoint TEXT, perm_mode TEXT, effort TEXT, branch TEXT,
  error TEXT, src TEXT, sig TEXT, PRIMARY KEY (agent, session_id));
CREATE TABLE IF NOT EXISTS activity (
  agent TEXT, session_id TEXT, day TEXT, active_min REAL, prompts INT, out_tok INT, first TEXT, last TEXT,
  PRIMARY KEY (agent, session_id, day));
CREATE TABLE IF NOT EXISTS commits (
  repo TEXT, hash TEXT, ts TEXT, day TEXT, subject TEXT, PRIMARY KEY (repo, hash));
CREATE TABLE IF NOT EXISTS app_time (
  day TEXT, app TEXT, category TEXT, minutes REAL, switches INT, PRIMARY KEY (day, app));
CREATE TABLE IF NOT EXISTS app_titles (
  day TEXT, app TEXT, title TEXT, minutes REAL, PRIMARY KEY (day, app, title));
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""
SCHEMA_VERSION = 3   # the ledger is a cache: a new version drops the tables and the next collect rebuilds them
COLS = ("agent session_id project area cwd title start end active_min prompts turns tool_calls subagents "
        "compactions interrupts corrections cold_turns cold_tok in_tok out_tok cache_read cache_write "
        "models tools skills entrypoint perm_mode effort branch error src sig").split()

CORRECTION = re.compile(r"^\s*(no[\s,.!]|not |nope|wrong|that'?s (not|wrong)|i (already )?told you|you forgot|again[\s,.!]|stop[\s,.!]|why did you|don'?t )", re.I)
LINE_TYPE = re.compile(r'\{"type":"([a-z-]+)"')
KEEP_TYPES = ("user", "assistant", "system", "custom-title")
HEAD_TS = re.compile(r'"timestamp":\s*"([^"]+)"')
HEAD_TYPE = re.compile(r'"type":\s*"([a-z_]+)"')


# ---------------------------------------------------------------- small helpers
def db_path(root):
    return Path(root) / "ledger" / "ledger.db"


def connect(root, create=True):
    p = db_path(root)
    if not p.exists() and not create:
        return None
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(p))
    con.row_factory = sqlite3.Row
    if con.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        con.executescript("DROP TABLE IF EXISTS sessions; DROP TABLE IF EXISTS activity; DROP TABLE IF EXISTS commits; "
                          "DROP TABLE IF EXISTS app_time; DROP TABLE IF EXISTS app_titles; "
                          f"DROP TABLE IF EXISTS meta; PRAGMA user_version = {SCHEMA_VERSION};")
    con.executescript(SCHEMA)
    return con


def to_local(ts):
    """ISO time (with Z or an offset) or epoch seconds -> local datetime, or None."""
    try:
        if isinstance(ts, (int, float)):
            return _dt.datetime.fromtimestamp(ts).astimezone()
        d = _dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=_dt.timezone.utc)
        return d.astimezone()
    except (ValueError, TypeError, OSError, OverflowError):
        return None


def off_limits(path):
    low = str(path or "").lower()
    return any(x in low for x in OFF_LIMITS)


def project_of(cwd, fallback="unknown"):
    p = str(cwd or "").replace("\\", "/")
    if not p:
        return fallback
    if "scratch-workspaces" in p:
        return "scratch"
    p = re.sub(r"/\.claude/worktrees/[^/]+.*$", "", p)
    return p.rstrip("/").split("/")[-1] or fallback


def load_areas(root):
    try:
        return json.loads((Path(root) / "registry" / "project-areas.json").read_text(encoding="utf-8")).get("areas", {})
    except (OSError, ValueError):
        return {}


def area_of(cwd, areas):
    low = str(cwd or "").lower().replace("\\", "/")
    for area, words in areas.items():
        if any(w.lower() in low for w in words):
            return area
    return "other"


def _day(ts):
    return _dt.datetime.fromtimestamp(ts).date().isoformat()


def spread(stamps):
    """Sorted epoch seconds -> {day: {mins, first, last, prompts, out}}. A gap between two events
    counts as active time only when it is GAP_MIN or shorter."""
    days = {}
    for i, b in enumerate(stamps):
        d = days.setdefault(_day(b), dict(mins=0.0, first=b, last=b, prompts=0, out=0))
        d["first"], d["last"] = min(d["first"], b), max(d["last"], b)
        gap = b - stamps[i - 1] if i else 0
        if 0 < gap <= GAP_MIN * 60:
            d["mins"] += gap / 60
    return days


def total_min(days):
    return round(sum(d["mins"] for d in days.values()), 1)


def fmt_min(m):
    m = int(round(m or 0))
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def fmt_tok(n):
    n = int(n or 0)
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


# ---------------------------------------------------------------- Claude Code
def _claude_lines(path):
    """Parsed transcript lines that matter. A line that begins with a bookkeeping type (request
    blobs, file snapshots, queue operations) is skipped unparsed: those lines are most of the bytes."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = LINE_TYPE.match(line)
                if m and m.group(1) not in KEEP_TYPES:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    yield d
    except OSError:
        return


def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def parse_claude(path, sub=False):
    """One Claude Code transcript -> numbers. Prompt text is read to count, never returned."""
    s = dict(cwd="", title="", branch="", entrypoint="", effort="", perm=set(), stamps=[], prompts=0, prompt_stamps=[],
             interrupts=0, corrections=0, compactions=0, cold_turns=0, cold_tok=0, usage={}, model_of={},
             tools={}, skills={}, tool_ids=set(), out_at={})
    last, cold_next = None, False
    for d in _claude_lines(path):
        t = d.get("type")
        if t == "custom-title":
            s["title"] = str(d.get("customTitle") or "")[:80]
            continue
        for k, key in (("cwd", "cwd"), ("gitBranch", "branch"), ("entrypoint", "entrypoint"), ("effort", "effort")):
            if d.get(k) and (key != "cwd" or not s["cwd"]):
                s[key] = str(d[k])
        if d.get("permissionMode"):
            s["perm"].add(str(d["permissionMode"]))
        if d.get("attributionSkill"):
            k = str(d["attributionSkill"])
            s["skills"][k] = s["skills"].get(k, 0) + 1
        when = to_local(d.get("timestamp"))
        ts = when.timestamp() if when else None
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        if t == "user":
            text = _text_of(msg.get("content"))
            if "[Request interrupted by user" in text:
                s["interrupts"] += 1
            if d.get("isCompactSummary"):
                s["compactions"] += 1
            origin = d.get("origin") if isinstance(d.get("origin"), dict) else {}
            human = isinstance(msg.get("content"), str) and not d.get("isMeta") and not d.get("isSidechain") \
                and origin.get("kind", "human") == "human" and not text.lstrip().startswith("<")
            if human and not sub:
                if ts and last and ts - last > COLD_MIN * 60:
                    cold_next = True           # the owner came back after the prompt cache expired
                s["prompts"] += 1
                if ts:
                    s["prompt_stamps"].append(ts)
                if CORRECTION.match(text):
                    s["corrections"] += 1
        elif t == "assistant":
            mid = msg.get("id") or d.get("uuid")
            u = msg.get("usage") if isinstance(msg.get("usage"), dict) else None
            if u and mid:
                if cold_next and mid not in s["usage"]:
                    cold_next = False
                    s["cold_turns"] += 1
                    s["cold_tok"] += int(u.get("cache_creation_input_tokens") or 0) + int(u.get("input_tokens") or 0)
                s["usage"][mid] = u            # the same message is logged once per block: keep one copy
                if ts:
                    s["out_at"][mid] = (ts, int(u.get("output_tokens") or 0))
                s["model_of"][mid] = str(msg.get("model") or "unknown")
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("id") not in s["tool_ids"]:
                    s["tool_ids"].add(b.get("id"))
                    name = str(b.get("name") or "?")
                    s["tools"][name] = s["tools"].get(name, 0) + 1
                    if name == "Skill" and isinstance(b.get("input"), dict) and b["input"].get("skill"):
                        k = str(b["input"]["skill"])
                        s["skills"][k] = s["skills"].get(k, 0) + 1
        elif t == "system" and d.get("subtype") == "compact_boundary":
            s["compactions"] += 1
        else:
            continue
        if ts:
            s["stamps"].append(ts)
            last = ts
    return s


def claude_sessions(home):
    base = Path(home) / ".claude" / "projects"
    if not base.is_dir():
        return
    for proj in sorted(p for p in base.iterdir() if p.is_dir()):
        for f in sorted(proj.glob("*.jsonl")):
            subs = sorted((f.with_suffix("") / "subagents").glob("agent-*.jsonl"))
            try:
                st = f.stat()
                sig = f"{st.st_mtime:.0f}:{st.st_size}:{sum(x.stat().st_size for x in subs)}"
            except OSError:
                continue
            yield "claude", f.stem, f, sig, (proj.name, subs)


def build_claude(sid, path, sig, extra, areas):
    slug, subs = extra
    s = parse_claude(path)
    if not s["stamps"]:
        return None
    usage, model_of, tools, out_at = dict(s["usage"]), dict(s["model_of"]), dict(s["tools"]), dict(s["out_at"])
    for sp in subs:                                    # subagent work is paid by the same session
        x = parse_claude(sp, sub=True)
        usage.update(x["usage"])
        model_of.update(x["model_of"])
        out_at.update(x["out_at"])
        for k, v in x["tools"].items():
            tools[k] = tools.get(k, 0) + v
    cwd = s["cwd"] or "/" + slug.strip("-").replace("-", "/")
    if off_limits(cwd):
        return None
    models = {}
    tot = dict(i=0, o=0, r=0, w=0)
    for mid, u in usage.items():
        o = int(u.get("output_tokens") or 0)
        models[model_of.get(mid, "unknown")] = models.get(model_of.get(mid, "unknown"), 0) + o
        tot["i"] += int(u.get("input_tokens") or 0)
        tot["o"] += o
        tot["r"] += int(u.get("cache_read_input_tokens") or 0)
        tot["w"] += int(u.get("cache_creation_input_tokens") or 0)
    stamps = sorted(s["stamps"])
    days = spread(stamps)
    for ts in s["prompt_stamps"]:
        if _day(ts) in days:
            days[_day(ts)]["prompts"] += 1
    for ts, out in out_at.values():
        if _day(ts) in days:
            days[_day(ts)]["out"] += out
    perm = "bypassPermissions" if "bypassPermissions" in s["perm"] else ",".join(sorted(s["perm"]))
    row = dict(agent="claude", session_id=sid, project=project_of(cwd), area=area_of(cwd, areas), cwd=cwd, title=s["title"],
               start=to_local(stamps[0]).isoformat(timespec="seconds"), end=to_local(stamps[-1]).isoformat(timespec="seconds"),
               active_min=total_min(days), prompts=s["prompts"], turns=len(usage), tool_calls=sum(tools.values()),
               subagents=len(subs), compactions=s["compactions"], interrupts=s["interrupts"], corrections=s["corrections"],
               cold_turns=s["cold_turns"], cold_tok=s["cold_tok"], in_tok=tot["i"], out_tok=tot["o"], cache_read=tot["r"],
               cache_write=tot["w"], models=json.dumps(models), tools=json.dumps(dict(sorted(tools.items(), key=lambda kv: -kv[1])[:12])),
               skills=json.dumps(s["skills"]), entrypoint=s["entrypoint"], perm_mode=perm, effort=s["effort"], branch=s["branch"],
               error="", src=str(path), sig=sig)
    return row, days


# ---------------------------------------------------------------- Codex
def codex_sessions(home):
    base = Path(home) / ".codex" / "sessions"
    if not base.is_dir():
        return
    for f in sorted(base.rglob("rollout-*.jsonl")):
        try:
            st = f.stat()
        except OSError:
            continue
        if st.st_size:
            yield "codex", f.stem, f, f"{st.st_mtime:.0f}:{st.st_size}", None


def build_codex(sid, path, sig, extra, areas):
    """Codex rollout files can be hundreds of MB, so only the lines that carry numbers are parsed."""
    cwd, models, usage, prompts, stamps = "", {}, {}, 0, []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                head = line[:400]
                m = HEAD_TS.search(head)
                when = to_local(m.group(1)) if m else None
                if when:
                    stamps.append(when.timestamp())
                kinds = HEAD_TYPE.findall(head)
                if not kinds or not (kinds[0] in ("session_meta", "turn_context") or "token_count" in kinds or "task_started" in kinds):
                    continue
                if "task_started" in kinds:
                    prompts += 1
                    continue
                try:
                    p = json.loads(line).get("payload") or {}
                except ValueError:
                    continue
                if kinds[0] == "session_meta":
                    cwd = str(p.get("cwd") or cwd)
                elif kinds[0] == "turn_context":
                    cwd = cwd or str(p.get("cwd") or "")
                    if p.get("model"):
                        models[str(p["model"])] = models.get(str(p["model"]), 0) + 1
                elif isinstance(p.get("info"), dict) and isinstance(p["info"].get("total_token_usage"), dict):
                    usage = p["info"]["total_token_usage"]
    except OSError:
        return None
    if not stamps or off_limits(cwd):
        return None
    stamps.sort()
    days = spread(stamps)
    cached = int(usage.get("cached_input_tokens") or 0)
    row = dict(agent="codex", session_id=sid, project=project_of(cwd), area=area_of(cwd, areas), cwd=cwd, title="",
               start=to_local(stamps[0]).isoformat(timespec="seconds"), end=to_local(stamps[-1]).isoformat(timespec="seconds"),
               active_min=total_min(days), prompts=prompts, turns=sum(models.values()), tool_calls=0, subagents=0,
               compactions=0, interrupts=0, corrections=0, cold_turns=0, cold_tok=0,
               in_tok=max(int(usage.get("input_tokens") or 0) - cached, 0), out_tok=int(usage.get("output_tokens") or 0),
               cache_read=cached, cache_write=0, models=json.dumps(models), tools="{}", skills="{}", entrypoint="codex",
               perm_mode="", effort="", branch="", error="", src=str(path), sig=sig)
    return row, days


# ---------------------------------------------------------------- Hermes routines and Antigravity
def hermes_runs(home, areas):
    """One row per routine run, from Hermes's own usage log. These run without the owner."""
    cron = Path(home) / ".hermes" / "cron"
    names = {}
    try:
        data = json.loads((cron / "jobs.json").read_text(encoding="utf-8"))
        for j in (data.get("jobs", []) if isinstance(data, dict) else data):
            names[str(j.get("id"))] = str(j.get("name") or j.get("id"))
    except (OSError, ValueError, AttributeError):
        pass
    try:
        lines = (cron / "usage_audit.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        end = to_local(r.get("ts"))
        if not end or not r.get("fire_id"):
            continue
        mins = (r.get("duration_ms") or 0) / 60000
        start = end - _dt.timedelta(minutes=mins)
        row = dict(agent="hermes", session_id=str(r["fire_id"]), project="hermes-routines", area="routines", cwd="",
                   title=names.get(str(r.get("job_id")), str(r.get("job_id")))[:80], start=start.isoformat(timespec="seconds"),
                   end=end.isoformat(timespec="seconds"), active_min=round(mins, 1), prompts=0, turns=1, tool_calls=0, subagents=0,
                   compactions=0, interrupts=0, corrections=0, cold_turns=0, cold_tok=0, in_tok=int(r.get("prompt_tokens") or 0),
                   out_tok=int(r.get("completion_tokens") or 0), cache_read=0, cache_write=0,
                   models=json.dumps({str(r.get("model") or "default"): int(r.get("completion_tokens") or 0)}), tools="{}", skills="{}",
                   entrypoint="cron", perm_mode="", effort="", branch="", error=str(r.get("error") or "")[:120], src="usage_audit.jsonl",
                   sig="1")
        yield row, {end.date().isoformat(): dict(mins=round(mins, 1), first=start.timestamp(), last=end.timestamp(), prompts=0,
                                                 out=int(r.get("completion_tokens") or 0))}


def antigravity_sessions(home):
    """Antigravity keeps one folder per conversation in a binary format: only its dates are read."""
    base = Path(home) / ".gemini" / "antigravity" / "brain"
    if not base.is_dir():
        return
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        try:
            st = d.stat()
            files = [x.stat().st_mtime for x in d.iterdir()]
        except OSError:
            continue
        start = to_local(getattr(st, "st_birthtime", st.st_mtime))
        end = to_local(max(files + [st.st_mtime]))
        row = dict(agent="antigravity", session_id=d.name, project="antigravity", area="other", cwd="", title="",
                   start=start.isoformat(timespec="seconds"), end=end.isoformat(timespec="seconds"), active_min=0, prompts=0, turns=0,
                   tool_calls=0, subagents=0, compactions=0, interrupts=0, corrections=0, cold_turns=0, cold_tok=0, in_tok=0, out_tok=0,
                   cache_read=0, cache_write=0, models="{}", tools="{}", skills="{}", entrypoint="antigravity", perm_mode="", effort="",
                   branch="", error="", src=str(d), sig=f"{st.st_mtime:.0f}:{len(files)}")
        yield row, {end.date().isoformat(): dict(mins=0.0, first=end.timestamp(), last=end.timestamp(), prompts=0, out=0)}


# ---------------------------------------------------------------- git
def collect_commits(con, days=30):
    """Commits in the repos where sessions ran. Read-only: git log."""
    since = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
    seen, n = set(), 0
    for (cwd,) in con.execute("SELECT DISTINCT cwd FROM sessions WHERE cwd != '' AND end >= ?", (since,)).fetchall():
        repo = re.sub(r"/\.claude/worktrees/[^/]+.*$", "", cwd)
        if repo in seen or off_limits(repo) or not Path(repo, ".git").exists():
            continue
        seen.add(repo)
        try:
            out = subprocess.run(["git", "-C", repo, "log", f"--since={since}", "--no-merges", "--format=%H|%aI|%s"],
                                 capture_output=True, text=True, timeout=15).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        for line in out.splitlines():
            h, _, rest = line.partition("|")
            ts, _, subj = rest.partition("|")
            when = to_local(ts)
            if when:
                con.execute("INSERT OR REPLACE INTO commits VALUES (?,?,?,?,?)",
                            (project_of(repo), h, when.isoformat(timespec="seconds"), when.date().isoformat(), subj[:80]))
                n += 1
    return n


# ---------------------------------------------------------------- Mac apps (spans written by scripts/watcher.py)
def load_categories(root):
    try:
        return json.loads((Path(root) / "registry" / "mac-tracking.json").read_text(encoding="utf-8")).get("categories", {})
    except (OSError, ValueError):
        return {}


def category_of(app, cats):
    low = str(app).lower()
    for cat, names in cats.items():
        if any(low == n.lower() or low.startswith(n.lower() + " ") for n in names):
            return cat
    return "other"


def collect_apps(con, root):
    """Add up the watcher's spans per day and app. Every day file is re-read: they are small."""
    folder = Path(root) / "ledger" / "mac"
    if not folder.is_dir():
        return 0
    cats = load_categories(root)
    apps, titles = {}, {}
    files = sorted(folder.glob("*.jsonl"))
    for f in files:
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                sp = json.loads(line)
                a, b, app = float(sp["start"]), float(sp["end"]), str(sp["app"])
            except (ValueError, KeyError, TypeError):
                continue
            first = True
            while a < b:                                   # a span that crosses midnight is split by day
                day = _dt.datetime.fromtimestamp(a)
                nxt = min(b, (day.replace(hour=0, minute=0, second=0, microsecond=0) + _dt.timedelta(days=1)).timestamp())
                key = (day.date().isoformat(), app)
                rec = apps.setdefault(key, [0.0, 0])
                rec[0] += (nxt - a) / 60
                rec[1] += 1 if first else 0
                title = str(sp.get("title") or "")[:120]
                if title:
                    titles[key + (title,)] = titles.get(key + (title,), 0.0) + (nxt - a) / 60
                a, first = nxt, False
    con.execute("DELETE FROM app_time")
    con.execute("DELETE FROM app_titles")
    con.executemany("INSERT INTO app_time VALUES (?,?,?,?,?)",
                    [(d, app, category_of(app, cats), round(m, 2), n) for (d, app), (m, n) in apps.items()])
    con.executemany("INSERT INTO app_titles VALUES (?,?,?,?)", [(d, app, t, round(m, 2)) for (d, app, t), m in titles.items()])
    return len(files)


def mac_summary(con, start, end):
    rows = con.execute("SELECT app, category, SUM(minutes) AS m, SUM(switches) AS n FROM app_time WHERE day BETWEEN ? AND ? "
                       "GROUP BY app ORDER BY m DESC", (start, end)).fetchall()
    by_cat = {}
    for r in rows:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + r["m"]
    return dict(total=sum(r["m"] for r in rows), switches=sum(r["n"] for r in rows), by_app={r["app"]: r["m"] for r in rows}, by_category=by_cat)


def mac_lines(con, start, end, n=8):
    """Report lines about the whole Mac, or [] when the watcher has recorded nothing in the period."""
    m = mac_summary(con, start, end)
    if not m["total"]:
        return []
    hours = max(m["total"] / 60, 0.1)
    out = [f"On the Mac (every app, idle time left out): {fmt_min(m['total'])} · {m['switches']} app switches ({m['switches'] / hours:.0f} per hour)",
           "By kind: " + _share(m["by_category"], m["total"], 7), "Top apps: " + _share(m["by_app"], m["total"], n)]
    top = con.execute("SELECT app, title, SUM(minutes) AS m FROM app_titles WHERE day BETWEEN ? AND ? GROUP BY app, title ORDER BY m DESC LIMIT 5",
                      (start, end)).fetchall()
    if top:
        out.append("Top windows: " + " · ".join(f"{r['app']}: {r['title'][:50]} {fmt_min(r['m'])}" for r in top))
    return out


# ---------------------------------------------------------------- collect
def _save(con, row, act):
    con.execute(f"INSERT OR REPLACE INTO sessions ({','.join(COLS)}) VALUES ({','.join('?' * len(COLS))})", [row[c] for c in COLS])
    con.execute("DELETE FROM activity WHERE agent=? AND session_id=?", (row["agent"], row["session_id"]))
    for day, d in act.items():
        con.execute("INSERT OR REPLACE INTO activity VALUES (?,?,?,?,?,?,?,?)",
                    (row["agent"], row["session_id"], day, round(d["mins"], 1), d["prompts"], d["out"],
                     to_local(d["first"]).isoformat(timespec="seconds"), to_local(d["last"]).isoformat(timespec="seconds")))


def collect(root, home, full=False, commits=True):
    """Read every agent's logs into the ledger. Unchanged files are skipped, so a second run is fast."""
    con = connect(root)
    areas = load_areas(root)
    known = {} if full else {(r["agent"], r["session_id"]): r["sig"] for r in con.execute("SELECT agent, session_id, sig FROM sessions")}
    stats = dict(read=0, skipped=0, claude=0, codex=0, hermes=0, antigravity=0)
    for lister, builder in ((claude_sessions, build_claude), (codex_sessions, build_codex)):
        for agent, sid, path, sig, extra in lister(home) or ():
            if known.get((agent, sid)) == sig:
                stats["skipped"] += 1
                continue
            built = builder(sid, path, sig, extra, areas)
            if built:
                _save(con, *built)
                stats["read"] += 1
                stats[agent] += 1
    for row, act in hermes_runs(home, areas) or ():
        if (row["agent"], row["session_id"]) not in known:
            _save(con, row, act)
            stats["hermes"] += 1
    for row, act in antigravity_sessions(home) or ():
        if known.get((row["agent"], row["session_id"])) != row["sig"]:
            _save(con, row, act)
            stats["antigravity"] += 1
    if commits:
        stats["commits"] = collect_commits(con)
    stats["mac_days"] = collect_apps(con, root)
    con.execute("INSERT OR REPLACE INTO meta VALUES ('collected', ?)", (_dt.datetime.now().isoformat(timespec="seconds"),))
    con.commit()
    con.close()
    return stats


# ---------------------------------------------------------------- reports
def _range(con, start, end):
    """Per-session activity between two days (inclusive), joined with the session facts."""
    return con.execute(
        "SELECT a.day, a.active_min AS mins, a.prompts AS day_prompts, a.out_tok AS day_out, a.first AS day_first, a.last AS day_last, "
        "s.* FROM activity a JOIN sessions s ON s.agent = a.agent AND s.session_id = a.session_id "
        "WHERE a.day BETWEEN ? AND ? ORDER BY a.first", (start, end)).fetchall()


def summary(con, start, end):
    rows = _range(con, start, end)
    mine = [r for r in rows if r["agent"] in TIMED_AGENTS]
    out = dict(start=start, end=end, active=sum(r["mins"] for r in mine), sessions=len({(r["agent"], r["session_id"]) for r in mine}),
               prompts=sum(r["day_prompts"] for r in mine), by_area={}, by_project={}, by_agent={}, by_day={}, routines=0, routine_errors=0,
               out_tok=sum(r["day_out"] or 0 for r in mine), antigravity=sum(1 for r in rows if r["agent"] == "antigravity"))
    for r in mine:
        for key, name in (("by_area", r["area"]), ("by_project", r["project"]), ("by_agent", r["agent"]), ("by_day", r["day"])):
            out[key][name] = out[key].get(name, 0) + r["mins"]
    for r in rows:
        if r["agent"] == "hermes":
            out["routines"] += 1
            out["routine_errors"] += 1 if r["error"] else 0
    out["commits"] = con.execute("SELECT COUNT(*) FROM commits WHERE day BETWEEN ? AND ?", (start, end)).fetchone()[0]
    return out


def _share(d, total, n=5):
    items = sorted(d.items(), key=lambda kv: -kv[1])[:n]
    return " · ".join(f"{k} {fmt_min(v)} ({v * 100 / total:.0f}%)" for k, v in items if v > 0) if total else "nothing recorded"


def one_line(root, day=None):
    """Short line for the daily brief. Reads the ledger only; None when there is no ledger yet."""
    con = connect(root, create=False)
    if not con:
        return None
    day = day or (_dt.date.today() - _dt.timedelta(days=1)).isoformat()
    s = summary(con, day, day)
    con.close()
    if not s["sessions"]:
        return f"Activity {day}: no agent sessions recorded"
    return f"Activity {day}: {fmt_min(s['active'])} in {s['sessions']} session{'s' if s['sessions'] != 1 else ''} · " + _share(s["by_area"], s["active"], 3)


def day_report(root, day):
    con = connect(root, create=False)
    if not con:
        return "No ledger yet. Run: python scripts/os.py track"
    s = summary(con, day, day)
    out = [f"Activity · {day}", f"You with agents: {fmt_min(s['active'])} active in {s['sessions']} sessions, {s['prompts']} prompts, {s['commits']} commits",
           "By area: " + _share(s["by_area"], s["active"])] + mac_lines(con, day, day) + ["", "Timeline (local time):"]
    for r in _range(con, day, day):
        if r["agent"] == "antigravity":
            continue
        label = r["title"] or r["project"]
        tok = f" · {fmt_tok(r['day_out'])} out" if r["day_out"] else ""
        flag = " · ERROR" if r["error"] else ""
        out.append(f"  {r['day_first'][11:16]}–{r['day_last'][11:16]}  {r['agent']:<7} {r['project'][:24]:<24} {fmt_min(r['mins']):>7}  {label[:46]}{tok}{flag}")
    for c in con.execute("SELECT * FROM commits WHERE day = ? ORDER BY ts", (day,)).fetchall():
        out.append(f"  {c['ts'][11:16]}        commit  {c['repo'][:24]:<24}          {c['subject'][:60]}")
    if s["antigravity"]:
        out.append(f"  Antigravity: {s['antigravity']} conversation folders changed this day (its log format is not readable, so no times)")
    con.close()
    return "\n".join(out)


def habits(con, start, end):
    """Findings about how the agents were used. Counts are from the logs; the advice is a rule of thumb."""
    ids = {(r["agent"], r["session_id"]) for r in _range(con, start, end) if r["agent"] == "claude"}
    sess = [r for r in con.execute("SELECT * FROM sessions WHERE agent = 'claude'").fetchall() if (r["agent"], r["session_id"]) in ids]
    out = []
    if not sess:
        return ["No Claude sessions in this period."]
    s = summary(con, start, end)
    if s["active"]:
        ops = s["by_area"].get("ops", 0) * 100 / s["active"]
        money = (s["by_area"].get("sales", 0) + s["by_area"].get("clients", 0)) * 100 / s["active"]
        out.append(f"Time split: {ops:.0f}% on the OS and tooling, {money:.0f}% on clients and sales."
                   + (" Your priorities file says revenue first." if ops > money else ""))
    cold, cold_tok = sum(r["cold_turns"] for r in sess), sum(r["cold_tok"] for r in sess)
    if cold:
        out.append(f"Cold cache: {cold} times you continued a chat after a {COLD_MIN}+ minute pause; those turns re-read {fmt_tok(cold_tok)} tokens at full price. Start a fresh session after a break (os-start).")
    long_ = sorted((r for r in sess if r["prompts"] > LONG_PROMPTS or r["compactions"]), key=lambda r: -r["prompts"])
    if long_:
        names = "; ".join(f"{(r['title'] or r['project'])[:40]} ({r['prompts']} prompts, {r['compactions']} compactions)" for r in long_[:3])
        out.append(f"Long sessions: {len(long_)} went past {LONG_PROMPTS} prompts or were compacted: {names}. One task per session; /clear on a new topic.")
    models = {}
    for r in sess:
        for m, n in json.loads(r["models"] or "{}").items():
            if not m.startswith("<"):
                models[m] = models.get(m, 0) + n
    tot = sum(models.values())
    if tot:
        top = sorted(models.items(), key=lambda kv: -kv[1])
        out.append("Models by output tokens: " + ", ".join(f"{m} {n * 100 / tot:.0f}%" for m, n in top[:4]) + ".")
        heavy = sum(n for m, n in models.items() if re.search(r"fable|mythos|opus", m)) * 100 / tot
        if heavy > 70:
            out.append(f"{heavy:.0f}% of output came from the top-tier models. Your model table says Sonnet for normal builds and Haiku for fixed steps.")
    read_, write, inp = (sum(r[k] for r in sess) for k in ("cache_read", "cache_write", "in_tok"))
    if read_ + write + inp:
        out.append(f"Cache: {read_ * 100 / (read_ + write + inp):.0f}% of input tokens were cheap cache reads ({fmt_tok(read_)} read, {fmt_tok(write)} written, {fmt_tok(inp)} uncached).")
    corr, intr = sum(r["corrections"] for r in sess), sum(r["interrupts"] for r in sess)
    if corr or intr:
        out.append(f"Corrections: about {corr} prompt(s) began like a correction (an estimate from the first words) and you interrupted Claude {intr} time(s). Twice on the same thing means run calibrate.")
    byp = [r for r in sess if r["perm_mode"] == "bypassPermissions"]
    if byp:
        out.append(f"Permissions: {len(byp)} of {len(sess)} sessions ran in bypass-permissions mode. Your own rule says never.")
    tools = {}
    for r in sess:
        for k, v in json.loads(r["tools"] or "{}").items():
            tools[k] = tools.get(k, 0) + v
    if tools:
        out.append("Most used tools: " + ", ".join(f"{k} {v}" for k, v in sorted(tools.items(), key=lambda kv: -kv[1])[:6]) + f". Subagents started: {sum(r['subagents'] for r in sess)}.")
    skills = {}
    for r in sess:
        for k in json.loads(r["skills"] or "{}"):
            skills[k] = skills.get(k, 0) + 1
    if skills:
        out.append("Skills used (number of sessions): " + ", ".join(f"{k} {v}" for k, v in sorted(skills.items(), key=lambda kv: -kv[1])[:8]) + ".")
    return out


def week_report(root, end_day=None, days=7):
    con = connect(root, create=False)
    if not con:
        return "No ledger yet. Run: python scripts/os.py track"
    end = _dt.date.fromisoformat(end_day) if end_day else _dt.date.today()
    start = end - _dt.timedelta(days=days - 1)
    a, b = start.isoformat(), end.isoformat()
    s = summary(con, a, b)
    out = [f"# Activity report · {a} to {b}", "",
           "_Agent numbers come from the agents' own logs: active time counts gaps of 5 minutes or less between events. Mac numbers come from the watcher: the app in front, sampled every few seconds, idle time left out. Antigravity's own session times are not readable._", "",
           f"- **You with agents:** {fmt_min(s['active'])} active · {s['sessions']} sessions · {s['prompts']} prompts · {s['commits']} commits",
           f"- **By area:** {_share(s['by_area'], s['active'], 7)}",
           f"- **By project:** {_share(s['by_project'], s['active'], 6)}",
           f"- **By agent:** {_share(s['by_agent'], s['active'])}",
           f"- **Routines (Hermes):** {s['routines']} runs, {s['routine_errors']} with an error", "", "## Per day"]
    for i in range(days):
        d = (start + _dt.timedelta(days=i)).isoformat()
        out.append(f"- {d}: {fmt_min(s['by_day'].get(d, 0))}")
    mac = mac_lines(con, a, b, 10)
    if mac:
        out += ["", "## On the Mac"] + [f"- {l}" for l in mac]
        m = mac_summary(con, a, b)
        talk = m["by_category"].get("messages", 0)
        if m["total"] and talk * 100 / m["total"] >= 15:
            out.append(f"- Messaging apps took {talk * 100 / m['total']:.0f}% of screen time ({fmt_min(talk)}).")
    out += ["", "## How you used Claude"] + [f"- {h}" for h in habits(con, a, b)]
    collected = con.execute("SELECT value FROM meta WHERE key = 'collected'").fetchone()
    out += ["", f"_Ledger last collected: {collected[0] if collected else 'never'}._"]
    con.close()
    return "\n".join(out)


def state(root, days=7):
    """Numbers for the Command Centre. Reads the ledger only."""
    con = connect(root, create=False)
    if not con:
        return None
    today = _dt.date.today()
    week = summary(con, (today - _dt.timedelta(days=days - 1)).isoformat(), today.isoformat())
    day = summary(con, today.isoformat(), today.isoformat())
    collected = con.execute("SELECT value FROM meta WHERE key = 'collected'").fetchone()
    mac_day = mac_summary(con, today.isoformat(), today.isoformat())
    mac_week = mac_summary(con, (today - _dt.timedelta(days=days - 1)).isoformat(), today.isoformat())
    con.close()
    rnd = lambda d: {k: round(v) for k, v in sorted(d.items(), key=lambda kv: -kv[1])}
    return dict(today_min=round(day["active"]), today_sessions=day["sessions"], week_min=round(week["active"]), week_sessions=week["sessions"],
                week_commits=week["commits"], by_area=rnd(week["by_area"]), by_project=rnd(week["by_project"]), by_day=rnd(week["by_day"]),
                collected=collected[0] if collected else None,
                mac_today_min=round(mac_day["total"]), mac_today_switches=mac_day["switches"], mac_week_min=round(mac_week["total"]),
                mac_by_app=dict(list(rnd(mac_week["by_app"]).items())[:8]), mac_by_category=rnd(mac_week["by_category"]))

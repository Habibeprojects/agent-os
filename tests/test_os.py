"""Self-tests for scripts/os.py and the guard hook. Standard library only.
Run: python scripts/os.py test   (or: python -m unittest discover tests)"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agent_os", REPO / "scripts" / "os.py")
hos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hos)
GUARD = REPO / "scripts" / "hooks" / "os_guard.py"


def skill(root, name, body, desc=None, evals=True):
    d = Path(root) / name
    d.mkdir(parents=True)
    desc = desc or f"Does {name} things for tests. Use when testing."
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n{body}\n", encoding="utf-8")
    if evals:
        (d / "evals").mkdir()
        (d / "evals" / "prompts.md").write_text("1. a\n2. b\n3. c\n", encoding="utf-8")
    return d


class TempRoot(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self._root, self._home = hos.ROOT, hos.HOME

    def tearDown(self):
        hos.ROOT, hos.HOME = self._root, self._home
        shutil.rmtree(self.tmp, ignore_errors=True)


class Validate(TempRoot):
    def test_os_skills_all_pass(self):
        res = [hos.lint_skill(d) for d in hos.os_skill_dirs()]
        fails = [(r["skill"], i["msg"]) for r in res for i in r["issues"]]
        self.assertEqual(fails, [], fails)

    def test_catches_bad_skill(self):
        d = skill(self.tmp, "bad", "Think step by step.\n" + "x\n" * 520, desc="Use this to deploy <things>")
        msgs = {(i["level"], i["rule"]) for i in hos.lint_skill(d)["issues"]}
        self.assertIn(("FAIL", 13), msgs)  # reasoning echo
        self.assertIn(("FAIL", 1), msgs)   # > 500 lines
        self.assertIn(("FAIL", 5), msgs)   # angle brackets

    def test_name_must_match_kebab(self):
        d = skill(self.tmp, "ok-name", "hello")
        (d / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: Does x. Use when y.\n---\nhi\n", encoding="utf-8")
        self.assertTrue(any(i["level"] == "FAIL" for i in hos.lint_skill(d)["issues"]))


class Split(TempRoot):
    def test_split_keeps_all_content(self):
        sections = "\n".join(f"## Part {n}\n" + "\n".join(f"line {n}.{k}" for k in range(80)) for n in range(8))
        d = skill(self.tmp, "long", "# Long\nIntro text.\n" + sections)
        before = (d / "SKILL.md").read_text(encoding="utf-8")
        msg = hos.split_skill(d, backup=self.tmp / "bak")
        self.assertTrue(msg.startswith("split"), msg)
        after = (d / "SKILL.md").read_text(encoding="utf-8") + "".join(p.read_text(encoding="utf-8") for p in sorted((d / "reference").glob("*.md")))
        for n in range(8):
            for k in (0, 79):
                self.assertIn(f"line {n}.{k}", after)
        self.assertTrue((self.tmp / "bak" / "long" / "SKILL.md").read_text(encoding="utf-8") == before)
        self.assertLess(len((d / "SKILL.md").read_text(encoding="utf-8").splitlines()), 200)
        self.assertTrue(hos.split_skill(d).startswith("skip"))  # idempotent

    def test_code_fence_headings_ignored(self):
        body = "# T\n" + "\n".join(f"## S{n}\n```\n# not a heading\n```\n" + "y\n" * 90 for n in range(7))
        d = skill(self.tmp, "fenced", body)
        hos.split_skill(d)
        self.assertFalse(any("not-a-heading" in p.name for p in (d / "reference").glob("*.md")))


class RecallStore(TempRoot):
    def setUp(self):
        super().setUp()
        hos.ROOT = self.tmp
        (self.tmp / "memory").mkdir()
        (self.tmp / "memory" / "INDEX.md").write_text("# INDEX\n- Vercel deploy notes → memory/lessons.md\n", encoding="utf-8")
        (self.tmp / "memory" / "lessons.md").write_text("# Lessons\n## Git\n- old\n## Web\n- x\n", encoding="utf-8")
        (self.tmp / "memory" / "decisions.md").write_text("# Decisions\nFormat\n\n- 2026-01-01 — old\n", encoding="utf-8")

    def test_recall_finds_index_first(self):
        hits = hos.search(["vercel"])
        self.assertEqual(hits[0][1], "memory/INDEX.md")

    def test_store_section_and_index(self):
        a = type("A", (), {"text": "Contabo VPS runs n8n", "file": "memory/lessons.md", "section": "Git", "top": False})
        self.assertEqual(hos.cmd_store(a), 0)
        lines = (self.tmp / "memory" / "lessons.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(lines.index("- Contabo VPS runs n8n"), lines.index("## Web"))
        self.assertIn("Contabo VPS runs n8n → memory/lessons.md", (self.tmp / "memory" / "INDEX.md").read_text(encoding="utf-8"))

    def test_store_decisions_newest_first(self):
        a = type("A", (), {"text": "2026-11-17 — new", "file": "memory/decisions.md", "section": None, "top": False})
        hos.cmd_store(a)
        lines = (self.tmp / "memory" / "decisions.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(lines.index("- 2026-11-17 — new"), lines.index("- 2026-01-01 — old"))

    def test_store_refuses_outside_root(self):
        a = type("A", (), {"text": "x", "file": "../evil.md", "section": None, "top": False})
        self.assertEqual(hos.cmd_store(a), 1)


class Install(TempRoot):
    def test_pointer_block_idempotent_and_backed_up(self):
        hos.HOME = self.tmp
        f = self.tmp / ".claude" / "CLAUDE.md"
        f.parent.mkdir()
        f.write_text("# mine\n", encoding="utf-8")
        self.assertEqual(hos.put_block(f), "updated")
        self.assertEqual(hos.put_block(f), "unchanged")
        txt = f.read_text(encoding="utf-8")
        self.assertEqual(txt.count(hos.MARK_START), 1)
        self.assertTrue(txt.startswith("# mine"))
        self.assertTrue(list(f.parent.glob("CLAUDE.md.bak-*")))

    def test_settings_merge_keeps_user_keys(self):
        hos.HOME = self.tmp
        st = self.tmp / ".claude" / "settings.json"
        st.parent.mkdir()
        st.write_text(json.dumps({"model": "opus", "permissions": {"allow": ["Bash(npm:*)"]}}), encoding="utf-8")
        a = type("A", (), {"apply": True})
        hos.cmd_settings(a)
        cfg = json.loads(st.read_text(encoding="utf-8"))
        self.assertEqual(cfg["model"], "opus")
        self.assertIn("Bash(npm:*)", cfg["permissions"]["allow"])
        self.assertIn("Bash(git push:*)", cfg["permissions"]["ask"])
        self.assertEqual(cfg["cleanupPeriodDays"], 365)
        hos.cmd_settings(a)  # second run adds nothing twice
        cfg2 = json.loads(st.read_text(encoding="utf-8"))
        self.assertEqual(cfg2["permissions"]["deny"], cfg["permissions"]["deny"])
        self.assertEqual(len(cfg2["hooks"]["PreToolUse"]), 1)


class Secrets(TempRoot):
    def test_patterns(self):
        hit = lambda s: any(p.search(s) for _, p in hos.SECRET_PATTERNS)
        self.assertTrue(hit("key = sk-ant-" + "a" * 30))
        self.assertTrue(hit("ghp_" + "A" * 36))
        self.assertTrue(hit("-----BEGIN OPENSSH PRIVATE KEY-----"))
        self.assertFalse(hit("Use the OPENROUTER_API_KEY env var"))

    def test_repo_is_clean(self):
        self.assertEqual(hos.scan_secrets(), [])


class Guard(unittest.TestCase):
    def run_guard(self, payload):
        p = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload), capture_output=True, text=True)
        return p.returncode

    def test_blocks_ai_coauthor(self):
        self.assertEqual(self.run_guard({"tool_name": "Bash", "tool_input": {"command": 'git commit -m "x" -m "Co-Authored-By: Claude <a@b>"'}, "cwd": "/x"}), 2)

    def test_blocks_root_git_add(self):
        self.assertEqual(self.run_guard({"tool_name": "PowerShell", "tool_input": {"command": "git add -A"}, "cwd": "C:\\Users\\you\\Desktop\\workspace"}), 2)

    def test_blocks_off_limits_path(self):
        self.assertEqual(self.run_guard({"tool_name": "Read", "tool_input": {"file_path": "C:\\Users\\you\\Desktop\\do-not-touch\\a.py"}}), 2)

    def test_allows_normal_and_text_mentions(self):
        self.assertEqual(self.run_guard({"tool_name": "Bash", "tool_input": {"command": "npm run build"}, "cwd": "/x"}), 0)
        self.assertEqual(self.run_guard({"tool_name": "Edit", "tool_input": {"file_path": "/x/AGENTS.md", "new_string": "never touch do-not-touch"}}), 0)

    def test_bad_input_never_breaks_session(self):
        p = subprocess.run([sys.executable, str(GUARD)], input="garbage", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)


class Brief(unittest.TestCase):
    def test_brief_is_short(self):
        b = hos.build_brief()
        self.assertTrue(b.startswith("Agent OS brief"))
        self.assertLessEqual(len(b.splitlines()), 14)


class RoutineHealth(TempRoot):
    def test_scheduler_heartbeat_age(self):
        import os as _os
        import time
        hos.HOME = self.tmp
        self.assertIsNone(hos.routine_health())            # Hermes not installed
        cron = self.tmp / ".hermes" / "cron"
        cron.mkdir(parents=True)
        self.assertEqual(hos.routine_health()[0], "WARN")  # installed, never ticked
        hb = cron / "ticker_heartbeat"
        hb.write_text("1", encoding="utf-8")
        self.assertEqual(hos.routine_health()[0], "PASS")  # ticking now
        old = time.time() - 3 * 86400
        _os.utime(hb, (old, old))
        lvl, msg = hos.routine_health()
        self.assertEqual(lvl, "WARN")
        self.assertIn("3 days", msg)


class Vault(TempRoot):
    def make_vault(self, declared=None):
        v = self.tmp / "Documents" / "Obsidian Vault"
        (v / "90 System").mkdir(parents=True)
        (v / "90 System" / "CANONICAL-VAULT.md").write_text(
            f"---\nvault-path: {declared or v.as_posix()}\n---\n# Canonical vault\n", encoding="utf-8")
        (v / "30 Resources").mkdir()
        (v / "30 Resources" / "Door-to-Door Sales Playbook.md").write_text("# Door-to-Door Sales Playbook\nKnock, pitch, book.\n", encoding="utf-8")
        (v / "30 Resources" / "Other.md").write_text("# Other\nA line about sales.\n", encoding="utf-8")
        (v / "graphify-out").mkdir()
        (v / "graphify-out" / "REPORT.md").write_text("# sales playbook report\n", encoding="utf-8")
        (v / ".obsidian").mkdir()
        (v / ".obsidian" / "x.md").write_text("# sales playbook\n", encoding="utf-8")
        return v

    def test_no_vault_is_quiet(self):
        hos.HOME = self.tmp
        self.assertIsNone(hos.vault_root())
        self.assertEqual(hos.search_vault("sales playbook"), [])
        self.assertEqual(hos.vault_health()[0][0], "INFO")

    def test_search_finds_by_title_and_skips_generated(self):
        hos.HOME = self.tmp
        self.make_vault()
        hits = hos.search_vault("sales playbook")
        self.assertEqual(hits[0][1], "30 Resources/Door-to-Door Sales Playbook.md")
        paths = [h[1] for h in hits]
        self.assertEqual(len(paths), len(set(paths)))               # one hit per note
        self.assertFalse(any("graphify-out" in p or ".obsidian" in p for p in paths))

    def test_health_flags_wrong_path_and_stale_graph(self):
        import os as _os
        import time
        hos.HOME = self.tmp
        v = self.make_vault(declared="C:\\Users\\you\\Documents\\Obsidian Vault")
        self.assertEqual(hos.vault_health()[0][0], "WARN")           # declared path is the old PC
        (v / "90 System" / "CANONICAL-VAULT.md").write_text(f"---\nvault-path: {v.as_posix()}\n---\n", encoding="utf-8")
        g = v / "graphify-out" / "graph.json"
        g.write_text("{}", encoding="utf-8")
        old = time.time() - 30 * 86400
        _os.utime(g, (old, old))
        res = hos.vault_health(max_changed=1)
        self.assertEqual(res[0][0], "PASS")
        self.assertEqual(res[1][0], "WARN")
        self.assertIn("30 days old", res[1][1])


class Tracker(TempRoot):
    """Activity ledger: synthetic agent logs in a fake home, ledger in a fake OS root."""
    SECRET = "zebra-password-prompt-text"

    def claude_log(self, cwd, name="abc"):
        import datetime as dt
        t0 = dt.datetime(2026, 11, 10, 16, 0, 0, tzinfo=dt.timezone.utc)
        iso = lambda sec: (t0 + dt.timedelta(seconds=sec)).isoformat().replace("+00:00", "Z")
        usr = lambda sec, text: {"type": "user", "timestamp": iso(sec), "cwd": cwd, "gitBranch": "main", "permissionMode": "default",
                                 "origin": {"kind": "human"}, "message": {"role": "user", "content": text}}
        ast = lambda sec, mid, out, write=0, tool=None: {
            "type": "assistant", "timestamp": iso(sec), "cwd": cwd,
            "message": {"id": mid, "model": "claude-sonnet-5-5", "role": "assistant",
                        "usage": {"input_tokens": 5, "output_tokens": out, "cache_read_input_tokens": 100, "cache_creation_input_tokens": write},
                        "content": [{"type": "tool_use", "id": "t-" + mid, "name": tool, "input": {}}] if tool else [{"type": "text", "text": "ok"}]}}
        lines = [{"type": "custom-title", "customTitle": "Fix the booking form", "sessionId": name},
                 {"type": "api-request-blob", "blob": self.SECRET * 3},
                 usr(0, f"please fix it {self.SECRET}"),
                 ast(60, "m1", 40, tool="Bash"), ast(61, "m1", 40, tool="Bash"),      # same message logged twice
                 usr(120, "ok next"), ast(180, "m2", 10),
                 usr(3 * 3600, "no, that is wrong"), ast(3 * 3600 + 30, "m3", 20, write=1000)]
        d = self.tmp / ".claude" / "projects" / "-tmp-proj"
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{name}.jsonl"
        f.write_text("\n".join(json.dumps(x, separators=(",", ":")) for x in lines) + "\n", encoding="utf-8")
        sub = d / name / "subagents"
        sub.mkdir(parents=True)
        (sub / "agent-a1.jsonl").write_text(json.dumps(ast(90, "s1", 7, tool="Read"), separators=(",", ":")) + "\n", encoding="utf-8")
        return f

    def setUp(self):
        super().setUp()
        self.tr = hos._tracker()
        hos.HOME = self.tmp
        hos.ROOT = self.tmp / "os"
        (hos.ROOT / "registry").mkdir(parents=True)
        (hos.ROOT / "registry" / "project-areas.json").write_text('{"areas": {"clients": ["client-a"]}}', encoding="utf-8")

    def test_collect_counts_and_keeps_no_prompt_text(self):
        self.claude_log("/Users/x/Desktop/client-a site")
        st = self.tr.collect(hos.ROOT, hos.HOME, commits=False)
        self.assertEqual((st["read"], st["claude"]), (1, 1))
        con = self.tr.connect(hos.ROOT)
        r = con.execute("SELECT * FROM sessions").fetchone()
        self.assertEqual((r["project"], r["area"], r["title"]), ("client-a site", "clients", "Fix the booking form"))
        self.assertEqual((r["prompts"], r["corrections"], r["subagents"]), (3, 1, 1))
        self.assertEqual(r["out_tok"], 40 + 10 + 20 + 7)              # m1 counted once, subagent included
        self.assertEqual((r["cold_turns"], r["cold_tok"]), (1, 1005))   # the turn after the 3-hour pause
        self.assertEqual(r["tool_calls"], 2)
        self.assertAlmostEqual(r["active_min"], 3.5, places=1)          # 0→180 s, then 30 s after the pause
        con.close()
        self.assertNotIn(self.SECRET.encode(), self.tr.db_path(hos.ROOT).read_bytes())
        again = self.tr.collect(hos.ROOT, hos.HOME, commits=False)
        self.assertEqual((again["read"], again["skipped"]), (0, 1))     # unchanged file is not read twice

    def test_off_limits_folder_is_never_recorded(self):
        self.claude_log("/Users/x/Desktop/do-not-touch/tool")
        self.tr.collect(hos.ROOT, hos.HOME, commits=False)
        con = self.tr.connect(hos.ROOT)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM sessions").fetchone()[0], 0)
        con.close()

    def test_reports_and_hermes_runs(self):
        self.claude_log("/Users/x/Desktop/client-a site")
        cron = self.tmp / ".hermes" / "cron"
        cron.mkdir(parents=True)
        (cron / "jobs.json").write_text('{"jobs": [{"id": "j1", "name": "SEO monitor"}]}', encoding="utf-8")
        (cron / "usage_audit.jsonl").write_text(json.dumps({"ts": "2026-11-10T17:00:00Z", "job_id": "j1", "fire_id": "f1", "prompt_tokens": 9,
                                                            "completion_tokens": 3, "duration_ms": 120000, "model": "m", "error": "boom"}) + "\n", encoding="utf-8")
        self.tr.collect(hos.ROOT, hos.HOME, commits=False)
        con = self.tr.connect(hos.ROOT)
        day = con.execute("SELECT day FROM activity WHERE agent = 'claude' ORDER BY day").fetchone()[0]
        con.close()
        self.assertIn("client-a site", self.tr.day_report(hos.ROOT, day))
        self.assertIn("SEO monitor", self.tr.day_report(hos.ROOT, day))
        week = self.tr.week_report(hos.ROOT, day)
        self.assertIn("Cold cache: 1 times", week)
        self.assertIn("1 runs, 1 with an error", week)
        self.assertTrue(self.tr.one_line(hos.ROOT, day).startswith(f"Activity {day}: "))
        self.assertEqual(hos.ledger_health()[0], "PASS")

    def test_no_ledger_is_quiet(self):
        self.assertIsNone(self.tr.one_line(hos.ROOT))
        self.assertEqual(hos.ledger_health()[0], "INFO")
        self.assertFalse(self.tr.db_path(hos.ROOT).exists())            # reading never creates the ledger


class Background(TempRoot):
    """macOS background services: files are written into a fake home and never loaded into launchd."""

    def setUp(self):
        super().setUp()
        self.bg = hos._background()
        self.home, self.root = self.tmp / "home", self.tmp / "os root"
        self.said = []

    def test_service_definitions(self):
        import plistlib
        p = self.bg.service_plists(self.root, self.home, python="/opt/homebrew/bin/python3")
        tr, cc = p[self.bg.TRACKER], p[self.bg.CENTRE]
        self.assertEqual(tr["ProgramArguments"], ["/opt/homebrew/bin/python3", str(self.root / "scripts" / "os.py"), "track", "--quiet"])
        self.assertEqual((tr["StartInterval"], tr["RunAtLoad"]), (900, True))
        self.assertEqual(cc["ProgramArguments"][-1], "--no-browser")       # a service must not open browser tabs
        self.assertTrue(cc["KeepAlive"])
        wa = p[self.bg.WATCHER]
        self.assertEqual(wa["ProgramArguments"][-1], str(self.root / "scripts" / "watcher.py"))
        self.assertTrue(wa["KeepAlive"])
        self.assertTrue(tr["StandardOutPath"].startswith(str(self.root / "ledger")))   # logs stay in the gitignored folder
        self.assertIn("/opt/homebrew/bin", tr["EnvironmentVariables"]["PATH"].split(":"))
        self.assertEqual(cc["EnvironmentVariables"]["PYTHONUNBUFFERED"], "1")   # a long-running service must not hold its log lines back
        for body in p.values():
            self.assertEqual(plistlib.loads(plistlib.dumps(body))["Label"], body["Label"])

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.bg.install(self.root, self.home, dry=True, load=False, out=self.said.append), 0)
        self.assertFalse(self.home.exists())
        self.assertTrue(any("would write" in s for s in self.said))

    def test_install_app_and_uninstall(self):
        import os as _os
        import plistlib
        self.assertEqual(self.bg.install(self.root, self.home, load=False, out=self.said.append), 0)
        for label in (self.bg.TRACKER, self.bg.CENTRE, self.bg.WATCHER):
            with open(self.bg.agents_dir(self.home) / f"{label}.plist", "rb") as fh:
                self.assertEqual(plistlib.load(fh)["Label"], label)
        app = self.home / "Applications" / self.bg.APP_NAME
        exe = app / "Contents" / "MacOS" / "agent-os"
        self.assertTrue(_os.access(exe, _os.X_OK))
        self.assertIn(self.bg.CENTRE, exe.read_text(encoding="utf-8"))
        self.assertEqual((app / "Contents" / "Resources" / "AppIcon.icns").read_bytes()[:4], b"icns")
        with open(app / "Contents" / "Info.plist", "rb") as fh:
            self.assertEqual(plistlib.load(fh)["CFBundleExecutable"], "agent-os")
        self.bg.uninstall(self.home, load=False, out=self.said.append)
        self.assertFalse((self.bg.agents_dir(self.home) / f"{self.bg.TRACKER}.plist").exists())
        self.assertTrue((self.bg.agents_dir(self.home) / f"{self.bg.TRACKER}.plist.off").exists())   # switched off, not deleted


class Watcher(TempRoot):
    """Whole-Mac watcher: parsing, span logic and ledger totals, with no real macOS calls."""

    def setUp(self):
        super().setUp()
        sys.path.insert(0, str(REPO / "scripts"))
        import watcher
        self.w, self.tr = watcher, hos._tracker()
        hos.ROOT = self.tmp / "os"
        (hos.ROOT / "registry").mkdir(parents=True)
        (hos.ROOT / "registry" / "mac-tracking.json").write_text('{"categories": {"agents": ["Claude"], "messages": ["WhatsApp"]}}', encoding="utf-8")

    def test_parsers(self):
        out = '"Brave_Browser" ASN:0x0-0xa80a8: (in front) \n    bundleID="com.brave.Browser"\n'
        self.assertEqual(self.w.parse_front(out), ("Brave Browser", "com.brave.Browser"))
        self.assertEqual(self.w.parse_front('"\u200eWhatsApp" ASN:0x0-0xf00f:\n    bundleID=[ NULL ]'), ("WhatsApp", ""))
        self.assertEqual(self.w.parse_front(""), ("", ""))
        self.assertAlmostEqual(self.w.parse_idle('    | |   "HIDIdleTime" = 29489248375'), 29.489, places=2)
        self.assertFalse(self.w.DEFAULTS["window_titles"])                 # titles need the owner's permission: off by default

    def test_spans_split_on_app_change_idle_and_sleep(self):
        folder = hos.ROOT / "ledger" / "mac"
        sp = self.w.Spans(folder, gap=30)
        t0 = 1795000000.0
        s = lambda app: dict(app=app, bundle="b." + app, title="", idle=0)
        for i in range(0, 60, 5):
            sp.feed(s("Claude"), t0 + i)                                   # 55 s of Claude
        sp.feed(s("WhatsApp"), t0 + 60)                                    # switch closes the Claude span
        sp.feed(s("WhatsApp"), t0 + 65)
        sp.feed(s(""), t0 + 70)                                            # idle closes WhatsApp, opens nothing
        sp.feed(s("Claude"), t0 + 500)
        sp.feed(s("Claude"), t0 + 505)
        sp.feed(s("Claude"), t0 + 4000)                                    # the Mac slept: the gap must not count
        sp.checkpoint()
        self.assertTrue((folder / "current.json").exists())
        sp2 = self.w.Spans(folder)                                         # a restart recovers the open span
        self.assertFalse((folder / "current.json").exists())
        spans = [json.loads(l) for f in sorted(folder.glob("*.jsonl")) for l in f.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(x["app"], round(x["end"] - x["start"])) for x in spans], [("Claude", 55), ("WhatsApp", 5), ("Claude", 5)])
        self.assertIsNone(sp2.cur)

    def test_ledger_totals_and_report_lines(self):
        folder = hos.ROOT / "ledger" / "mac"
        folder.mkdir(parents=True)
        import datetime as dt
        noon = dt.datetime(2026, 11, 10, 12, 0, 0).timestamp()
        late = dt.datetime(2026, 11, 10, 23, 50, 0).timestamp()
        rows = [dict(start=noon, end=noon + 3600, app="Claude", bundle="x", title=""),
                dict(start=noon + 3600, end=noon + 4200, app="WhatsApp", bundle="y", title="Family group"),
                dict(start=late, end=late + 1200, app="Claude", bundle="x", title="")]     # 10 min each side of midnight
        (folder / "2026-11-10.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        con = self.tr.connect(hos.ROOT)
        self.assertEqual(self.tr.collect_apps(con, hos.ROOT), 1)
        day = self.tr.mac_summary(con, "2026-11-10", "2026-11-10")
        self.assertAlmostEqual(day["by_app"]["Claude"], 70.0, places=1)
        self.assertAlmostEqual(self.tr.mac_summary(con, "2026-11-11", "2026-11-11")["by_app"]["Claude"], 10.0, places=1)
        self.assertEqual((day["switches"], round(day["by_category"]["messages"])), (3, 10))
        lines = self.tr.mac_lines(con, "2026-11-10", "2026-11-10")
        self.assertIn("1h 20m", lines[0])
        self.assertIn("Family group", lines[-1])
        self.assertEqual(self.tr.mac_lines(con, "2026-11-01", "2026-11-01"), [])            # no data: no lines
        con.close()


class Hygiene(unittest.TestCase):
    def test_agents_md_is_a_map(self):
        self.assertLess(len((REPO / "AGENTS.md").read_text(encoding="utf-8").splitlines()), 150)

    def test_claude_md_imports_agents(self):
        t = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("@AGENTS.md", t)
        self.assertIn("# Compact instructions", t)

    def test_paid_guides_ignored(self):
        self.assertIn("_inbox/", (REPO / ".gitignore").read_text(encoding="utf-8"))

    def test_command_centre_state_and_ui_kit(self):
        self.assertTrue((REPO / "apps" / "ui-kit.css").is_file())
        cc_spec = importlib.util.spec_from_file_location("cc_srv", REPO / "apps" / "command-centre" / "server.py")
        cc = importlib.util.module_from_spec(cc_spec)
        cc_spec.loader.exec_module(cc)
        st = cc.state()
        self.assertIn("routines", st)
        self.assertIn("features", st)
        self.assertIn("all_projects", st)
        self.assertIn("graph", st)
        self.assertEqual(st["models"], ["default", "haiku", "sonnet", "opus"])
        self.assertEqual(st["efforts"], ["low", "medium", "high"])


class CommandCentreV2(TempRoot):
    """End-to-end tests for Command Centre v2 mutations, security guards, and HTTP endpoints."""

    def setUp(self):
        super().setUp()
        cc_spec = importlib.util.spec_from_file_location("cc_srv2", REPO / "apps" / "command-centre" / "server.py")
        self.cc = importlib.util.module_from_spec(cc_spec)
        cc_spec.loader.exec_module(self.cc)
        self._cc_root, self._cc_hos_root, self._cc_hos_home = self.cc.ROOT, self.cc.hos.ROOT, self.cc.hos.HOME
        self.os_dir = self.tmp / "Desktop" / "agent-os"
        self.cc.ROOT = self.os_dir
        self.cc.hos.ROOT = self.os_dir
        self.cc.hos.HOME = self.tmp
        (self.os_dir / "memory").mkdir(parents=True)
        (self.os_dir / "context").mkdir(parents=True)
        (self.os_dir / "projects").mkdir(parents=True)
        (self.os_dir / "skills" / "bank" / "db").mkdir(parents=True)
        (self.os_dir / "skills" / "bank" / "SKILL.md").write_text("---\nname: bank\ndescription: Bank skill.\n---\n# bank\n", encoding="utf-8")
        (self.os_dir / "AGENTS.md").write_text("# AGENT OS\n", encoding="utf-8")
        (self.os_dir / "memory" / "INDEX.md").write_text("# INDEX\n- Client A pilot pack → context/priorities.md\n", encoding="utf-8")
        (self.os_dir / "memory" / "open-loops.md").write_text(
            "# Open loops\n| ID | Item | From | Owner | Status |\n|---|---|---|---|---|\n| OL-01 | Add key | Nov 4 | H | open |\n",
            encoding="utf-8",
        )
        (self.os_dir / "context" / "priorities.md").write_text(
            "# Priorities\n## This month\n1. Revenue first: Client A pack\n\n## Weekly scoreboard\n"
            "| Week | Outreach sent | Calls | Proposals | Paid | Shipped for clients | Study hours |\n"
            "|---|---|---|---|---|---|---|\n| 2026-11-23 | 0 | 0 | 0 | 0 | 0 | 0 |\n",
            encoding="utf-8",
        )
        (self.os_dir / "projects" / "PROJECTS.md").write_text(
            "# PROJECTS\n## 1. Client A\n| Folder | What | Status | Repo / live |\n|---|---|---|---|\n"
            "| workspace/main-site | Example Clinic | active | example-clinic.com |\n"
            "| do-not-touch/bad | Off limits | active | — |\n",
            encoding="utf-8",
        )
        (self.os_dir / "projects" / "features.json").write_text(
            '[{"id":"f1","title":"Test card","project":"agent-os","area":"ops","stage":"backlog","done_when":"ok"}]\n',
            encoding="utf-8",
        )
        (self.os_dir / "memory" / "proof-log.md").write_text("# Proof log\n", encoding="utf-8")
        (self.os_dir / "skills" / "bank" / "db" / "links.md").write_text("# Links\n| What | URL | Notes |\n|---|---|---|\n", encoding="utf-8")

    def tearDown(self):
        self.cc.ROOT, self.cc.hos.ROOT, self.cc.hos.HOME = self._cc_root, self._cc_hos_root, self._cc_hos_home
        super().tearDown()

    def test_mutations_loops_scoreboard_proof_features_and_notes(self):
        added, err = self.cc.mutate_open_loop({"op": "add", "item": "Follow up Client A", "owner": "H", "from": "Nov 26"}, root=self.os_dir)
        self.assertIsNone(err)
        self.assertEqual(added["id"], "OL-02")
        toggled, err = self.cc.mutate_open_loop({"op": "toggle", "id": "OL-01"}, root=self.os_dir)
        self.assertIsNone(err)
        self.assertTrue(toggled["status"].startswith("done"))
        reopened, _ = self.cc.mutate_open_loop({"op": "toggle", "id": "OL-01"}, root=self.os_dir)
        self.assertEqual(reopened["status"], "open")

        sc, err = self.cc.mutate_scoreboard({"Outreach sent": "12", "Calls": "3", "Proposals": "2", "Paid": "1"}, root=self.os_dir)
        self.assertIsNone(err)
        self.assertEqual(sc["Outreach sent"], "12")

        pf, err = self.cc.append_proof({"project": "client-a", "built": "Sent 12 messages", "learned": "Short hook wins", "next": "Book call"}, root=self.os_dir)
        self.assertIsNone(err)
        self.assertIn("BUILT Sent 12 messages", pf["line"])

        card, err = self.cc.mutate_feature({"op": "upsert", "title": "Sticky WhatsApp CTA", "project": "agent-os", "area": "sales"}, root=self.os_dir)
        self.assertIsNone(err)
        moved, err = self.cc.mutate_feature({"op": "move", "id": card["id"], "stage": "review"}, root=self.os_dir)
        self.assertEqual(moved["stage"], "review")
        arch, err = self.cc.mutate_feature({"op": "archive", "id": card["id"]}, root=self.os_dir)
        self.assertEqual(arch["stage"], "archived")
        self.assertNotIn(card["id"], [f["id"] for f in self.cc.read_features(self.os_dir)])  # archived hidden, file preserved

        nt, err = self.cc.park_skill_note({"skill": "bank", "note": "Keep MAD first for Morocco"}, root=self.os_dir)
        self.assertIsNone(err)
        self.assertIn("- [ ]", (self.os_dir / "skills" / "bank" / "NOTES.md").read_text(encoding="utf-8"))

        st = self.cc.state(root=self.os_dir, home=self.tmp)
        self.assertEqual(st["scoreboard"]["Outreach sent"], "12")
        self.assertEqual(st["notes_open"], 1)
        self.assertFalse(any("do-not-touch" in p["folder"] for p in st["all_projects"]))

    def test_security_guards_off_limits_env_and_root_git(self):
        (self.os_dir / ".env").write_text("X=1\n", encoding="utf-8")
        (self.os_dir / "_private").mkdir()
        (self.os_dir / "_private" / "paid.md").write_text("paid\n", encoding="utf-8")
        self.assertIsNotNone(self.cc.safe_os_doc("AGENTS.md", root=self.os_dir))
        self.assertIsNone(self.cc.safe_os_doc(".env", root=self.os_dir))
        self.assertIsNone(self.cc.safe_os_doc("../outside.md", root=self.os_dir))
        self.assertIsNone(self.cc.safe_os_doc("_private/paid.md", root=self.os_dir))
        self.assertIsNone(self.cc.resolve_project_path("do-not-touch/x", root=self.os_dir))
        self.assertIsNone(self.cc.resolve_project_path("Finance/private-credentials/x", root=self.os_dir))

        desk = self.tmp / "Desktop"
        all_p = desk / "workspace"
        main_site = all_p / "main-site"
        other = all_p / "client-a"
        main_site.mkdir(parents=True)
        other.mkdir(parents=True)
        self.assertFalse(self.cc.is_shared_all_projects_root(main_site, all_p, desktop=desk))
        self.assertTrue(self.cc.is_shared_all_projects_root(other, all_p, desktop=desk))

    def test_http_csrf_host_and_endpoints(self):
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer

        srv = ThreadingHTTPServer(("127.0.0.1", 0), self.cc.H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            # Bad Host header -> 403
            req_bad = urllib.request.Request(f"http://127.0.0.1:{port}/api/state", headers={"Host": "evil.example"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_bad, timeout=3)
            self.assertEqual(ctx.exception.code, 403)

            # POST without X-Token -> 403
            req_post = urllib.request.Request(f"http://127.0.0.1:{port}/api/loop", data=b'{}', method="POST",
                                              headers={"Content-Type": "application/json"})
            with self.assertRaises(urllib.error.HTTPError) as ctx2:
                urllib.request.urlopen(req_post, timeout=3)
            self.assertEqual(ctx2.exception.code, 403)

            # .env doc read -> 403
            with self.assertRaises(urllib.error.HTTPError) as ctx3:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/doc?path=.env", timeout=3)
            self.assertEqual(ctx3.exception.code, 403)

            # Valid state, AGENTS.md doc, and recall -> 200
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=5) as r:
                data = json.loads(r.read().decode("utf-8"))
                self.assertGreaterEqual(len(data["all_projects"]), 2)
                self.assertGreaterEqual(len(data["features"]), 1)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/doc?path=AGENTS.md", timeout=3) as r2:
                doc = json.loads(r2.read().decode("utf-8"))
                self.assertIn("AGENT OS", doc["content"])
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/recall?q=priorities", timeout=5) as r3:
                rec = json.loads(r3.read().decode("utf-8"))
                self.assertTrue(len(rec["os"]) > 0)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()

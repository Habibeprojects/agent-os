"""Agent OS Mac watcher: which app is in front, and for how long.

Every few seconds it asks macOS two things that need no permission: which app is frontmost
(`lsappinfo`) and how long the keyboard and mouse have been still (`ioreg`). It writes one line per
stretch of time ("span") to ledger/mac/<day>.jsonl, which is local and gitignored. It never records
keys, the screen, or the content of a window.

Window titles are optional and OFF by default (registry/mac-tracking.json). Reading them needs the
macOS Accessibility permission, which only the owner can grant; without it the title stays empty.

Run by launchd (scripts/background.py). Standard library only. `python3 scripts/watcher.py --once`
prints one sample and exits.
"""
import datetime as _dt
import json
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {"sample_seconds": 5, "idle_seconds": 120, "window_titles": False, "title_seconds": 30,
            "skip_apps": ["loginwindow", "ScreenSaverEngine"],
            "never_titles": ["1Password", "Passwords", "Keychain Access", "Bitwarden", "Brave Authenticator"]}
NAME = re.compile(r'^"([^"]*)"')
BUNDLE = re.compile(r'bundleID="([^"]+)"')
IDLE = re.compile(r'"HIDIdleTime"\s*=\s*(\d+)')
TITLE_SCRIPT = ('tell application "System Events" to tell (first process whose frontmost is true) '
                'to if exists front window then return name of front window')


def load_config(root=ROOT):
    cfg = dict(DEFAULTS)
    try:
        cfg.update({k: v for k, v in json.loads((Path(root) / "registry" / "mac-tracking.json").read_text(encoding="utf-8")).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return cfg


def _run(args, timeout=4):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def parse_front(text):
    """lsappinfo output -> (app name, bundle id). Names use "_" for spaces and may carry a hidden mark."""
    name, bundle = NAME.search(text or ""), BUNDLE.search(text or "")
    app = name.group(1).replace("_", " ").replace("‎", "").strip() if name else ""
    return app, (bundle.group(1) if bundle else "")


def parse_idle(text):
    m = IDLE.search(text or "")
    return int(m.group(1)) / 1e9 if m else 0.0


def sample(cfg, want_title=False):
    """One look at the Mac: {'app', 'bundle', 'title', 'idle'} with app '' while idle or locked."""
    idle = parse_idle(_run(["ioreg", "-c", "IOHIDSystem", "-d", "4"]))
    if idle >= cfg["idle_seconds"]:
        return dict(app="", bundle="", title="", idle=idle)
    front = _run(["lsappinfo", "front"]).strip()
    app, bundle = parse_front(_run(["lsappinfo", "info", "-only", "name,bundleid", front])) if front else ("", "")
    if app in cfg["skip_apps"]:
        app, bundle = "", ""
    title = ""
    if want_title and app and cfg["window_titles"] and app not in cfg["never_titles"]:
        title = _run(["osascript", "-e", TITLE_SCRIPT], timeout=3).strip()[:120]
    return dict(app=app, bundle=bundle, title=title, idle=idle)


class Spans:
    """Turns a stream of samples into spans and appends finished ones to ledger/mac/<day>.jsonl."""

    def __init__(self, folder, gap=30):
        self.folder, self.gap, self.cur = Path(folder), gap, None
        self.folder.mkdir(parents=True, exist_ok=True)
        self._recover()

    def _recover(self):
        """A span left open by a crash or a shutdown is closed with the last time it was seen."""
        f = self.folder / "current.json"
        try:
            self._write(json.loads(f.read_text(encoding="utf-8")))
            f.unlink()
        except (OSError, ValueError, KeyError):
            pass

    def _write(self, span):
        if span and span.get("app") and span["end"] > span["start"]:
            day = _dt.datetime.fromtimestamp(span["start"]).date().isoformat()
            with open(self.folder / f"{day}.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(span, ensure_ascii=False) + "\n")

    def feed(self, s, now):
        """Add one sample taken at `now` (epoch seconds)."""
        c = self.cur
        same = c and c["app"] == s["app"] and c["bundle"] == s["bundle"] and (not s["title"] or c["title"] == s["title"])
        if c and (not same or now - c["end"] > self.gap):       # app changed, or the Mac slept in between
            self._write(c)
            c = None
        if c is None and s["app"]:
            c = dict(start=now, end=now, app=s["app"], bundle=s["bundle"], title=s["title"])
        elif c:
            c["end"] = now
        self.cur = c
        return c

    def checkpoint(self):
        f = self.folder / "current.json"
        try:
            if self.cur:
                f.write_text(json.dumps(self.cur, ensure_ascii=False), encoding="utf-8")
            elif f.exists():
                f.unlink()
        except OSError:
            pass

    def close(self):
        self._write(self.cur)
        self.cur = None
        self.checkpoint()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    cfg = load_config()
    if "--once" in argv:
        print(json.dumps(sample(cfg, want_title=True), ensure_ascii=False))
        return 0
    spans = Spans(ROOT / "ledger" / "mac", gap=max(30, cfg["sample_seconds"] * 4))
    print(f"{_dt.datetime.now().isoformat(timespec='seconds')} watcher started: every {cfg['sample_seconds']} s, "
          f"idle after {cfg['idle_seconds']} s, window titles {'on' if cfg['window_titles'] else 'off'}", flush=True)
    def _stop(*_):                      # launchd stops a service with SIGTERM: close the open span first
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _stop)
    last_title, last_save = 0.0, 0.0
    try:
        while True:
            now = time.time()
            want = cfg["window_titles"] and now - last_title >= cfg["title_seconds"]
            s = sample(cfg, want_title=want)
            if want:
                last_title = now
            elif spans.cur and spans.cur["app"] == s["app"]:
                s["title"] = spans.cur["title"]              # keep the title between title checks
            spans.feed(s, now)
            if now - last_save >= 60:
                spans.checkpoint()
                last_save = now
            time.sleep(cfg["sample_seconds"])
    except KeyboardInterrupt:
        pass
    finally:
        spans.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Agent OS in the background on macOS: three launchd services and a small app icon.

- tracker: runs `os.py track --quiet` at login and every 15 minutes, so the activity ledger is
  always fresh without anyone starting it.
- command-centre: keeps the local Command Centre page up on http://127.0.0.1:8765 (this machine only).
- watcher: notes which app is in front every few seconds (scripts/watcher.py), for whole-Mac time tracking.
- "Agent OS.app" in ~/Applications: a click opens the Command Centre.

Nothing here needs admin rights, a paid tool or a download: launchd ships with macOS and the icon is
drawn by this file. Used by scripts/os.py (`background install | status | uninstall`). Standard library only.
"""
import os
import plistlib
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

PREFIX = "dev.agent-os"
TRACKER, CENTRE, WATCHER = PREFIX + ".tracker", PREFIX + ".command-centre", PREFIX + ".watcher"
SERVICES = ((TRACKER, "tracker.log"), (CENTRE, "command-centre.log"), (WATCHER, "watcher.log"))
EVERY_SECONDS = 900
PORT = int(os.environ.get("AGENT_OS_CC_PORT", "8765"))
APP_NAME = "Agent OS.app"


def python_path():
    """A python3 path that survives upgrades (the Homebrew symlink), not the versioned Cellar path."""
    return shutil.which("python3") or sys.executable


def agents_dir(home):
    return Path(home) / "Library" / "LaunchAgents"


def log_dir(root):
    return Path(root) / "ledger" / "logs"


def service_plists(root, home, python=None):
    """The launchd job definitions as plain dicts (label -> plist)."""
    root, python = Path(root), python or python_path()
    path = os.pathsep.join(dict.fromkeys([str(Path(python).parent), str(Path(home) / ".local" / "bin"),
                                          "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]))
    base = dict(WorkingDirectory=str(root), RunAtLoad=True, EnvironmentVariables={"PATH": path, "HOME": str(home), "PYTHONUNBUFFERED": "1"})  # unbuffered: log lines appear at once
    logs = log_dir(root)
    return {
        TRACKER: dict(base, Label=TRACKER, ProgramArguments=[python, str(root / "scripts" / "os.py"), "track", "--quiet"],
                      StartInterval=EVERY_SECONDS, ProcessType="Background", LowPriorityIO=True, Nice=10,
                      StandardOutPath=str(logs / "tracker.log"), StandardErrorPath=str(logs / "tracker.log")),
        CENTRE: dict(base, Label=CENTRE, ProgramArguments=[python, str(root / "apps" / "command-centre" / "server.py"), "--no-browser"],
                     KeepAlive=True, ThrottleInterval=30, ProcessType="Background",
                     StandardOutPath=str(logs / "command-centre.log"), StandardErrorPath=str(logs / "command-centre.log")),
        WATCHER: dict(base, Label=WATCHER, ProgramArguments=[python, str(root / "scripts" / "watcher.py")],
                      KeepAlive=True, ThrottleInterval=30, ProcessType="Background", LowPriorityIO=True, Nice=10,
                      StandardOutPath=str(logs / "watcher.log"), StandardErrorPath=str(logs / "watcher.log")),
    }


# ---------------------------------------------------------------- app icon (drawn here, no asset files)
def icon_png(size=1024):
    """A rounded dark square with a white H and an orange dot, as PNG bytes. Brand colours of the UI kit."""
    ink, white, orange, clear = (15, 23, 42, 255), (248, 250, 252, 255), (249, 115, 22, 255), (0, 0, 0, 0)
    u = size / 1024
    pad, rad = 80 * u, 200 * u
    lo, hi = pad, size - pad

    def inside(x, y):
        cx = min(max(x, lo + rad), hi - rad)
        cy = min(max(y, lo + rad), hi - rad)
        return lo <= x <= hi and lo <= y <= hi and (x - cx) ** 2 + (y - cy) ** 2 <= rad ** 2

    def colour(x, y):
        if not inside(x, y):
            return clear
        if (x - 760 * u) ** 2 + (y - 770 * u) ** 2 <= (46 * u) ** 2:
            return orange
        if 290 * u <= y <= 734 * u and (300 * u <= x <= 396 * u or 568 * u <= x <= 664 * u):
            return white
        if 464 * u <= y <= 560 * u and 300 * u <= x <= 664 * u:
            return white
        return ink

    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            raw.extend(colour(x, y))
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def make_icns(dest):
    """Write AppIcon.icns directly: the format is a short header plus one PNG per size, so no tool is
    needed. Returns False (and the app keeps the default icon) on any failure."""
    try:
        cache, body = {}, b""
        for kind, px in ((b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024),
                         (b"ic11", 32), (b"ic12", 64), (b"ic13", 256), (b"ic14", 512)):
            png = cache.setdefault(px, icon_png(px))
            body += kind + struct.pack(">I", len(png) + 8) + png
        Path(dest).write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)
        return True
    except OSError:
        return False


def make_app(home, icon=True):
    """~/Applications/Agent OS.app: a click opens the Command Centre and wakes its service if it sleeps."""
    app = Path(home) / "Applications" / APP_NAME
    macos, res = app / "Contents" / "MacOS", app / "Contents" / "Resources"
    macos.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)
    exe = macos / "agent-os"
    exe.write_text(f"""#!/bin/sh
# Opens the Agent OS Command Centre. If its background service is not answering, wake it first.
URL="http://127.0.0.1:{PORT}"
if ! /usr/bin/curl -s -o /dev/null --max-time 1 "$URL/api/state"; then
  /bin/launchctl kickstart "gui/$(/usr/bin/id -u)/{CENTRE}" 2>/dev/null
  /bin/sleep 2
fi
/usr/bin/open "$URL"
""", encoding="utf-8")
    exe.chmod(0o755)
    has_icon = make_icns(res / "AppIcon.icns") if icon else False
    info = dict(CFBundleName="Agent OS", CFBundleDisplayName="Agent OS", CFBundleIdentifier=PREFIX, CFBundleExecutable="agent-os",
                CFBundlePackageType="APPL", CFBundleShortVersionString="1.0", CFBundleVersion="1", LSMinimumSystemVersion="11.0",
                LSUIElement=True)
    if has_icon:
        info["CFBundleIconFile"] = "AppIcon"
    with open(app / "Contents" / "Info.plist", "wb") as fh:
        plistlib.dump(info, fh)
    return app, has_icon


# ---------------------------------------------------------------- launchd
def _launchctl(*args):
    try:
        r = subprocess.run(["launchctl", *args], capture_output=True, text=True, timeout=20)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


def install(root, home, dry=False, load=True, icon=True, out=print):
    """Write the services, load them, make the app. Re-running it is safe: it replaces what is there."""
    if sys.platform != "darwin" and load:
        out("Background services use macOS launchd. On Windows use Task Scheduler (registry/routines.md).")
        return 1
    plists = service_plists(root, home)
    dest = agents_dir(home)
    for label, body in plists.items():
        target = dest / f"{label}.plist"
        out(("would write " if dry else "wrote ") + str(target))
        if dry:
            out("  runs: " + " ".join(body["ProgramArguments"]) + (f"  (every {body['StartInterval'] // 60} min)" if "StartInterval" in body else "  (always on)"))
            continue
        dest.mkdir(parents=True, exist_ok=True)
        log_dir(root).mkdir(parents=True, exist_ok=True)
        with open(target, "wb") as fh:
            plistlib.dump(body, fh)
        if load:
            domain = f"gui/{os.getuid()}"
            _launchctl("bootout", f"{domain}/{label}")          # replace a running copy; an error here only means it was not loaded
            rc, msg = _launchctl("bootstrap", domain, str(target))
            out(f"  {'loaded' if rc == 0 else 'NOT loaded: ' + msg}")
    if dry:
        out("would create " + str(Path(home) / "Applications" / APP_NAME))
        return 0
    app, has_icon = make_app(home, icon=icon)
    out(f"created {app}" + ("" if has_icon else " (default icon)"))
    out(f"""
Done. From now on, without you doing anything:
  - the activity ledger refreshes at login and every {EVERY_SECONDS // 60} minutes
  - the watcher notes which app is in front (app name and time only; no keys, no screen, no window content)
  - the Command Centre is always at http://127.0.0.1:{PORT}  (or click "Agent OS" in Applications / Spotlight)
First run: macOS may ask once whether python3 may access files in your Desktop folder. Click Allow,
because the OS folder lives on the Desktop. Check any time with: python3 scripts/os.py background status""")
    return 0


def uninstall(home, load=True, out=print):
    """Stop the services and switch their files off (renamed, not deleted). The app icon stays."""
    for label, _ in SERVICES:
        target = agents_dir(home) / f"{label}.plist"
        if load and sys.platform == "darwin":
            _launchctl("bootout", f"gui/{os.getuid()}/{label}")
        if target.exists():
            off = target.with_suffix(".plist.off")
            target.replace(off)
            out(f"stopped {label} (kept as {off.name})")
        else:
            out(f"{label}: was not installed")
    out(f'The app icon is still in ~/Applications ("{APP_NAME}"); move it to the Trash if you do not want it.')
    return 0


def _tail(path):
    try:
        lines = [l for l in Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
        return lines[-1][:150] if lines else "(empty)"
    except OSError:
        return "(no log yet)"


def status(root, home, out=print):
    """What is installed, what is running, and the last line each service wrote."""
    ok = True
    for label, log in SERVICES:
        target = agents_dir(home) / f"{label}.plist"
        if not target.exists():
            out(f"MISSING  {label}: not installed (python3 scripts/os.py background install)")
            ok = False
            continue
        state = "installed"
        if sys.platform == "darwin":
            rc, msg = _launchctl("print", f"gui/{os.getuid()}/{label}")
            if rc != 0:
                state, ok = "installed but NOT loaded (run install again)", False
            else:
                run = next((l.split("=", 1)[1].strip() for l in msg.splitlines() if l.strip().startswith("state =")), "?")
                code = next((l.split("=", 1)[1].strip() for l in msg.splitlines() if l.strip().startswith("last exit code =")), "")
                state = f"loaded, state {run}" + (f", last exit {code}" if code else "")
        out(f"{'OK      ' if 'NOT' not in state else 'PROBLEM '}{label}: {state}\n         last log line: {_tail(log_dir(root) / log)}")
    try:
        import urllib.request
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/state", timeout=2) as r:
            up = r.status == 200
    except Exception:
        up = False
    out(f"{'OK      ' if up else 'PROBLEM '}Command Centre page {'answers' if up else 'does not answer'} on http://127.0.0.1:{PORT}")
    app = Path(home) / "Applications" / APP_NAME
    out(f"{'OK      ' if app.exists() else 'MISSING '}app icon: {app}")
    return 0 if ok and up else 1

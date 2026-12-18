"""Shared helpers for the course-digest scripts.

Every script takes --project DIR (default: current directory). The project directory holds
course.config.json plus everything the pipeline generates (lessons.json, transcripts/, notes/ ...).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def utf8() -> None:
    """Windows consoles default to cp1252; lesson text contains emoji and currency symbols."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass


def parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--project", default=".", help="project directory holding course.config.json (default: cwd)")
    return ap


def project_dir(args) -> Path:
    p = Path(args.project).resolve()
    if not (p / "course.config.json").exists():
        sys.exit(f"course.config.json not found in {p}. Copy assets/course.config.template.json there and fill it in.")
    return p


def _strip_private(obj):
    """Drop keys that start with '_' (the template's _help notes) at every level."""
    if isinstance(obj, dict):
        return {k: _strip_private(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, list):
        return [_strip_private(v) for v in obj]
    return obj


def load_config(project: Path, need: tuple[str, ...] = ("slug", "title")) -> dict:
    """Load course.config.json. Early phases (scrape, captions) only need slug and title; the stage list and
    themes are designed after you have seen the lesson titles, so scripts that need them ask with need=NEED_FULL."""
    cfg = _strip_private(json.loads((project / "course.config.json").read_text(encoding="utf-8")))
    for key in need:
        if key not in cfg or not cfg[key]:
            sys.exit(f"course.config.json is missing '{key}'" + (" (design stages and themes after Phase 2, before Phase 4)" if key in ("stages", "themes") else ""))
    return cfg


NEED_FULL = ("slug", "title", "stages", "themes")


def _clock_ms(clock: str) -> int:
    clock = clock.replace(",", ".")
    parts = clock.split(":")
    h, m = (int(parts[0]), int(parts[1])) if len(parts) == 3 else (0, int(parts[0]))
    s = float(parts[-1])
    return int((h * 3600 + m * 60 + s) * 1000)


def caption_text_to_events(text: str, suffix: str) -> tuple[list[dict], bool]:
    """Convert a .vtt / .srt / .txt transcript into json3-shaped events [{tStartMs, segs:[{utf8}]}].
    Returns (events, has_timestamps). Plain text has no timestamps: one event per paragraph at 1 s spacing."""
    suffix = suffix.lower().lstrip(".")
    events: list[dict] = []
    if suffix in ("vtt", "srt"):
        cue = re.compile(r"^\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{3})")
        lines = text.replace("\r", "").split("\n")
        i = 0
        while i < len(lines):
            m = cue.match(lines[i])
            if m:
                start, i, buf = _clock_ms(m.group(1)), i + 1, []
                while i < len(lines) and lines[i].strip():
                    buf.append(re.sub(r"<[^>]+>", "", lines[i]).strip())
                    i += 1
                joined = " ".join(b for b in buf if b)
                if joined:
                    events.append({"tStartMs": start, "segs": [{"utf8": joined}]})
            i += 1
        return events, True
    paras = [p.strip() for p in re.split(r"\n\s*\n|\r\n\s*\r\n", text) if p.strip()] or [text.strip()]
    for k, p in enumerate(paras):
        events.append({"tStartMs": k * 1000, "segs": [{"utf8": " ".join(p.split())}]})
    return events, False


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_notes(project: Path) -> dict[int, dict]:
    """All per-lesson analyst notes, keyed by lesson number. Only notes/gNN.json count: partial files
    that running analysts write (g14_79.json ...) must never be picked up."""
    out: dict[int, dict] = {}
    for f in sorted((project / "notes").glob("g[0-9][0-9].json")):
        for lesson in read_json(f).get("lessons", []):
            out[int(lesson["n"])] = lesson
    return out


def load_synthesis(project: Path) -> list[dict]:
    d = project / "synthesis"
    return sorted((read_json(p) for p in d.glob("T*.json")), key=lambda t: t["theme"]) if d.exists() else []


def video_id(url: str) -> str:
    m = re.search(r"(?:youtu\.be/|v=|/embed/|/shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else ""


def stamp(ms: int) -> str:
    s = int(ms) // 1000
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def secs(ts: str) -> int:
    try:
        h, m, s = (int(x) for x in str(ts).split(":"))
        return h * 3600 + m * 60 + s
    except ValueError:
        return 0


def yt_link(url: str, ts: str = "") -> str:
    vid = video_id(url)
    if not vid:
        return url
    return f"https://youtu.be/{vid}" + (f"?t={secs(ts)}" if ts else "")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def safe_name(name: str) -> str:
    """Filename-safe title that also works inside an Obsidian [[wikilink]]."""
    return re.sub(r'[\\/:*?"<>|#^\[\]]+', "", name).replace("  ", " ").strip().rstrip(".")


def render_skool_desc(desc: str) -> str:
    """Skool ships lesson bodies as '[v2]' + a JSON document tree. Return plain text."""
    if not desc:
        return ""
    raw = desc[4:] if desc.startswith("[v2]") else desc

    def walk(node) -> str:
        if isinstance(node, str):
            return node
        if isinstance(node, list):
            return "".join(walk(n) for n in node)
        if isinstance(node, dict):
            if node.get("type") == "text":
                return str(node.get("text", ""))
            inner = walk(node.get("content") or node.get("children") or [])
            return inner + "\n" if node.get("type") in ("paragraph", "heading", "listItem", "bulletList", "orderedList") else inner
        return ""

    try:
        return walk(json.loads(raw)).strip()
    except (json.JSONDecodeError, ValueError):
        return raw.strip()

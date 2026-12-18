"""Get a transcript for every lesson in lessons.json, whatever the host.

    python fetch_captions.py --project DIR [--lang en] [--workers 3] [--cookies-from-browser chrome]

Sources, in order, per lesson:
  1. YouTube: yt-dlp downloads the caption track only (manual subtitles first, then auto captions).
  2. External file: <project>/_external/NNN.vtt | .srt | .txt (NNN = lesson number, zero padded). Use this for Loom
     (download the transcript from the Loom page or via python_exporter), Drive, Vimeo, Whisper output, anything.
     .txt has no timestamps; the lesson is flagged and analysts are told to use 0:00:00.
  3. Text-only lesson (no video, written body of 200+ characters): the body itself is the source, flagged the same way.
Everything else is recorded as status "unsupported-host" / "error" with the reason and the exact file name to drop
into _external/ (see references/02-transcripts.md). Nothing is dropped silently.

Outputs: transcripts/NNN-<course>-<title>.txt, _captions_raw/<key>.en.json3 (key = YouTube id, else lesson-NNN),
transcripts_manifest.json. Resumable: existing transcript files are reused.
Needs yt-dlp in the interpreter running this script (for example a dedicated virtual environment).
"""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import caption_text_to_events, load_config, parser, project_dir, read_json, stamp, utf8, video_id, write_json  # noqa: E402

try:
    import yt_dlp
except ImportError:  # pragma: no cover
    yt_dlp = None


def host_of(url: str) -> str:
    u = (url or "").lower()
    if "youtu" in u:
        return "youtube"
    for name in ("loom.com", "vimeo.com", "drive.google", "wistia", "vidyard"):
        if name in u:
            return name
    return "other" if u else "none"


def safe(value: str) -> str:
    return re.sub(r"[^\w\- ]+", "", value).strip().replace(" ", "-")[:60] or "lesson"


def fetch_json3(raw_dir: Path, vid: str, lang: str, browser: str | None) -> Path | None:
    target = raw_dir / f"{vid}.{lang}.json3"
    if target.exists():
        return target
    opts = {"skip_download": True, "writeautomaticsub": True, "writesubtitles": True, "subtitleslangs": [lang],
            "subtitlesformat": "json3", "outtmpl": str(raw_dir / "%(id)s"), "quiet": True, "no_warnings": True, "retries": 3}
    if browser:
        opts["cookiesfrombrowser"] = (browser,)  # for "Sign in to confirm you're not a bot" and age-gated videos
    for attempt in range(3):
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([f"https://www.youtube.com/watch?v={vid}"])
            if target.exists():
                return target
            return next(raw_dir.glob(f"{vid}.{lang}*.json3"), None)
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                print(f"  [fail] {vid}: {str(exc)[:140]}")
            time.sleep(3 * (attempt + 1))
    return None


def events_to_text(data: dict) -> tuple[str, list[tuple[int, str]]]:
    segs: list[tuple[int, str]] = []
    for ev in data.get("events", []):
        parts = ev.get("segs")
        if not parts:
            continue
        text = "".join(p.get("utf8", "") for p in parts).replace("\n", " ").strip()
        if text:
            segs.append((int(ev.get("tStartMs", 0)), text))
    return re.sub(r"\s+", " ", " ".join(t for _, t in segs)).strip(), segs


def main() -> None:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--cookies-from-browser", default=None, help="chrome|edge|firefox: give yt-dlp your browser cookies")
    args = ap.parse_args()
    project = project_dir(args)
    load_config(project)
    raw_dir, out_dir, ext_dir = project / "_captions_raw", project / "transcripts", project / "_external"
    raw_dir.mkdir(exist_ok=True)
    out_dir.mkdir(exist_ok=True)
    lessons = read_json(project / "lessons.json")

    def work(item) -> dict:
        n, lesson = item
        meta = lesson.get("meta") or {}
        url = meta.get("videoLink", "")
        host = host_of(url)
        row = {"n": n, "course": lesson["course"], "title": lesson["title"], "videoLink": url,
               "durationMin": round((meta.get("videoLenMs") or 0) / 60000), "host": host, "noTimestamps": False}
        vid = video_id(url) if host == "youtube" else ""
        key = vid or f"lesson-{n:03d}"
        row["videoId"] = key
        txt = out_dir / f"{n:03d}-{safe(lesson['course'])[:24]}-{safe(lesson['title'])}.txt"
        raw = raw_dir / f"{key}.{args.lang}.json3"
        source = None
        if not raw.exists():
            if vid and yt_dlp is not None:
                got = fetch_json3(raw_dir, vid, args.lang, args.cookies_from_browser)
                source = "youtube" if got else None
            elif vid and yt_dlp is None:
                row.update(status="error", error="yt-dlp is not installed in this interpreter")
                return row
            if not raw.exists():
                ext = next((p for p in sorted(ext_dir.glob(f"{n:03d}.*")) if p.suffix.lower() in (".vtt", ".srt", ".txt")), None) if ext_dir.exists() else None
                if ext is not None:
                    events, has_ts = caption_text_to_events(ext.read_text(encoding="utf-8", errors="replace"), ext.suffix)
                    if events:
                        raw.write_text(json.dumps({"events": events}, ensure_ascii=False), encoding="utf-8")
                        row["noTimestamps"] = not has_ts
                        source = f"external:{ext.name}"
                elif host == "none" and len((lesson.get("body") or "").strip()) >= 200:
                    events, _ = caption_text_to_events(lesson["body"], "txt")
                    raw.write_text(json.dumps({"events": events}, ensure_ascii=False), encoding="utf-8")
                    row["noTimestamps"] = True
                    source = "lesson-body"
        else:
            source = "cached"
            row["noTimestamps"] = txt.exists() and "NO TIMESTAMPS" in txt.read_text(encoding="utf-8")[:400]
        if not raw.exists():
            if host == "youtube":
                row.update(status="error", error=f"no {args.lang} caption track for this video")
            else:
                row.update(status="unsupported-host",
                           error=f"host {host}: save a transcript as _external/{n:03d}.vtt (or .srt/.txt), then re-run; see references/02-transcripts.md")
            return row
        data = read_json(raw)
        full, segs = events_to_text(data)
        lines = [f"# {lesson['title']}", f"Course: {lesson['course']}", f"Source: {url or 'written lesson body'}",
                 f"Duration: {row['durationMin']} min", f"Transcript source: {source}"]
        if row["noTimestamps"]:
            lines.append("NO TIMESTAMPS: this source carries no timing; analysts use 0:00:00 for every t.")
        lines += ["", "## Transcript", "", full, "", "## Timestamped", ""] + [f"[{stamp(ms)}] {t}" for ms, t in segs]
        txt.write_text("\n".join(lines), encoding="utf-8")
        row.update(status="cached" if source == "cached" else "ok", file=txt.name, words=len(full.split()), source=source)
        return row

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(work, enumerate(lessons, start=1)))
    write_json(project / "transcripts_manifest.json", rows)
    ok = [r for r in rows if r["status"] in ("ok", "cached")]
    words = sum(r.get("words", 0) for r in ok)
    minutes_ok = sum(r["durationMin"] for r in ok)
    print(f"transcripts: {len(ok)}/{len(rows)}   words: {words:,}   video: {sum(r['durationMin'] for r in rows) / 60:.1f} h")
    if minutes_ok:
        print(f"words per minute: {words / minutes_ok:.0f} (roughly 130-220 is normal speech; far below means truncated or missing captions)")
    by_src: dict[str, int] = {}
    for r in ok:
        s = str(r.get("source", "")).split(":")[0]
        by_src[s] = by_src.get(s, 0) + 1
    print("by source:", by_src)
    for r in rows:
        if r["status"] not in ("ok", "cached"):
            print(f"  MISSING: L{r['n']:03d} {r['course']} / {r['title']} - {r['status']}: {r.get('error')}")
    if any(r["noTimestamps"] for r in ok):
        print("note: some lessons have no timestamps; watch segments for them will be vague")


if __name__ == "__main__":
    main()

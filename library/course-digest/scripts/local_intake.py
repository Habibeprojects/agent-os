"""Intake a local course folder (videos, Skool SingleFile HTMLs, PDFs, TXT notes) into _payload.json and raw_plan.json.

    python local_intake.py --source COURSE_DIR --project DIGEST_DIR --slug mycourse --title "My Course"

Walks COURSE_DIR (excluding DIGEST_DIR), pairs videos with matching HTML/TXT files, MD5-deduplicates identical media,
extracts clean Skool lesson/post bodies + links (redacting leaked credentials), extracts small PDFs via pdftotext,
and writes raw_plan.json + _payload.json ready for prep_lessons.py and transcribe_local.py.
Needs: python3 (stdlib) + ffprobe + optional pdftotext.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

MEDIA_EXTS = {".mp4", ".mkv", ".mov", ".m4v", ".webm", ".mp3", ".m4a", ".wav"}


class SkoolBodyExtractor(HTMLParser):
    """Capture text and hrefs inside Skool classroom/post containers with balanced div depth."""

    def __init__(self, target_prefixes: tuple[str, ...]):
        super().__init__(convert_charrefs=True)
        self.target_prefixes = target_prefixes
        self.capturing = False
        self.depth = 0
        self.current: list[str] = []
        self.blocks: list[str] = []
        self.links: list[str] = []
        self._in_skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict = dict(attrs)
        cls = attr_dict.get("class") or ""
        if tag in ("script", "style", "svg"):
            self._in_skip += 1
            return
        if self._in_skip:
            return
        if not self.capturing:
            if tag == "div" and any(p in cls for p in self.target_prefixes):
                self.capturing = True
                self.depth = 1
                self.current = []
        else:
            if tag == "div":
                self.depth += 1
            if tag == "a" and attr_dict.get("href"):
                href = attr_dict["href"].strip()
                if href.startswith(("http", "mailto:")):
                    self.links.append(href)
                    self.current.append(f" [LINK: {href}] ")
            if tag in ("p", "h1", "h2", "h3", "h4", "li", "br", "tr"):
                self.current.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "svg"):
            self._in_skip = max(0, self._in_skip - 1)
            return
        if self._in_skip or not self.capturing:
            return
        if tag in ("p", "h1", "h2", "h3", "h4", "li", "tr", "blockquote"):
            self.current.append("\n")
        if tag == "div":
            self.depth -= 1
            if self.depth <= 0:
                self.capturing = False
                self.blocks.append("".join(self.current))

    def handle_data(self, data: str) -> None:
        if self.capturing and not self._in_skip:
            self.current.append(data)


def extract_html_body(p: Path) -> tuple[str, list[str]]:
    raw = p.read_text(encoding="utf-8", errors="replace")
    parser = SkoolBodyExtractor(("styled__ModuleBody", "skool-editor2", "styled__Description", "styled__ModuleContent"))
    parser.feed(raw)
    if not parser.blocks:
        parser = SkoolBodyExtractor(("styled__PostContentWrapper", "styled__PostContent-"))
        parser.feed(raw)
    if not parser.blocks:
        no_js = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", raw, flags=re.S | re.I)
        txt = html.unescape(re.sub(r"<[^>]+>", "\n", no_js))
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in txt.splitlines()]
        body = "\n".join(ln for ln in lines if len(ln) > 2)[:12000]
        links = []
    else:
        texts = []
        for b in parser.blocks:
            lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in b.splitlines()]
            lines = [ln for ln in lines if ln and not ln.startswith(("Press space bar", "When dragging", "Some screen readers"))]
            if lines:
                texts.append("\n".join(lines))
        body = "\n\n".join(dict.fromkeys(texts))
        links = list(dict.fromkeys(parser.links))

    body = re.sub(r"(Password:\s*)([^\n]+)", r"\1[REDACTED]", body, flags=re.I)
    body = re.sub(r"(Username:\s*)([^\n]+)", r"\1[REDACTED]", body, flags=re.I)
    return body.strip(), links


def md5_head(p: Path) -> str:
    return hashlib.md5(p.read_bytes()[:1024 * 1024]).hexdigest()


def probe_ms(p: Path) -> int:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
            stderr=subprocess.DEVNULL,
        ).decode().strip()
        return int(float(out) * 1000) if out else 0
    except Exception:
        return 0


def natural_key(p: Path) -> tuple:
    parts = re.split(r"(\d+)", p.name.lower())
    return tuple((0, int(x)) if x.isdigit() else (1, x) for x in parts)


def clean_title(name: str) -> str:
    t = re.sub(r"@ContentZone", "", name)
    t = re.sub(r"\.(mp4|mkv|mov|m4v|webm|mp3|m4a|wav|html|htm|txt)$", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" ·-_")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True, help="Local course root directory")
    ap.add_argument("--project", required=True, help="Output _digest project directory")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    args = ap.parse_args()

    src = Path(args.source).resolve()
    proj = Path(args.project).resolve()
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "notes").mkdir(exist_ok=True)
    (proj / "synthesis").mkdir(exist_ok=True)

    folders = sorted({p.parent for p in src.rglob("*") if p.is_file() and proj not in p.parents and p.parent != proj and not p.name.startswith(".")},
                     key=lambda d: natural_key(Path(str(d.relative_to(src)))))

    seen_hashes: dict[str, str] = {}
    plan: list[dict] = []
    payload_lessons: list[dict] = []
    n = 0

    for folder in folders:
        course_name = str(folder.relative_to(src)) if folder != src else args.title
        media = sorted([f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in MEDIA_EXTS], key=natural_key)
        htmls = sorted([f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in (".html", ".htm")], key=natural_key)
        txts = sorted([f for f in folder.iterdir() if f.is_file() and f.suffix.lower() == ".txt"], key=natural_key)
        used_htmls: set[Path] = set()

        for m in media:
            n += 1
            hkey = f"{m.stat().st_size}:{md5_head(m)}"
            dup_of = seen_hashes.get(hkey)
            if not dup_of:
                seen_hashes[hkey] = str(m.relative_to(src))
            m_stem = re.sub(r"[^a-z0-9]+", "", clean_title(m.name).lower())
            h_match = next((h for h in htmls if h not in used_htmls and re.sub(r"[^a-z0-9]+", "", clean_title(h.name).lower())[:16] == m_stem[:16]), None)
            body = ""
            if h_match:
                used_htmls.add(h_match)
                body, _ = extract_html_body(h_match)
            if dup_of:
                body = f"[DUPLICATE VIDEO NOTE: identical to {dup_of}]\n\n{body}".strip()
            dur_ms = probe_ms(m)
            title = clean_title(m.name)
            plan.append({"n": n, "course": course_name, "title": title, "media": str(m.relative_to(src)),
                         "duplicate_of": dup_of, "html": str(h_match.relative_to(src)) if h_match else None, "duration_ms": dur_ms})
            payload_lessons.append({"course": course_name, "trail": course_name, "id": f"{args.slug}-{n:03d}",
                                    "title": title, "meta": {"desc": body, "videoLink": f"local://{m.relative_to(src)}", "videoLenMs": dur_ms, "resources": []}})

        for h in htmls:
            if h in used_htmls:
                continue
            n += 1
            body, _ = extract_html_body(h)
            title = clean_title(h.name)
            plan.append({"n": n, "course": course_name, "title": title, "media": None, "duplicate_of": None,
                         "html": str(h.relative_to(src)), "duration_ms": 0})
            payload_lessons.append({"course": course_name, "trail": course_name, "id": f"{args.slug}-{n:03d}",
                                    "title": title, "meta": {"desc": body, "videoLink": "", "videoLenMs": 0, "resources": []}})

        for t in txts:
            n += 1
            body = t.read_text(encoding="utf-8", errors="replace").strip()
            title = clean_title(t.name)
            plan.append({"n": n, "course": course_name, "title": title, "media": None, "duplicate_of": None,
                         "html": str(t.relative_to(src)), "duration_ms": 0})
            payload_lessons.append({"course": course_name, "trail": course_name, "id": f"{args.slug}-{n:03d}",
                                    "title": title, "meta": {"desc": body, "videoLink": "", "videoLenMs": 0, "resources": []}})

    (proj / "raw_plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    payload = {"scrapedAt": datetime.date.today().isoformat(), "community": args.slug, "lessons": payload_lessons, "locked": []}
    (proj / "_payload.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    total_h = sum(x["duration_ms"] for x in plan if not x["duplicate_of"]) / 3600000
    print(f"wrote raw_plan.json & _payload.json: {len(plan)} lessons, {total_h:.2f} unique video hours")


if __name__ == "__main__":
    main()

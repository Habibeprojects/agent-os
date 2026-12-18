"""Build a styled HTML page and PDF from a markdown deliverable.

No third-party dependencies. Markdown is rendered by a small built-in parser and
the PDF is produced by headless Edge/Chrome, which ships with Windows.

Usage:
    python build_doc.py lead-magnet.md --theme gumroad --title "..." --pdf
    python build_doc.py script/m1.md --theme teleprompter --wpm 150 --txt --speakable
    python build_doc.py --list-themes

Supported markdown: headings, paragraphs, bold/italic/strike/code, links, images,
ordered/unordered/nested lists, task lists, blockquotes, callouts
(`> [!NOTE] ...`), fenced code, tables, horizontal rules, footnote-free HTML
passthrough, and an explicit page break marker (`<!--pagebreak-->` or a line
containing only `+++`).

A theme may ship an optional `<theme>.js` beside `<theme>.css`; when present it
is inlined at the end of the body. Only themes that need behaviour have one.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = SKILL_ROOT / "assets" / "themes"

NON_SPOKEN_SECTIONS = ("production sidebar", "source ledger", "gaps", "references", "repurpose", "slides")

CALLOUT_LABELS = {
    "note": "Note",
    "tip": "Tip",
    "warning": "Warning",
    "important": "Important",
    "action": "Do this now",
    "example": "Example",
}


# --------------------------------------------------------------------------
# inline markdown
# --------------------------------------------------------------------------

def render_inline(text: str) -> str:
    placeholders: list[str] = []

    def stash(rendered: str) -> str:
        placeholders.append(rendered)
        return f"\x00{len(placeholders) - 1}\x00"

    # inline code first so nothing inside it is reinterpreted
    def code_sub(m: re.Match) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`]+)`", code_sub, text)

    # images before links (same bracket shape)
    def img_sub(m: re.Match) -> str:
        alt = html.escape(m.group(1), quote=True)
        src = html.escape(m.group(2), quote=True)
        return stash(f'<img src="{src}" alt="{alt}">')

    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", img_sub, text)

    def link_sub(m: re.Match) -> str:
        label = render_inline(m.group(1))
        href = html.escape(m.group(2), quote=True)
        return stash(f'<a href="{href}">{label}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link_sub, text)

    text = html.escape(text, quote=False)

    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    text = re.sub(r"==(.+?)==", r"<mark>\1</mark>", text)

    for i, rendered in enumerate(placeholders):
        text = text.replace(f"\x00{i}\x00", rendered)
    return text


def slugify(text: str) -> str:
    plain = re.sub(r"<[^>]+>", "", text)
    plain = re.sub(r"[^\w\s-]", "", plain).strip().lower()
    return re.sub(r"[\s_]+", "-", plain) or "section"


# --------------------------------------------------------------------------
# block markdown
# --------------------------------------------------------------------------

class Renderer:
    def __init__(self) -> None:
        self.out: list[str] = []
        self.toc: list[tuple[int, str, str]] = []
        self._slugs: dict[str, int] = {}

    def unique_slug(self, text: str) -> str:
        base = slugify(text)
        n = self._slugs.get(base, 0)
        self._slugs[base] = n + 1
        return base if n == 0 else f"{base}-{n}"

    def render(self, lines: list[str]) -> str:
        i = 0
        n = len(lines)
        while i < n:
            raw = lines[i]
            line = raw.rstrip()
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            # page break
            if stripped in ("<!--pagebreak-->", "+++"):
                self.out.append('<div class="pagebreak"></div>')
                i += 1
                continue

            # fenced code
            fence = re.match(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)\s*$", line)
            if fence:
                marker, lang = fence.group(1)[0] * 3, fence.group(2)
                body: list[str] = []
                i += 1
                while i < n and not re.match(rf"^\s*[{marker[0]}]{{3,}}\s*$", lines[i]):
                    body.append(lines[i])
                    i += 1
                i += 1
                cls = f' class="language-{html.escape(lang)}"' if lang else ""
                code = html.escape("\n".join(body))
                self.out.append(f"<pre><code{cls}>{code}</code></pre>")
                continue

            # horizontal rule
            if re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", line):
                self.out.append("<hr>")
                i += 1
                continue

            # heading
            head = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", line)
            if head:
                level = len(head.group(1))
                content = render_inline(head.group(2))
                slug = self.unique_slug(head.group(2))
                if level <= 3:
                    self.toc.append((level, head.group(2), slug))
                self.out.append(f'<h{level} id="{slug}">{content}</h{level}>')
                i += 1
                continue

            # table
            if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1]):
                i = self.render_table(lines, i)
                continue

            # blockquote / callout
            if re.match(r"^\s{0,3}>", line):
                block: list[str] = []
                while i < n and (re.match(r"^\s{0,3}>", lines[i]) or (block and lines[i].strip())):
                    block.append(re.sub(r"^\s{0,3}>\s?", "", lines[i]))
                    i += 1
                self.render_quote(block)
                continue

            # list
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", line):
                i = self.render_list(lines, i, base_indent=len(line) - len(line.lstrip()))
                continue

            # raw html passthrough
            if stripped.startswith("<") and not stripped.startswith("<!--"):
                block = []
                while i < n and lines[i].strip():
                    block.append(lines[i])
                    i += 1
                self.out.append("\n".join(block))
                continue

            # paragraph
            para: list[str] = []
            while i < n and lines[i].strip() and not re.match(
                r"^\s{0,3}(#{1,6}\s|>|[-*+]\s|\d+[.)]\s|`{3,}|~{3,})", lines[i]
            ) and lines[i].strip() not in ("<!--pagebreak-->", "+++"):
                para.append(lines[i].strip())
                i += 1
            if para:
                text = render_inline(" ".join(para).replace("  \n", "<br>"))
                self.out.append(f"<p>{text}</p>")
            else:
                i += 1
        return "\n".join(self.out)

    def render_quote(self, block: list[str]) -> None:
        first = block[0].strip() if block else ""
        callout = re.match(r"^\[!(\w+)\]\s*(.*)$", first)
        if callout:
            kind = callout.group(1).lower()
            # text on the marker line is the callout's own title, when present
            title = callout.group(2).strip()
            label = title or CALLOUT_LABELS.get(kind, callout.group(1).title())
            inner = Renderer().render(block[1:])
            self.out.append(
                f'<div class="callout callout-{html.escape(kind)}">'
                f"<div class=\"callout-label\">{render_inline(label)}</div>"
                f'<div class="callout-body">{inner}</div></div>'
            )
        else:
            inner = Renderer().render(block)
            self.out.append(f"<blockquote>{inner}</blockquote>")

    def render_table(self, lines: list[str], i: int) -> int:
        def cells(row: str) -> list[str]:
            row = row.strip()
            if row.startswith("|"):
                row = row[1:]
            if row.endswith("|"):
                row = row[:-1]
            return [c.strip() for c in re.split(r"(?<!\\)\|", row)]

        header = cells(lines[i])
        aligns = []
        for spec in cells(lines[i + 1]):
            left, right = spec.startswith(":"), spec.endswith(":")
            aligns.append("center" if left and right else "right" if right else "left")
        i += 2
        body: list[list[str]] = []
        while i < len(lines) and "|" in lines[i] and lines[i].strip():
            body.append(cells(lines[i]))
            i += 1

        def td(tag: str, value: str, idx: int) -> str:
            align = aligns[idx] if idx < len(aligns) else "left"
            return f'<{tag} style="text-align:{align}">{render_inline(value)}</{tag}>'

        head_html = "".join(td("th", c, k) for k, c in enumerate(header))
        rows_html = "".join(
            "<tr>" + "".join(td("td", c, k) for k, c in enumerate(row)) + "</tr>" for row in body
        )
        self.out.append(
            f'<div class="table-wrap"><table><thead><tr>{head_html}</tr></thead>'
            f"<tbody>{rows_html}</tbody></table></div>"
        )
        return i

    def render_list(self, lines: list[str], i: int, base_indent: int) -> int:
        first = re.match(r"^(\s*)([-*+]|\d+[.)])\s+", lines[i])
        assert first
        ordered = not first.group(2)[0] in "-*+"
        tag = "ol" if ordered else "ul"
        items: list[str] = []
        n = len(lines)

        while i < n:
            line = lines[i]
            if not line.strip():
                if i + 1 < n and re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i + 1]):
                    nxt_indent = len(lines[i + 1]) - len(lines[i + 1].lstrip())
                    if nxt_indent >= base_indent:
                        i += 1
                        continue
                break
            m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", line)
            if not m:
                break
            indent = len(m.group(1))
            if indent < base_indent:
                break
            if indent > base_indent:
                sub_html_start = len(self.out)
                i = self.render_list(lines, i, base_indent=indent)
                nested = "\n".join(self.out[sub_html_start:])
                del self.out[sub_html_start:]
                if items:
                    items[-1] += nested
                continue

            content = m.group(3)
            i += 1
            # continuation lines belonging to this item
            cont: list[str] = []
            while i < n and lines[i].strip() and not re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i]):
                cont_indent = len(lines[i]) - len(lines[i].lstrip())
                if cont_indent <= base_indent and re.match(r"^\s{0,3}(#{1,6}\s|>|`{3,})", lines[i]):
                    break
                cont.append(lines[i].strip())
                i += 1
            if cont:
                content = content + " " + " ".join(cont)

            task = re.match(r"^\[([ xX])\]\s*(.*)$", content)
            if task:
                checked = " checked" if task.group(1).lower() == "x" else ""
                items.append(
                    f'<li class="task"><input type="checkbox" disabled{checked}> '
                    f"{render_inline(task.group(2))}"
                )
            else:
                items.append(f"<li>{render_inline(content)}")

        body = "".join(item + "</li>" for item in items)
        self.out.append(f"<{tag}>{body}</{tag}>")
        return i


def markdown_to_html(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    renderer = Renderer()
    body = renderer.render(md.replace("\r\n", "\n").replace("\r", "\n").split("\n"))
    return body, renderer.toc


# --------------------------------------------------------------------------
# page assembly
# --------------------------------------------------------------------------

def list_themes() -> list[str]:
    return sorted(p.stem for p in THEME_DIR.glob("*.css") if not p.stem.startswith("_"))


def load_theme(name: str) -> str:
    path = THEME_DIR / f"{name}.css"
    if not path.exists():
        available = ", ".join(list_themes()) or "(none found)"
        raise SystemExit(f"Unknown theme '{name}'. Available: {available}")
    base = THEME_DIR / "_base.css"
    parts = [base.read_text(encoding="utf-8")] if base.exists() else []
    parts.append(path.read_text(encoding="utf-8"))
    return "\n\n".join(parts)


def load_theme_js(name: str) -> str:
    """Optional behaviour for a theme. Themes without a .js get nothing."""
    path = THEME_DIR / f"{name}.js"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def build_toc_html(toc: list[tuple[int, str, str]]) -> str:
    if not toc:
        return ""
    rows = []
    for level, text, slug in toc:
        if level == 1:
            continue
        rows.append(
            f'<li class="toc-l{level}"><a href="#{slug}">'
            f"<span>{html.escape(text)}</span></a></li>"
        )
    if not rows:
        return ""
    return '<nav class="toc"><h2>Contents</h2><ul>' + "".join(rows) + "</ul></nav>"


def build_cover(args: argparse.Namespace) -> str:
    if not (args.title or args.subtitle or args.author or args.logo):
        return ""
    parts = ['<header class="cover">']
    if args.logo:
        logo = Path(args.logo).resolve()
        parts.append(f'<img class="cover-logo" src="{html.escape(logo.as_uri(), quote=True)}" alt="">')
    if args.eyebrow:
        parts.append(f'<div class="cover-eyebrow">{html.escape(args.eyebrow)}</div>')
    if args.title:
        parts.append(f'<h1 class="cover-title">{render_inline(args.title)}</h1>')
    if args.subtitle:
        parts.append(f'<p class="cover-subtitle">{render_inline(args.subtitle)}</p>')
    meta = " · ".join(x for x in (args.author, args.date) if x)
    if meta:
        parts.append(f'<div class="cover-meta">{html.escape(meta)}</div>')
    parts.append("</header>")
    if args.cover_break:
        parts.append('<div class="pagebreak"></div>')
    return "\n".join(parts)


def build_page(args: argparse.Namespace, body: str, toc: list) -> str:
    css = load_theme(args.theme)
    overrides = []
    if args.accent:
        overrides.append(f"--accent: {args.accent};")
    if args.accent_soft:
        overrides.append(f"--accent-soft: {args.accent_soft};")
    if args.font:
        overrides.append(f"--font-body: {args.font};")
    override_css = f":root{{{''.join(overrides)}}}" if overrides else ""
    page = "Letter" if args.page_size.lower() == "letter" else "A4"
    override_css += f"\n@page{{size:{page};}}"
    if args.css:
        extra = Path(args.css).expanduser().resolve()
        if not extra.exists():
            raise SystemExit(f"--css file not found: {extra}")
        override_css += "\n/* --css " + extra.name + " */\n" + extra.read_text(encoding="utf-8", errors="replace")

    title = args.title or Path(args.input).stem
    footer = ""
    if args.footer:
        footer = f'<footer class="doc-footer">{render_inline(args.footer)}</footer>'

    theme_js = load_theme_js(args.theme)
    script = f"<script>\n{theme_js}\n</script>" if theme_js.strip() else ""

    return f"""<!doctype html>
<html lang="{html.escape(args.lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
{css}
{override_css}
</style>
</head>
<body data-wpm="{int(args.wpm)}">
<main class="doc">
{build_cover(args)}
{build_toc_html(toc) if args.toc else ""}
<article class="content">
{body}
</article>
{footer}
</main>
{script}
</body>
</html>
"""


# --------------------------------------------------------------------------
# plain text export
# --------------------------------------------------------------------------

def strip_inline_markdown(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)\s]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1", text)
    text = text.replace("`", "")
    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"\1", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"\1", text)
    text = re.sub(r"~~(.+?)~~", r"\1", text)
    text = re.sub(r"==(.+?)==", r"\1", text)
    return text


def strip_production_markers(text: str) -> str:
    """Remove what is not said out loud. Delivery cues survive."""
    text = re.sub(r"\[show:[^\]]*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[GAP:[^\]]*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[NEEDS VERIFY:[^\]]*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[cut\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[emphasis:\s*([^\]]*?)\s*\]", r"\1", text, flags=re.IGNORECASE)
    return text


def markdown_to_text(md: str, speakable: bool = False) -> str:
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)
    skip_level = 0

    while i < n:
        line = lines[i].rstrip()
        stripped = line.strip()

        head = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if head:
            level = len(head.group(1))
            title = strip_inline_markdown(head.group(2)).strip()
            # anchored: a beat titled "mind the gap" is not the GAPS section
            plain = re.sub(r"[^a-z ]+", " ", title.lower()).lstrip()
            if skip_level and level > skip_level:
                i += 1
                continue
            skip_level = 0
            if speakable and any(plain.startswith(key) for key in NON_SPOKEN_SECTIONS):
                skip_level = level
                i += 1
                continue
            if out and out[-1] != "":
                out.append("")
            out.append(title.upper() if level <= 2 else title)
            out.append("")
            i += 1
            continue

        if skip_level:
            i += 1
            continue

        fence = re.match(r"^\s*(`{3,}|~{3,})\s*[\w+-]*\s*$", line)
        if fence:
            marker = fence.group(1)[0]
            i += 1
            while i < n and not re.match(rf"^\s*[{marker}]{{3,}}\s*$", lines[i]):
                out.append(lines[i].rstrip())
                i += 1
            i += 1
            continue

        if not stripped:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        if stripped in ("<!--pagebreak-->", "+++") or stripped.startswith("<!--"):
            i += 1
            continue

        if speakable and re.match(r"^\s*([-*_])\s*(\1\s*){2,}$", line):
            i += 1
            continue

        # table separator rows carry nothing spoken
        if re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", line) and "|" in stripped:
            i += 1
            continue

        text = re.sub(r"^\s{0,3}>\s?", "", line)
        indent = "" if speakable else " " * (len(text) - len(text.lstrip()))
        text = text.strip()

        bullet = re.match(r"^([-*+]|\d+[.)])\s+(.*)$", text)
        body = bullet.group(2) if bullet else text
        if bullet:
            body = re.sub(r"^\[([ xX])\]\s*", "", body)
        elif "|" in body and body.startswith("|"):
            cells = [c.strip() for c in body.strip("|").split("|")]
            body = " - ".join(c for c in cells if c)

        if speakable:
            body = strip_production_markers(body)
        body = strip_inline_markdown(body).strip()
        if not body:
            i += 1
            continue

        if bullet:
            prefix = "- " if bullet.group(1)[0] in "-*+" else f"{bullet.group(1)} "
            body = prefix + body
        out.append((indent + body).rstrip())
        i += 1

    body = "\n".join(out)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return body + "\n"


# --------------------------------------------------------------------------
# pdf
# --------------------------------------------------------------------------

def find_browser(explicit: str | None) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() else None
    env = os.environ.get("COURSE_PDF_BROWSER")
    if env and Path(env).exists():
        return env
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    for name in ("msedge", "chrome", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def pdf_page_count(pdf: Path) -> int | None:
    try:
        data = pdf.read_bytes()
    except OSError:
        return None
    counts = [int(m.group(1)) for m in re.finditer(rb"/Count\s+(\d+)", data)]
    if counts:
        return max(counts)
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    return pages or None


def html_to_pdf(html_path: Path, pdf_path: Path, browser: str, timeout: int = 180) -> tuple[bool, str]:
    profile = Path(tempfile.mkdtemp(prefix="course_pdf_"))
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        f"--user-data-dir={profile}",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=10000",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "browser timed out while rendering the PDF"
    except OSError as exc:
        return False, f"could not launch browser: {exc}"
    finally:
        shutil.rmtree(profile, ignore_errors=True)

    # Chrome sometimes returns before the file is flushed
    for _ in range(20):
        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            return True, ""
        time.sleep(0.25)

    detail = (proc.stderr or proc.stdout or "").strip().splitlines()
    tail = detail[-1] if detail else f"exit code {proc.returncode}"
    return False, f"PDF not produced ({tail})"


# --------------------------------------------------------------------------

def parse_args(argv) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build a styled HTML/PDF document from markdown.")
    p.add_argument("input", nargs="?", help="Markdown file (or several, concatenated in order)")
    p.add_argument("--extra", nargs="*", default=[], help="Additional markdown files appended in order")
    p.add_argument("--output", help="Output HTML path. Defaults to <input>.html")
    p.add_argument("--theme", default="gumroad", help="Theme name (default: gumroad)")
    p.add_argument("--list-themes", action="store_true", help="List available themes and exit")
    p.add_argument("--pdf", action="store_true", help="Also render a PDF via headless Edge/Chrome")
    p.add_argument("--txt", action="store_true", help="Also write a plain-text export next to the HTML")
    p.add_argument("--speakable", action="store_true",
                   help="With --txt, keep only what is spoken aloud (drops production sections and cues)")
    p.add_argument("--wpm", type=int, default=140,
                   help="Spoken words per minute for the teleprompter theme and runtime estimates (default: 140)")
    p.add_argument("--browser", help="Path to Chrome/Edge binary for PDF rendering")
    p.add_argument("--page-size", default="a4", choices=["a4", "letter", "A4", "Letter"],
                   help="@page size for print/PDF (default a4)")
    p.add_argument("--css", help="Extra stylesheet inlined after the theme (a brand system)")
    p.add_argument("--title")
    p.add_argument("--subtitle")
    p.add_argument("--eyebrow", help="Small label above the title on the cover")
    p.add_argument("--author")
    p.add_argument("--date")
    p.add_argument("--footer", help="Footer line, markdown allowed")
    p.add_argument("--logo", help="Path to a logo image for the cover")
    p.add_argument("--accent", help="Override the theme accent color, e.g. '#ff6b35'")
    p.add_argument("--accent-soft", help="Override the theme's soft accent / tint color")
    p.add_argument("--font", help="Override the body font-family stack")
    p.add_argument("--lang", default="en")
    p.add_argument("--toc", action="store_true", help="Insert a table of contents from H2/H3")
    p.add_argument("--no-cover-break", dest="cover_break", action="store_false",
                   help="Keep the cover on the same page as the content")
    p.set_defaults(cover_break=True)
    return p.parse_args(argv)


def main(argv) -> int:
    args = parse_args(argv)

    if args.list_themes:
        for name in list_themes():
            print(name)
        return 0

    if not args.input:
        print(json.dumps({"status": "error", "error": "No input markdown file given"}))
        return 2

    src = Path(args.input).expanduser().resolve()
    if not src.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {src}"}))
        return 2

    chunks = [src.read_text(encoding="utf-8", errors="replace")]
    for extra in args.extra:
        ep = Path(extra).expanduser().resolve()
        if not ep.exists():
            print(json.dumps({"status": "error", "error": f"Not found: {ep}"}))
            return 2
        chunks.append('\n\n<!--pagebreak-->\n\n' + ep.read_text(encoding="utf-8", errors="replace"))

    if args.wpm < 40 or args.wpm > 400:
        print(json.dumps({"status": "error", "error": "--wpm must be between 40 and 400"}))
        return 2

    source_md = "\n\n".join(chunks)
    body, toc = markdown_to_html(source_md)
    page = build_page(args, body, toc)

    out_html = Path(args.output).expanduser().resolve() if args.output else src.with_suffix(".html")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page, encoding="utf-8")

    result = {
        "status": "ok",
        "html": str(out_html),
        "theme": args.theme,
        "page_size": "Letter" if args.page_size.lower() == "letter" else "A4",
        "brand_css": args.css,
        "words": len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", body))),
        "headings": len(toc),
    }

    if args.txt:
        text = markdown_to_text(source_md, speakable=args.speakable)
        out_txt = out_html.with_suffix(".txt")
        out_txt.write_text(text, encoding="utf-8")
        spoken = len(re.findall(r"[\w']+", text))
        result["txt"] = str(out_txt)
        result["txt_words"] = spoken
        result["txt_speakable"] = args.speakable
        result["runtime_minutes"] = round(spoken / args.wpm, 1)

    if args.pdf:
        browser = find_browser(args.browser)
        if not browser:
            result["pdf"] = None
            result["pdf_error"] = (
                "No Chrome/Edge found. Pass --browser <path> or set COURSE_PDF_BROWSER. "
                "HTML was written successfully."
            )
        else:
            pdf_path = out_html.with_suffix(".pdf")
            ok, err = html_to_pdf(out_html, pdf_path, browser)
            if ok:
                result["pdf"] = str(pdf_path)
                result["pdf_bytes"] = pdf_path.stat().st_size
                result["pdf_pages"] = pdf_page_count(pdf_path)
                result["browser"] = browser
            else:
                result["pdf"] = None
                result["pdf_error"] = err
                result["browser"] = browser

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

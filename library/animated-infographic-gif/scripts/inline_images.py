"""Inlines a page's local <img src="..."> files as data URIs, for previewing in a browser pane
that cannot load relative files from file:// pages.

Usage: python3 inline_images.py <page.html> [out.html]   (default: <page dir>/out/preview.html)
Needs: python3 (stdlib only).
"""
import base64
import mimetypes
import pathlib
import re
import sys

if len(sys.argv) < 2:
    sys.exit("usage: python3 inline_images.py <page.html> [out.html]")
page = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else page.parent / "out" / "preview.html"
html = page.read_text(encoding="utf-8")
missing = []


def inline(m):
    src = m.group(2)
    if re.match(r"^(data:|https?:|//)", src):
        return m.group(0)
    f = (page.parent / src).resolve()
    if not f.is_file():
        missing.append(src)
        return m.group(0)
    mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    data = base64.b64encode(f.read_bytes()).decode()
    return f'{m.group(1)}"data:{mime};base64,{data}"'


html2 = re.sub(r'(<img\b[^>]*?\bsrc=)"([^"]+)"', inline, html)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html2, encoding="utf-8")
print(f"{out}  {len(html2):,} chars")
if missing:
    print("MISSING:", ", ".join(missing))
    sys.exit(1)

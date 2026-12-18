#!/usr/bin/env python3
"""Compact Keywords page and site audit (standard library only).

Reads pages the way a crawler without JavaScript does, so it also exposes client-side
rendering problems (React/Vite SPAs that ship an empty <div id="root">).

  page  <url-or-file> [--keyword "..."]
        One page: keyword placement in the six spots (slug, title start, meta description
        start, H1, first sentence, first image alt), copy length, titles/meta lengths,
        indexability, canonical, Open Graph, hreflang, images.

  site  <root-url> [--max 150] [--layout site-layout.csv]
        Sitemap + link crawl from the homepage: status codes, redirects, noindex, missing or
        duplicate titles/meta/H1, click depth > 3, orphan pages (in sitemap, not linked),
        thin or JS-only pages, placeholder text. With --layout, checks each planned URL's
        keyword placement too.

Outputs audit.csv (columns match assets/site-audit.csv), audit-report.md and a JSON summary.
Thresholds are the course's rules of thumb, not Google rules.
"""
from __future__ import annotations

import argparse
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

from ck_common import emit, norm, read_csv, signature, slugify, write_csv

UA = "Mozilla/5.0 (compatible; CompactKeywordsAudit/1.0; +https://example.com)"
TITLE_MAX = 60          # ~600px desktop truncation; brand may be cut, keyword + benefit must fit
META_MIN, META_MAX = 120, 158   # course site-audit template range
THIN_WORDS = 150        # below this in raw HTML: thin, or content only appears after JavaScript
TARGET_WORDS = (250, 600)       # course: ~400-500 ideal, 250 can rank


# ------------------------------------------------------------------------------------------
class PageParser(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}
    CHROME = {"nav", "header", "footer", "aside"}  # site-wide menus, not page copy

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.lang = "", ""
        self.meta: dict[str, str] = {}
        self.links_rel: list[tuple[str, str, str]] = []  # rel, href, hreflang
        self.h1, self.h2, self.imgs, self.anchors = [], [], [], []
        self.paragraphs: list[str] = []
        self.text_parts: list[str] = []
        self.content_parts: list[str] = []
        self._chrome = 0
        self._skip = 0
        self._cap: str | None = None
        self._buf: list[str] = []
        self.module_scripts = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag in self.CHROME:
            self._chrome += 1
        if tag in self.SKIP:
            self._skip += 1
            if tag == "script" and a.get("type") == "module":
                self.module_scripts += 1
        if tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link":
            self.links_rel.append((a.get("rel", "").lower(), a.get("href", ""), a.get("hreflang", "")))
        elif tag == "img":
            self.imgs.append({"src": a.get("src", "") or a.get("data-src", ""), "alt": a.get("alt")})
        elif tag == "a" and a.get("href"):
            self.anchors.append(a["href"])
        if tag in {"title", "h1", "h2", "p"} and not self._skip:
            self._cap, self._buf = tag, []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag in self.CHROME and self._chrome:
            self._chrome -= 1
        if self._cap == tag:
            text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if tag == "title" and not self.title:
                self.title = text
            elif tag == "h1":
                self.h1.append(text)
            elif tag == "h2":
                self.h2.append(text)
            elif tag == "p" and text and not self._chrome:
                self.paragraphs.append(text)
            self._cap = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._cap:
            self._buf.append(data)
        if data.strip():
            self.text_parts.append(data)
            if not self._chrome:
                self.content_parts.append(data)

    @property
    def words(self) -> int:
        body = " ".join(self.text_parts).replace(self.title, " ", 1)
        return len(re.findall(r"\w+", body))

    @property
    def content_words(self) -> int:
        body = " ".join(self.content_parts).replace(self.title, " ", 1)
        return len(re.findall(r"\w+", body))

    @property
    def body_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text_parts))


# ------------------------------------------------------------------------------------------
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(NoRedirect)


def fetch(url: str, timeout: int = 20, max_hops: int = 5) -> dict:
    """GET with a manual redirect chain so 301 vs 302 is visible."""
    chain, current = [], url
    for _ in range(max_hops + 1):
        req = urllib.request.Request(current, headers={"User-Agent": UA, "Accept-Language": "en,fr;q=0.8,es;q=0.6"})
        try:
            resp = _opener.open(req, timeout=timeout)
            body = resp.read(3_000_000)
            charset = resp.headers.get_content_charset() or "utf-8"
            return {"url": url, "final_url": current, "status": resp.status, "chain": chain,
                    "headers": dict(resp.headers), "html": body.decode(charset, errors="replace")}
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                nxt = urllib.parse.urljoin(current, e.headers["Location"])
                chain.append(f"{e.code} -> {nxt}")
                current = nxt
                continue
            return {"url": url, "final_url": current, "status": e.code, "chain": chain, "headers": dict(e.headers or {}), "html": ""}
        except Exception as e:  # noqa: BLE001 - report any network failure as a row
            return {"url": url, "final_url": current, "status": 0, "chain": chain, "headers": {}, "html": "", "error": str(e)}
    return {"url": url, "final_url": current, "status": 0, "chain": chain, "headers": {}, "html": "", "error": "too many redirects"}


def load_local(path: str) -> dict:
    p = Path(path)
    return {"url": p.resolve().as_uri(), "final_url": p.resolve().as_uri(), "status": 200, "chain": [],
            "headers": {}, "html": p.read_text(encoding="utf-8", errors="replace")}


# ------------------------------------------------------------------------------------------
def starts_with_kw(text: str, kw: str, window: int = 0) -> bool:
    t, k = norm(text), norm(kw)
    if not k:
        return False
    if window:
        return k in " ".join(t.split()[: len(k.split()) + window])
    return t.startswith(k)


def analyse(res: dict, keyword: str = "", intended_url: str = "") -> dict:
    p = PageParser()
    try:
        p.feed(res.get("html", ""))
    except Exception:  # noqa: BLE001 - malformed HTML still gets a row
        pass
    url = intended_url or res["final_url"]
    local = res["final_url"].startswith("file:") and not intended_url
    path = urllib.parse.urlparse(url).path
    robots_meta = (p.meta.get("robots", "") + " " + p.meta.get("googlebot", "")).lower()
    xrobots = str(res.get("headers", {}).get("X-Robots-Tag", "")).lower()
    canonical = next((urljoin_safe(url, h) for r, h, _ in p.links_rel if "canonical" in r.split()), "")
    hreflangs = [f"{hl}:{h}" for r, h, hl in p.links_rel if "alternate" in r.split() and hl]
    desc = p.meta.get("description", "")
    words = p.words
    row = {
        "url": url,
        "status": res.get("status"),
        "redirects": " | ".join(res.get("chain", [])),
        "indexable": "no" if ("noindex" in robots_meta or "noindex" in xrobots) else "yes",
        "canonical": canonical,
        "lang": p.lang,
        "hreflang": ", ".join(hreflangs),
        "title": p.title,
        "title_len": len(p.title),
        "meta_description": desc,
        "meta_len": len(desc),
        "h1": p.h1[0] if p.h1 else "",
        "h1_count": len(p.h1),
        "h1_2": p.h1[1] if len(p.h1) > 1 else "",
        "h2_1": p.h2[0] if p.h2 else "",
        "h2_2": p.h2[1] if len(p.h2) > 1 else "",
        "word_count_raw_html": words,
        "content_words": p.content_words,
        "images": len(p.imgs),
        "images_missing_alt": sum(1 for i in p.imgs if i["alt"] is None or not i["alt"].strip()),
        "og_title": p.meta.get("og:title", ""),
        "og_description": p.meta.get("og:description", ""),
        "og_image": p.meta.get("og:image", ""),
        "keyword": keyword,
        "issues": "",
        "_anchors": p.anchors,
    }
    issues: list[str] = []
    ok_status = res.get("status") == 200
    if res.get("error"):
        issues.append(f"fetch error: {res['error']}")
    if res.get("status") and not ok_status:
        issues.append(f"HTTP {res['status']}")
    if any(c.startswith("302") or c.startswith("307") for c in res.get("chain", [])):
        issues.append("temporary redirect (302/307): use 301 for permanent moves")
    if ok_status:
        if not p.title:
            issues.append("missing <title>")
        elif len(p.title) > TITLE_MAX:
            issues.append(f"title {len(p.title)} chars: keyword + benefit must fit before ~{TITLE_MAX}")
        if not desc:
            issues.append("missing meta description")
        elif not META_MIN <= len(desc) <= META_MAX:
            issues.append(f"meta description {len(desc)} chars (aim {META_MIN}-{META_MAX})")
        if len(p.h1) == 0:
            issues.append("no H1")
        elif len(p.h1) > 1:
            issues.append(f"{len(p.h1)} H1s")
        if row["indexable"] == "no":
            issues.append("noindex: confirm this page should stay out of Google")
        if canonical and not local and canonical.rstrip("/") != url.rstrip("/"):
            issues.append(f"canonical points elsewhere ({canonical})")
        if words < THIN_WORDS:
            spa = p.module_scripts > 0 or any(k in res.get("html", "") for k in ('id="root"', "id='root'", 'id="app"'))
            issues.append(
                f"only {words} words in raw HTML" + (": content likely rendered by JavaScript (prerender/SSR needed)" if spa else ": thin page")
            )
        if not (p.meta.get("og:title") and p.meta.get("og:image")):
            issues.append("Open Graph title/image missing: WhatsApp and Facebook previews will be weak")
        if row["images_missing_alt"]:
            issues.append(f"{row['images_missing_alt']} images without alt text")
        if "lorem ipsum" in p.body_text.lower():
            issues.append("placeholder text 'lorem ipsum' found")
        if url.startswith("http://"):
            issues.append("page served over HTTP")

    if keyword and ok_status:
        first_para = next((t for t in p.paragraphs if len(t.split()) >= 5), p.paragraphs[0] if p.paragraphs else "")
        first_alt = next((i["alt"] for i in p.imgs if i["alt"]), "")
        if local and canonical:
            path = urllib.parse.urlparse(canonical).path  # built file: judge the slug it will be served at
        checks = {
            "slug": (not local or bool(canonical)) and (
                slugify(keyword) in slugify(path)
                or all(tok in slugify(path) for tok in slugify(keyword).split("-") if len(tok) > 2)),
            "title_start": starts_with_kw(p.title, keyword),
            "meta_start": starts_with_kw(desc, keyword, window=3),
            "h1": norm(keyword) in norm(" ".join(p.h1)),
            "first_sentence": starts_with_kw(first_para, keyword, window=4),
            "first_image_alt": norm(keyword) in norm(first_alt),
        }
        row.update({f"kw_{k}": "yes" if v else "no" for k, v in checks.items()})
        row["kw_placement_score"] = f"{sum(checks.values())}/6"
        occurrences = norm(p.body_text).count(norm(keyword))
        row["kw_occurrences"] = occurrences
        missing = [k for k, v in checks.items() if not v]
        if missing:
            issues.append("keyword missing from: " + ", ".join(missing))
        if occurrences > max(6, words // 60):
            issues.append(f"keyword repeated {occurrences}x: risk of over-optimisation, use natural variants")
        cw = p.content_words
        if cw and not TARGET_WORDS[0] <= cw <= TARGET_WORDS[1]:
            issues.append(f"{cw} content words outside nav/header/footer (compact pages: ~400-500; 250 can rank)")
    row["issues"] = "; ".join(issues)
    return row


def urljoin_safe(base: str, href: str) -> str:
    try:
        return urllib.parse.urljoin(base, href)
    except ValueError:
        return href


# ------------------------------------------------------------------------------------------
def sitemap_urls(root: str, limit: int) -> tuple[list[str], dict]:
    found: list[str] = []
    candidates = []
    robots = fetch(urllib.parse.urljoin(root, "/robots.txt"))
    for line in robots.get("html", "").splitlines():
        if line.lower().startswith("sitemap:"):
            candidates.append(line.split(":", 1)[1].strip())
    candidates += [urllib.parse.urljoin(root, "/sitemap.xml"), urllib.parse.urljoin(root, "/sitemap_index.xml")]
    seen = set()
    queue = deque(candidates)
    while queue and len(found) < limit:
        sm = queue.popleft()
        if sm in seen:
            continue
        seen.add(sm)
        res = fetch(sm)
        if res.get("status") != 200 or "<" not in res.get("html", ""):
            continue
        try:
            tree = ET.fromstring(res["html"].encode("utf-8", errors="ignore"))
        except ET.ParseError:
            continue
        tag = tree.tag.split("}")[-1]
        locs = [el.text.strip() for el in tree.iter() if el.tag.split("}")[-1] == "loc" and el.text]
        if tag == "sitemapindex":
            queue.extend(locs)
        else:
            found.extend(locs)
    return list(dict.fromkeys(found))[:limit], robots


def same_site(url: str, root: str) -> bool:
    a, b = urllib.parse.urlparse(url), urllib.parse.urlparse(root)
    return a.scheme in ("http", "https") and a.netloc.replace("www.", "") == b.netloc.replace("www.", "")


def clean(url: str) -> str:
    """Fetchable URL without fragment."""
    u = urllib.parse.urlparse(url)
    return urllib.parse.urlunparse((u.scheme, u.netloc, u.path or "/", "", u.query, ""))


def key(url: str) -> str:
    """Comparison key: ignores scheme, www, trailing slash and fragment, so the same page matches
    across sitemap, links and redirects."""
    u = urllib.parse.urlparse(url)
    path = u.path.rstrip("/") or "/"
    return u.netloc.lower().removeprefix("www.") + path + (f"?{u.query}" if u.query else "")


SKIP_EXT = re.compile(r"\.(jpg|jpeg|png|webp|gif|svg|pdf|zip|mp4|mp3|css|js|ico|xml|txt)$", re.I)


def crawl(root: str, limit: int, delay: float) -> tuple[dict[str, dict], dict[str, int]]:
    """BFS over <a href> links in raw HTML; returns analysed rows and click depth, both by key()."""
    rows: dict[str, dict] = {}
    depth: dict[str, int] = {key(root): 0}
    queue = deque([clean(root)])
    while queue and len(rows) < limit:
        url = queue.popleft()
        if key(url) in rows:
            continue
        res = fetch(url)
        final_k = key(res["final_url"])
        if final_k in rows:  # redirect landed on a page we already have
            continue
        depth.setdefault(final_k, depth.get(key(url), 0))
        row = analyse(res)
        rows[final_k] = row
        for href in row["_anchors"]:
            nxt = clean(urljoin_safe(res["final_url"], href))
            nk = key(nxt)
            if same_site(nxt, root) and not SKIP_EXT.search(urllib.parse.urlparse(nxt).path) and nk not in depth:
                depth[nk] = depth[final_k] + 1
                queue.append(nxt)
        time.sleep(delay)
    return rows, depth


def find_overlaps(rows: list[dict]) -> dict[str, list[str]]:
    """One keyword, one page (course: avoid "keyword arbitration", i.e. cannibalisation).

    Two same-language pages are flagged when they lead with the same phrase: the URL slug, the title
    head (text before ":", "|", a dash) or the H1 head share at least 2 meaningful words and at least
    75% of their words. Words used on >30% of pages (brand, city) are ignored. Homepage and URLs with
    query strings are skipped. Hub pages vs their children rarely match on all three, so review each
    flag: merge + 301, retarget one page, or differentiate the keyword.
    """
    live = [r for r in rows if r.get("status") == 200 and r.get("indexable") == "yes" and r.get("title")]
    live = [r for r in live if urllib.parse.urlparse(r["url"]).path.strip("/") and "?" not in r["url"]]

    def head(text: str) -> str:
        return re.split(r"\s[|:\u2014\u2013-]\s|[|:\u2014\u2013(]", text or "", maxsplit=1)[0]

    def words(text: str) -> set[str]:
        return {t for t in signature(text).split() if not t.isdigit()}

    def lang_of(r: dict) -> str:
        seg = urllib.parse.urlparse(r["url"]).path.strip("/").split("/")[0]
        return seg if len(seg) == 2 else (r.get("lang") or "")[:2] or "default"

    fields = {
        "slug": {r["url"]: words(urllib.parse.urlparse(r["url"]).path.rstrip("/").split("/")[-1].replace("-", " ")) for r in live},
        "title": {r["url"]: words(head(r["title"])) for r in live},
        "h1": {r["url"]: words(head(r.get("h1", ""))) for r in live},
    }
    for name, sets in fields.items():
        df = Counter(t for ts in sets.values() for t in ts)
        common = {t for t, n in df.items() if len(live) >= 5 and n > 0.3 * len(live)}
        fields[name] = {u: ts - common for u, ts in sets.items()}

    out: dict[str, list[str]] = {}
    for i, r1 in enumerate(live):
        for r2 in live[i + 1:]:
            if lang_of(r1) != lang_of(r2):
                continue
            for sets in fields.values():
                a, b = sets[r1["url"]], sets[r2["url"]]
                shared = a & b
                if len(shared) >= 2 and len(shared) / len(a | b) >= 0.75:
                    out.setdefault(key(r1["url"]), []).append(r2["url"])
                    out.setdefault(key(r2["url"]), []).append(r1["url"])
                    break
    return out


# ------------------------------------------------------------------------------------------
AUDIT_FIELDS = [
    "url", "status", "redirects", "indexable", "canonical", "lang", "hreflang", "click_depth", "in_sitemap",
    "linked_from_crawl", "title", "title_len", "meta_description", "meta_len", "h1", "h1_count", "h1_2", "h2_1",
    "h2_2", "word_count_raw_html", "content_words", "images", "images_missing_alt", "og_title", "og_description", "og_image",
    "keyword", "kw_placement_score", "kw_slug", "kw_title_start", "kw_meta_start", "kw_h1", "kw_first_sentence",
    "kw_first_image_alt", "kw_occurrences", "issues",
    # columns the owner/Claude fill during the cleanup (course site-audit template)
    "purpose", "delete_301_to", "new_slug", "new_title", "new_meta_description", "new_h1", "notes", "submitted_in_gsc",
]


def report(rows: list[dict], out: Path, title: str, extra: list[str]) -> None:
    issue_counter = Counter()
    for r in rows:
        for i in filter(None, (r.get("issues") or "").split("; ")):
            issue_counter[re.sub(r"\d+", "N", i.split(":")[0])] += 1
    md = [f"# {title}", "", *extra, "", "## Issue frequency", "", "| Issue | Pages |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in issue_counter.most_common()]
    md += ["", "## Pages with issues", ""]
    for r in rows:
        if r.get("issues"):
            score = f" · keyword {r['kw_placement_score']}" if r.get("kw_placement_score") else ""
            md.append(f"- **{r['url']}** (HTTP {r['status']}{score}): {r['issues']}")
    (out / "audit-report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    write_csv(out / "audit.csv", rows, AUDIT_FIELDS)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    pg = sub.add_parser("page")
    pg.add_argument("target", help="URL or local .html file")
    pg.add_argument("--keyword", default="")
    pg.add_argument("--url", default="", help="for a local file: the URL it will be published at (used for the slug check)")
    pg.add_argument("--out", default=".")
    st = sub.add_parser("site")
    st.add_argument("root")
    st.add_argument("--max", type=int, default=150)
    st.add_argument("--delay", type=float, default=0.3, help="seconds between crawl requests (be polite)")
    st.add_argument("--layout", help="site-layout.csv with url + keyword columns to check planned pages")
    st.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.mode == "page":
        res = load_local(args.target) if Path(args.target).exists() else fetch(args.target)
        row = analyse(res, args.keyword, args.url)
        row.pop("_anchors", None)
        report([row], out, f"Page audit: {row['url']}", [f"Keyword: `{args.keyword or '(none)'}`"])
        emit({k: row.get(k) for k in ("url", "status", "indexable", "title", "h1", "word_count_raw_html", "content_words",
                                       "kw_placement_score", "issues")} | {"outputs": [str(out / "audit.csv"), str(out / "audit-report.md")]})
        return

    root = args.root if args.root.startswith("http") else "https://" + args.root
    smap, robots = sitemap_urls(root, 50_000)
    crawled, depth = crawl(root, args.max, args.delay)
    smap_keys = {key(u): u for u in smap}
    # fetch sitemap URLs the link crawl never reached (orphans or JS-only links), within --max
    missing = [u for k, u in smap_keys.items() if k not in crawled][: max(0, args.max - len(crawled))]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for u, res in zip(missing, pool.map(fetch, missing)):
            crawled[key(u)] = analyse(res)

    if args.layout:
        for r in read_csv(args.layout):
            if r.get("url") and r.get("keyword"):
                u = clean(urljoin_safe(root, r["url"]))
                crawled[key(u)] = analyse(fetch(u), r["keyword"])

    overlap = find_overlaps(list(crawled.values()))

    rows = []
    titles = Counter(r["title"] for r in crawled.values() if r["title"] and r["status"] == 200)
    metas = Counter(r["meta_description"] for r in crawled.values() if r["meta_description"] and r["status"] == 200)
    h1s = Counter(r["h1"] for r in crawled.values() if r["h1"] and r["status"] == 200)
    for u, r in crawled.items():
        r.pop("_anchors", None)
        extra_issues = []
        d = depth.get(u)
        r["click_depth"] = "" if d is None else d
        r["in_sitemap"] = "yes" if u in smap_keys else "no"
        r["linked_from_crawl"] = "yes" if u in depth else "no"
        crawl_complete = len(depth) <= args.max  # every discovered link was visited
        if r["status"] == 200 and r["indexable"] == "yes":
            if d is None and u in smap_keys and crawl_complete:
                extra_issues.append("orphan: in sitemap but not reachable by links from the homepage (or links need JavaScript)")
            elif d is not None and d > 3:
                extra_issues.append(f"click depth {d}: keep money pages 2-3 clicks from the homepage")
            if smap and u not in smap_keys:
                extra_issues.append("indexable page missing from sitemap")
            if u in overlap:
                extra_issues.append("possible keyword overlap (pages competing) with: " + ", ".join(overlap[u][:3]))
            if titles[r["title"]] > 1:
                extra_issues.append("duplicate title")
            if metas[r["meta_description"]] > 1:
                extra_issues.append("duplicate meta description")
            if h1s[r["h1"]] > 1:
                extra_issues.append("duplicate H1")
        r["issues"] = "; ".join(filter(None, [r["issues"], *extra_issues]))
        rows.append(r)
    rows.sort(key=lambda r: (r["click_depth"] == "", r["click_depth"] if r["click_depth"] != "" else 99, r["url"]))

    robots_txt = robots.get("html", "")
    notes = [
        f"Root: {root} · pages analysed: {len(rows)} (limit {args.max}) · sitemap URLs found: {len(smap)}",
        f"robots.txt: HTTP {robots.get('status')}" + (" · lists a Sitemap" if "sitemap:" in robots_txt.lower() else " · no Sitemap line (add one)"),
        ("Link crawl finished: orphan check is complete." if len(depth) <= args.max else
         f"Link crawl stopped at --max {args.max} with {len(depth) - args.max}+ links unvisited: orphan and missing-page checks are partial; rerun with a higher --max."),
        "Word counts are from raw HTML (no JavaScript). Many pages under 150 words on a React/Vite site means Google and AI crawlers may not see the content without rendering.",
    ]
    if re.search(r"^\s*disallow:\s*/\s*$", robots_txt, re.I | re.M):
        notes.append("**robots.txt contains `Disallow: /`: check whether the whole site is blocked.**")
    report(rows, out, f"Site audit: {root}", notes)

    js_only = sum(1 for r in rows if "JavaScript" in r["issues"])
    emit({
        "root": root,
        "pages": len(rows),
        "sitemap_urls": len(smap),
        "status_counts": dict(Counter(str(r["status"]) for r in rows)),
        "orphans": sum(1 for r in rows if "orphan" in r["issues"]),
        "deep_pages": sum(1 for r in rows if "click depth" in r["issues"]),
        "js_rendered_suspects": js_only,
        "missing_meta": sum(1 for r in rows if "missing meta" in r["issues"]),
        "h1_problems": sum(1 for r in rows if "H1" in r["issues"]),
        "overlapping_pages": sum(1 for r in rows if "keyword overlap" in r["issues"]),
        "outputs": [str(out / "audit.csv"), str(out / "audit-report.md")],
    })


if __name__ == "__main__":
    main()

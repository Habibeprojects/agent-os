"""Read public pages with Playwright, politely, and save what an extractor returns as JSON.

Uses the installed Chrome or Edge (no Playwright browser download needed) with a throw-away profile,
so it never touches the user's own browser profile or logins. Read-only: it never clicks submit, never
logs in, and stops at the first block page.

    python scripts/pw_read.py urls.txt out.json --extract extract.js [--wait ".card"] [--pause 3] [--channel msedge] [--headed]

urls.txt     one URL per line (# comments allowed)
extract.js   a JS function body that returns JSON-able data for one page, e.g.
             return [...document.querySelectorAll('.card')].map(c => ({key: c.dataset.id, name: c.querySelector('h3')?.innerText}))
--wait       CSS selector to wait for before extracting (default: body)
--pause      seconds between pages, plus up to 1 s of jitter (default 3; never below 2)
--scroll N   scroll to the bottom N times (1.5 s apart) before extracting, for pages that load more on scroll
The extractor may be async (return a Promise); it is awaited.

Needs: pip install playwright   . No `playwright install` needed with --channel.
"""
import argparse
import json
import random
import sys
import tempfile
import time

BLOCK_SIGNS = ("just a moment", "verify you are human", "captcha", "access denied", "unusual traffic", "are you a robot")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls")
    ap.add_argument("out")
    ap.add_argument("--extract", required=True)
    ap.add_argument("--wait", default="body")
    ap.add_argument("--pause", type=float, default=3.0)
    ap.add_argument("--channel", default="msedge", choices=["msedge", "chrome"])
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--scroll", type=int, default=0)
    a = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
    except ImportError:
        sys.exit("pw_read: Playwright for Python is missing. Install it with: pip install playwright")

    urls = [u.strip() for u in open(a.urls, encoding="utf-8") if u.strip() and not u.startswith("#")]
    body = open(a.extract, encoding="utf-8").read()
    pause = max(2.0, a.pause)
    results, profile = [], tempfile.mkdtemp(prefix="pw-read-")

    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(profile, channel=a.channel, headless=not a.headed)
        except Exception as e:  # browser not found etc.
            sys.exit(f"pw_read: could not start {a.channel} ({e}). Try --channel chrome or --channel msedge.")
        page = ctx.new_page()
        for i, url in enumerate(urls, 1):
            entry = {"url": url}
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
                status = resp.status if resp else None
                entry["status"] = status
                text = (page.title() + " " + page.inner_text("body")[:2000]).lower()
                if status in (403, 429) or any(s in text for s in BLOCK_SIGNS):
                    entry["blocked"] = True
                    results.append(entry)
                    print(f"[{i}/{len(urls)}] STOP: {url} returned {status} or a challenge page. Not bypassing it; "
                          f"{len(results) - 1} pages saved before this.", file=sys.stderr)
                    break
                try:
                    page.wait_for_selector(a.wait, timeout=15000)
                except PWTimeout:
                    entry["warning"] = f"selector {a.wait!r} not found in 15 s"
                for _ in range(max(0, a.scroll)):
                    page.mouse.wheel(0, 4000)
                    page.wait_for_timeout(1500)
                entry["data"] = page.evaluate(f"async () => {{ {body} }}")
                n = len(entry["data"]) if isinstance(entry["data"], list) else 1
                print(f"[{i}/{len(urls)}] ok {status} {url} -> {n} item(s)")
            except Exception as e:
                entry["error"] = f"{type(e).__name__}: {str(e)[:200]}"
                print(f"[{i}/{len(urls)}] error {url}: {entry['error']}", file=sys.stderr)
            results.append(entry)
            if i < len(urls):
                time.sleep(pause + random.random())
        ctx.close()

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    rows = sum(len(r["data"]) for r in results if isinstance(r.get("data"), list))
    print(f"saved {len(results)} page result(s), {rows} list item(s) to {a.out}")


if __name__ == "__main__":
    main()

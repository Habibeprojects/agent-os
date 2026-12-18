#!/usr/bin/env python3
"""
Landing page pre-flight for Moroccan offers. Standard library only.

Reads the page as a phone would and reports what a buyer needs to see and what
the tracking needs to have. It reads HTML; it does not run JavaScript, so:
  * "pixel snippet present" does NOT prove events fire. Confirm in Events Manager
    Test Events (the Launcher does this in the browser).
  * pages built entirely by JavaScript may look empty here; use --html-file with
    the rendered HTML saved from the browser.

  python3 landing_audit.py --url https://shop.example.ma/serum --destination cod \
      --hook "بشرة مرطبة من أول استعمال" --price 199
  python3 landing_audit.py --html-file page.html --destination whatsapp --json
"""
import argparse
import difflib
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser

UA = ("Mozilla/5.0 (Linux; Android 13; SM-A546B) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
AR = re.compile(r"[؀-ۿ]")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.text = "", [], []
        self.inputs, self.links, self.imgs, self.forms = [], [], 0, 0
        self.html_attrs, self.viewport = {}, False
        self._stack, self._skip = [], 0
        self._title_done = False   # only the page <title>, not <title> tags inside SVG icons

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "html":
            self.html_attrs = a
        if tag == "meta" and (a.get("name") or "").lower() == "viewport":
            self.viewport = True
        if tag == "form":
            self.forms += 1
        if tag in ("input", "textarea", "select"):
            self.inputs.append(" ".join(str(a.get(k, "")) for k in ("type", "name", "id", "placeholder", "autocomplete")).lower())
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img":
            self.imgs += 1
        self._stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._title_done = True
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()

    def handle_data(self, data):
        d = data.strip()
        if not d or self._skip:
            return
        cur = self._stack[-1] if self._stack else ""
        if cur == "title":
            if not self._title_done:
                self.title += d
            return                     # never count title text as visible page text
        if "h1" in self._stack:
            self.h1.append(d)
        self.text.append(d)


def tokens(s):
    s = re.sub(r"[ً-ٟـ]", "", s.lower())
    s = re.sub(r"[إأآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return [w for w in re.findall(r"[\w؀-ۿ]+", s) if len(w) > 2]


def match_score(hook, candidates):
    ht = set(tokens(hook))
    best = 0.0
    for c in candidates:
        ct = set(tokens(c))
        overlap = len(ht & ct) / len(ht) if ht else 0
        seq = difflib.SequenceMatcher(None, " ".join(tokens(hook)), " ".join(tokens(c))).ratio()
        best = max(best, 0.6 * overlap + 0.4 * seq)
    return round(best * 100)


def audit(html, a, meta):
    pg = Page()
    pg.feed(html)
    text = " ".join(pg.text)
    low = html.lower()
    r = {**meta, "title": pg.title.strip(), "h1": [" ".join(pg.h1)][:1] if pg.h1 else [],
         "visible_text_chars": len(text), "images": pg.imgs, "forms": pg.forms,
         "lang": pg.html_attrs.get("lang"), "dir": pg.html_attrs.get("dir"),
         "checks": {}, "fail": [], "warn": []}
    c = r["checks"]
    c["mobile_viewport"] = pg.viewport
    c["pixel_snippet_present"] = any(k in low for k in ("fbq(", "fbevents.js", "connect.facebook.net"))
    c["pixel_events_in_html"] = sorted(set(re.findall(r"fbq\(\s*['\"]track['\"]\s*,\s*['\"](\w+)['\"]", html)))
    c["gtm_present"] = "googletagmanager.com" in low
    c["whatsapp_link"] = any(re.search(r"(wa\.me|api\.whatsapp\.com|whatsapp://)", l) for l in pg.links) or "wa.me/" in low
    c["tel_link"] = any(l.startswith("tel:") for l in pg.links)
    c["phone_field"] = any(re.search(r"tel|phone|telephone|mobile|هاتف|gsm", i) for i in pg.inputs)
    c["name_field"] = any(re.search(r"name|nom|الاسم", i) for i in pg.inputs)
    c["city_or_address_field"] = any(re.search(r"city|ville|address|adresse|مدين|عنوان", i) for i in pg.inputs)
    c["form_field_count"] = len([i for i in pg.inputs if not i.startswith(("hidden", "submit"))])
    c["price_visible"] = bool(re.search(r"\d[\d\s.,]*\s?(dh|dhs|mad|درهم|د\.م)", text, re.I))
    c["cod_mentioned"] = bool(re.search(r"(الدفع عند الاستلام|paiement [aà] la livraison|cash on delivery|khlas .{0,12}(tawsil|istilam))", text, re.I))
    c["delivery_info"] = bool(re.search(r"(التوصيل|livraison|delivery)", text, re.I))
    c["return_or_guarantee_info"] = bool(re.search(r"(الاسترجاع|الضمان|ضمان|retour|garantie|rembours|refund|guarantee)", text, re.I))
    c["arabic_content"] = bool(AR.search(text))

    if meta.get("status") and meta["status"] != 200:
        r["fail"].append(f"page returned HTTP {meta['status']}")
    if len(text) < 200:
        r["warn"].append("very little visible text in the HTML: the page may be built by JavaScript. "
                         "Re-run with --html-file using the rendered page.")
    if not pg.viewport:
        r["fail"].append("no mobile viewport tag: the page will look broken on phones")
    if meta.get("ttfb_ms") and meta["ttfb_ms"] > 2500:
        r["warn"].append(f"slow server response ({meta['ttfb_ms']} ms)")
    if meta.get("html_kb") and meta["html_kb"] > 1500:
        r["warn"].append(f"HTML alone is {meta['html_kb']} KB; heavy on mobile data")
    if not c["pixel_snippet_present"] and not c["gtm_present"]:
        r["fail"].append("no Meta pixel snippet and no tag manager found in the HTML")
    elif not c["pixel_snippet_present"]:
        r["warn"].append("pixel not in HTML; it may load through tag manager. Verify in Events Manager.")
    if c["arabic_content"] and (pg.html_attrs.get("dir") or "").lower() != "rtl" and 'dir="rtl"' not in low:
        r["warn"].append("Arabic text but no dir=\"rtl\": check alignment on a phone")
    if not c["price_visible"]:
        r["warn"].append("no price in dirhams found in the page text")

    d = a.destination
    if d == "cod":
        if not (pg.forms or c["phone_field"]):
            r["fail"].append("COD page without an order form or phone field")
        if not c["phone_field"]:
            r["warn"].append("no phone field detected: confirmation calls need a phone number")
        if c["form_field_count"] > 5:
            r["warn"].append(f"{c['form_field_count']} form fields: every extra field loses orders. "
                             "Name, phone, city is usually enough.")
        if not c["cod_mentioned"]:
            r["warn"].append("'pay on delivery' is not written on the page; it is the main trust line in Morocco")
        if not c["delivery_info"]:
            r["warn"].append("no delivery information (cities, delay, fee)")
    elif d == "whatsapp":
        if not c["whatsapp_link"]:
            r["fail"].append("no WhatsApp link found on the page")
    elif d == "leadgen":
        if not (pg.forms or c["phone_field"] or c["tel_link"] or c["whatsapp_link"]):
            r["fail"].append("no form, phone link or WhatsApp link: a lead has no way to reach you")
    elif d == "prepaid":
        if not c["return_or_guarantee_info"]:
            r["warn"].append("no return or guarantee information: card buyers look for it")

    if a.hook:
        cands = pg.h1 + ([pg.title] if pg.title else []) + pg.text[:12]
        r["message_match"] = match_score(a.hook, cands) if cands else 0
        if r["message_match"] < 35:
            r["warn"].append(f"message match {r['message_match']}/100: the top of the page does not repeat "
                             "the ad's promise. Rough word-overlap score; the Critic makes the final call.")
    if a.price is not None:
        nums = {float(x.replace(" ", "").replace(",", ".")) for x in
                re.findall(r"(\d[\d\s]{0,6}(?:[.,]\d{1,2})?)\s?(?:dh|dhs|mad|درهم)", text, re.I) if x.strip()}
        r["prices_found"] = sorted(nums)
        if nums and a.price not in nums:
            r["fail"].append(f"ad price {a.price:g} is not on the page (found {sorted(nums)}). "
                             "A price mismatch causes refusals and policy trouble.")
    r["status"] = "FAIL" if r["fail"] else ("WARN" if r["warn"] else "PASS")
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url"); p.add_argument("--html-file")
    p.add_argument("--destination", choices=["cod", "whatsapp", "leadgen", "prepaid"], default="cod")
    p.add_argument("--hook", help="the ad's main promise, to check the page repeats it")
    p.add_argument("--price", type=float, help="price shown in the ad, MAD")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    meta = {}
    if a.html_file:
        html = open(a.html_file, encoding="utf-8", errors="replace").read()
        meta = {"source": a.html_file}
    elif a.url:
        req = urllib.request.Request(a.url, headers={"User-Agent": UA, "Accept-Language": "ar-MA,fr-MA;q=0.9"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                ttfb = round((time.time() - t0) * 1000)
                raw = resp.read()
                meta = {"source": a.url, "final_url": resp.geturl(), "status": resp.status, "ttfb_ms": ttfb,
                        "html_kb": round(len(raw) / 1024), "https": resp.geturl().startswith("https://")}
                html = raw.decode(resp.headers.get_content_charset() or "utf-8", errors="replace")
        except Exception as e:
            out = {"source": a.url, "status": "FAIL", "fail": [f"page could not be loaded: {e}"], "warn": []}
            print(json.dumps(out, indent=2, ensure_ascii=False) if a.json else f"[FAIL] {out['fail'][0]}")
            sys.exit(2)
    else:
        sys.exit("error: provide --url or --html-file")
    r = audit(html, a, meta)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        print(f"\nLANDING PRE-FLIGHT [{r['status']}]  {meta.get('source')}")
        print(f"  title: {r['title'][:80]}\n  h1: {r['h1']}")
        for k, v in r["checks"].items():
            print(f"  {k.replace('_', ' '):28s} {v}")
        if "message_match" in r:
            print(f"  {'message match':28s} {r['message_match']}/100")
        for x in r["fail"]:
            print(f"  FAIL: {x}")
        for x in r["warn"]:
            print(f"  warn: {x}")
        print()
    sys.exit(2 if r["fail"] else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Search a local vault of proven AI image and video prompts (Nano Banana, GPT Image, Seedance).

  python3 vault.py fetch                       download or refresh the 3 source repos into the data folder
  python3 vault.py stats                       how many entries per source, data folder, last fetch
  python3 vault.py search WORDS [options]      ranked matches (id, kind, title, stability, prompt start)
      --kind image|video   --source nb|gi|sd   --min-stability N   --limit N (default 8)
  python3 vault.py show ID [ID ...]            full prompt, example images or video, source link, retest result

Data folder: $PROMPT_VAULT_DIR if set, else <skill>/data. Sources (MIT / CC BY, credit the creator):
  nb = github.com/ZeroLu/awesome-nanobanana-pro   (README.md)
  gi = github.com/ZeroLu/awesome-gpt-image        (README.md)
  sd = github.com/LearnPrompt/awesome-seedance    (data/cases.json, synced from goodcase.ai)
Reads files only: never runs code from the downloaded repos.
Needs: python3 3.9+ (stdlib only).
"""
import json
import os
import re
import shutil
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("PROMPT_VAULT_DIR") or SKILL / "data")
REPOS = {
    "nb": ("ZeroLu/awesome-nanobanana-pro", "awesome-nanobanana-pro"),
    "gi": ("ZeroLu/awesome-gpt-image", "awesome-gpt-image"),
    "sd": ("LearnPrompt/awesome-seedance", "awesome-seedance"),
}
SKIP_SECTIONS = re.compile(r"sponsor|table of contents|contents|contributing|resources|license|star history|why gpt|"
                           r"acknowledg|click here|related|faq|leaked", re.I)
PERSON = re.compile(r"\b(celebrit\w*|famous|real (person|people)|likeness|lookalike|look-alike|movie character|"
                    r"actor|actress|singer|rapper|influencer|president|footballer)\b", re.I)
TEXT_HEAVY = re.compile(r"\b(typograph\w*|headline|title text|caption|lettering|poster text|infographic|slogan|"
                        r"logo text|menu|label reading|text reads|text that says|words? \")", re.I)


def die(msg):
    sys.stderr.write(f"vault: {msg}\n")
    sys.exit(1)


# ---------- fetch ----------
def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    for key, (repo, name) in REPOS.items():
        url = f"https://codeload.github.com/{repo}/tar.gz/refs/heads/main"
        tmp = DATA / f".{name}.tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        tgz = DATA / f".{name}.tar.gz"
        try:
            with urllib.request.urlopen(url, timeout=300) as r, open(tgz, "wb") as f:
                shutil.copyfileobj(r, f)
            with tarfile.open(tgz) as t:
                members = []
                for m in t.getmembers():
                    parts = m.name.split("/", 1)
                    if len(parts) < 2 or not parts[1] or not (m.isfile() or m.isdir()):
                        continue  # skip the top folder, links and devices
                    if parts[1].startswith("/") or ".." in Path(parts[1]).parts:
                        continue
                    m.name = parts[1]
                    members.append(m)
                kw = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
                t.extractall(tmp, members=members, **kw)
        except Exception as e:  # keep the old copy when a download fails
            shutil.rmtree(tmp, ignore_errors=True)
            print(f"{key} {repo}: FAILED ({e}); kept the previous copy" if (DATA / name).exists()
                  else f"{key} {repo}: FAILED ({e}); no copy yet")
            continue
        finally:
            if tgz.exists():
                tgz.unlink()
        shutil.rmtree(DATA / name, ignore_errors=True)
        tmp.rename(DATA / name)
        n = sum(1 for _ in (DATA / name).rglob("*") if _.is_file())
        print(f"{key} {repo}: ok, {n} files")
    (DATA / "FETCHED").write_text(time.strftime("%Y-%m-%d %H:%M") + "\n")
    print(f"data folder: {DATA}")


# ---------- load ----------
def parse_readme(path, src):
    """Entries = '###' headings under a '##' category, with the first fenced block after a 'Prompt' line."""
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out, cat, cur, i = [], "", None, 0

    def close():
        if cur and cur["prompt"]:
            out.append(cur)

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("## "):
            close(); cur = None
            cat = re.sub(r"[#*\[\]()]|https?://\S+", "", ln[3:]).strip()
            cat = re.sub(r"^[^\w]+", "", cat).strip()
        elif ln.startswith("### "):
            close()
            title = re.sub(r"^\d+(\.\d+)*\.?\s*", "", ln[4:]).strip()
            skip = bool(SKIP_SECTIONS.search(cat) or SKIP_SECTIONS.search(title))
            cur = None if skip else {"source": src, "kind": "image", "category": cat, "title": title,
                                     "prompt": "", "images": [], "credit": "", "note": ""}
        elif cur is not None:
            for m in re.finditer(r'src="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)', ln):
                u = m.group(1) or m.group(2)
                if "badge" not in u and "shields.io" not in u:
                    cur["images"].append(u)
            if re.match(r"^\*[^*].*\*$", ln.strip()) and not cur["note"] and "Source" not in ln:
                cur["note"] = ln.strip().strip("*")
            sm = re.search(r"Source[^\[]*\[([^\]]*)\]\(([^)]+)\)", ln)
            if sm and not cur["credit"]:
                cur["credit"] = f"{sm.group(1)} {sm.group(2)}".strip()
            if ln.strip().startswith("```") and not cur["prompt"]:
                j, buf = i + 1, []
                while j < len(lines) and not lines[j].strip().startswith("```"):
                    buf.append(lines[j]); j += 1
                text = "\n".join(buf).strip()
                if len(text) > 3:  # some proven prompts are one line ("rare.jpg")
                    cur["prompt"] = text
                i = j
        i += 1
    close()
    for n, e in enumerate(out, 1):
        e["id"] = f"{src}-{n:03d}"
    return out


def load():
    if not DATA.exists():
        die(f"no data folder at {DATA}. Run: python3 {Path(__file__).name} fetch")
    entries = []
    entries += parse_readme(DATA / REPOS["nb"][1] / "README.md", "nb")
    entries += parse_readme(DATA / REPOS["gi"][1] / "README.md", "gi")
    cases = DATA / REPOS["sd"][1] / "data" / "cases.json"
    if cases.exists():
        d = json.loads(cases.read_text(encoding="utf-8"))
        for n, c in enumerate(d.get("cases", d if isinstance(d, list) else []), 1):
            if not c.get("promptFull"):
                continue
            rs = c.get("retestSummary") or {}
            latest = rs.get("latest") or {}
            entries.append({
                "id": f"sd-{n:04d}", "source": "sd", "kind": c.get("mediaType") or "video",
                "category": " ".join(c.get("tags") or []), "title": c.get("titleEn") or c.get("title") or c.get("slug"),
                "summary": c.get("summaryEn") or c.get("summary") or "", "prompt": c["promptFull"],
                "images": [u for u in (c.get("mediaUrl"), c.get("posterUrl")) if u],
                "credit": " ".join(x for x in (c.get("creator"), c.get("sourceUrl")) if x),
                "page": c.get("goodcaseUrl") or "", "models": c.get("models") or [],
                "stability": c.get("stabilityScore"), "verified": c.get("provenanceVerified"),
                "retest": f"{rs.get('runs', 0)} reruns, latest {latest.get('model', '-')}: {latest.get('verdict', '-')}"
                if rs else "", "note": ""})
    if not entries:
        die(f"data folder {DATA} has no readable sources (expected {', '.join(v[1] for v in REPOS.values())}). "
            f"Run: python3 {Path(__file__).name} fetch")
    return entries


def flags(e):
    f = []
    if PERSON.search(e["prompt"]) or PERSON.search(e["title"]):
        f.append("PERSON?")
    if TEXT_HEAVY.search(e["prompt"]):
        f.append("TEXT")
    return f


# ---------- commands ----------
def search(args):
    opts = {"--kind": None, "--source": None, "--min-stability": None, "--limit": "8"}
    words = []
    it = iter(args)
    for a in it:
        if a in opts:
            opts[a] = next(it, None)
            if opts[a] is None:
                die(f"{a} needs a value")
        else:
            words.append(a.lower())
    if not words:
        die("search needs words, e.g. search golden hour portrait --kind image")
    if opts["--source"] and opts["--source"] not in REPOS:
        die(f"--source must be one of {', '.join(REPOS)} (got {opts['--source']})")
    if opts["--kind"] and opts["--kind"] not in ("image", "video"):
        die(f"--kind must be image or video (got {opts['--kind']})")
    minst = int(opts["--min-stability"]) if opts["--min-stability"] else None
    # whole words, plurals allowed: "lamb" finds "lambs", not "Lamborghini"
    pats = [re.compile(r"(?<![\w])" + re.escape(w) + r"(s|es)?(?![\w])") for w in words]
    res = []
    for e in load():
        if opts["--kind"] and e["kind"] != opts["--kind"]:
            continue
        if opts["--source"] and e["source"] != opts["--source"]:
            continue
        if minst is not None and (e.get("stability") or 0) < minst:
            continue
        title = (e["title"] + " " + e.get("summary", "")).lower()
        cat, body = e["category"].lower(), e["prompt"].lower()
        hit, score = 0, 0
        for p in pats:
            t, c, b = len(p.findall(title)), len(p.findall(cat)), len(p.findall(body))
            if t or c or b:
                hit += 1
                score += 3 * t + 2 * c + min(b, 5)
        if hit:
            # title/tag hits weigh most; a long prompt repeating a word cannot outrank a focused one
            density = score / (1 + len(body) / 1500)
            res.append((hit, density, e.get("stability") or 0, e))
    # most words matched, then tested prompts (stability in steps of 10), then relevance
    res.sort(key=lambda r: (-r[0], -(r[2] // 10), -r[1]))
    lim = int(opts["--limit"])
    if not res:
        print(f"no match for: {' '.join(words)}. Try fewer or broader words (e.g. 'portrait', 'product', 'drone').")
        return
    print(f"{len(res)} matches for '{' '.join(words)}' (showing {min(lim, len(res))}, best first; "
          f"n/{len(words)} = words matched, stab = rerun stability)")
    for hit, score, st, e in res[:lim]:
        fl = " ".join(flags(e))
        stab = f" stab {e['stability']}" if e.get("stability") else ""
        start = re.sub(r"\s+", " ", e["prompt"])[:150]
        print(f"\n{e['id']} [{e['kind']}{stab}] {e['title']}  ({hit}/{len(words)} words){'  ' + fl if fl else ''}\n  {start}...")


def show(ids):
    if not ids:
        die("show needs one or more ids from search, e.g. show nb-012 sd-0153")
    byid = {e["id"]: e for e in load()}
    for i in ids:
        e = byid.get(i)
        if not e:
            near = [k for k in byid if k.startswith(i.split("-")[0])][:3]
            print(f"{i}: not found (ids look like {', '.join(near)})")
            continue
        print(f"=== {e['id']} | {e['kind']} | {e['title']}")
        print(f"source: {REPOS[e['source']][0]}  category: {e['category']}")
        if e.get("models"):
            print(f"models: {', '.join(e['models'])}")
        if e.get("stability") is not None:
            print(f"stability: {e['stability']}  verified source: {e.get('verified')}  {e.get('retest', '')}")
        if e.get("note") or e.get("summary"):
            print(f"note: {e.get('summary') or e['note']}")
        if flags(e):
            print(f"flags: {' '.join(flags(e))}  (PERSON? = may copy a real person; TEXT = relies on rendered text)")
        print(f"credit: {e['credit'] or '-'}")
        if e.get("page"):
            print(f"page: {e['page']}")
        for u in e["images"][:4]:
            print(f"example: {u}")
        print("--- prompt\n" + e["prompt"] + "\n")


def stats():
    es = load()
    for k, (repo, name) in REPOS.items():
        sub = [e for e in es if e["source"] == k]
        extra = ""
        if k == "sd":
            extra = f", {sum(1 for e in sub if e.get('stability'))} with a stability score"
        print(f"{k} {repo}: {len(sub)} entries{extra}")
    f = DATA / "FETCHED"
    print(f"data folder: {DATA}  last fetch: {f.read_text().strip() if f.exists() else 'unknown (copied in by hand)'}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "fetch":
        fetch()
    elif cmd == "search":
        search(rest)
    elif cmd == "show":
        show(rest)
    elif cmd == "stats":
        stats()
    else:
        die(f"unknown command '{cmd}'. Commands: fetch, stats, search, show")


if __name__ == "__main__":
    main()

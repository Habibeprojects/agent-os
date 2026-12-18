#!/usr/bin/env python3
"""
Checks the customer card, the ideas and the hooks before anything is produced.
It measures evidence and variety. It cannot tell a good idea from a bad one: the
owner, the Critic and the test do that.

  python3 insight_check.py customer --file 01_customer.json
  python3 insight_check.py ideas --file 02_ideas.json --customer 01_customer.json --brief 00_brief.json
  python3 insight_check.py hooks --file 03_copy.json [--ideas 02_ideas.json]

Add --json for machine output. Exit code 0 = no FAIL, 2 = at least one FAIL, 1 = a file cannot be read.
Needs: python3 (standard library only).
"""
import argparse
import itertools
import json
import re
import sys
import unicodedata

MOVES = ["analogy", "extreme", "consequence", "contest", "experiment", "time-shift", "object", "person",
         "overheard", "flip", "honest", "ritual", "answer", "place-swap"]
KILLS = ["swap", "cliche", "insight", "true", "breath", "glance", "offer", "taste"]
STOPS = ["recognition", "wrong", "tension", "laugh", "stake"]
GRADES = ["said", "counted", "seen", "guess"]
AWARENESS = ["unaware", "problem", "solution", "product", "ready"]
MIN_LONGLIST, MIN_MOVES, MIN_QUOTES, MIN_DOORS, MIN_STOP = 24, 8, 5, 3, 4
TWIN = 0.6          # shared words / all words: above this, two lines are one idea
SPEC_SHARE = 0.5    # more than this share of a concept's hooks being spec lines = a price list

MONTHS = (r"(january|february|march|april|june|july|august|september|october|november|december|"
          r"janvier|f[eé]vrier|mars|avril|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre|"
          r"يناير|فبراير|مارس|ابريل|ماي|يونيو|يوليوز|غشت|شتنبر|اكتوبر|نونبر|دجنبر)")
PRICE = re.compile(r"\d[\d\s.,]*\s*(dhs?|mad|dirhams?|eur|euros?|usd|درهم|دراهم)\b|[€$]\s*\d|\d\s*[€$]", re.I)
DATE = re.compile(rf"\d{{1,2}}\s*{MONTHS}|\d{{1,2}}/\d{{1,2}}", re.I)
DEPART = re.compile(r"الانطلاق|كتنطلق|كيهز|d[eé]part\b|d[eé]parts\b|d'o[uù] part|\bdeparture|\bleaving from\b", re.I)
NIGHTS = re.compile(r"(\d+|ليله|ليالي|جوج ليالي)\s*(nights?|nuits?|jours?|days?|ليالي|ايام|ليله)|\b(inclus|included)\b|داخل(?:ين|ه|ا)?\s*ف\s*الثمن", re.I)
PHONE = re.compile(r"(?:\+?212|\b0)[\s.-]?[5-7](?:[\s.-]?\d){8}\b")
LINK = re.compile(r"\S+@\S+\.\w+|(facebook|instagram)\.com/\S+", re.I)
DEMOGRAPHIC = re.compile(r"\b\d{2}\s*(-|–|to|à|a)\s*\d{2}\b")


def norm(t):
    t = unicodedata.normalize("NFKC", str(t or "")).lower()
    t = re.sub(r"[ً-ٰٕـ]", "", t)
    return re.sub(r"[إأآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه")


def words(t):
    return {w for w in re.findall(r"\w+", norm(t)) if len(w) > 2}


def alike(a, b):
    a, b = words(a), words(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def spec(line):
    """A spec line carries a price, a date, a departure, a nights count or 'included'."""
    n = norm(line)
    hits = [bool(rx.search(n)) for rx in (PRICE, DATE, DEPART, NIGHTS)]
    return any(hits)


class Report:
    def __init__(self):
        self.rows = []

    def add(self, level, msg):
        self.rows.append({"level": level, "message": msg})

    def need(self, cond, msg, level="FAIL"):
        if not cond:
            self.add(level, msg)
        return bool(cond)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print(f"error: cannot read {path}: {e}", file=sys.stderr)
        sys.exit(1)
    if not isinstance(data, dict):
        print(f"error: {path} must be a JSON object", file=sys.stderr)
        sys.exit(1)
    return data


def filled(v):
    return v not in (None, "", [], {}) and "|" not in str(v)


def check_customer(d, r):
    status = d.get("status")
    r.need(status in ("evidenced", "hypothesis"), "status must be 'evidenced' or 'hypothesis'")
    quotes = [q for q in d.get("quotes") or [] if filled(q.get("text"))]
    qids = {q.get("id") for q in quotes} | {c.get("id") for c in d.get("counts") or [] if filled(c.get("finding"))}
    for q in quotes:
        r.need(filled(q.get("source")), f"quote {q.get('id')} has no source")
    for where, blob in (("the file", json.dumps(d, ensure_ascii=False)),):
        r.need(not PHONE.search(blob) and not LINK.search(blob), f"a phone number, e-mail or profile link is in {where}: remove it")
    seen = {}
    for q in quotes:
        k = norm(q["text"])
        r.need(k not in seen, f"quotes {seen.get(k)} and {q.get('id')} are the same text")
        seen[k] = q.get("id")
    cards = d.get("customers") or []
    r.need(cards, "no customer card")
    r.need(len(cards) >= 2, "only one card: nothing was compared before choosing", "WARN")
    for c in cards:
        cid = c.get("id")
        r.need(filled(c.get("label")), f"{cid}: no label")
        if DEMOGRAPHIC.search(str(c.get("label") or "")):
            r.add("WARN", f"{cid}: the label is an age band; name the situation instead")
        r.need(c.get("awareness") in AWARENESS, f"{cid}: awareness must be one of {', '.join(AWARENESS)}")
        for f in ("moment", "want", "fear", "instead", "decides"):
            v = c.get(f) or {}
            if not r.need(filled(v.get("text")), f"{cid}: {f} is empty"):
                continue
            r.need(v.get("grade") in GRADES, f"{cid}: {f} needs a grade ({', '.join(GRADES)})")
            refs = v.get("quote_refs") or []
            missing = [x for x in refs if x not in qids]
            r.need(not missing, f"{cid}: {f} points at {', '.join(map(str, missing))}, which is not in quotes or counts")
            if v.get("grade") in ("said", "counted"):
                r.need(refs, f"{cid}: {f} is graded '{v['grade']}' but points at no quote or count")
    prim = next((c for c in cards if c.get("id") == d.get("primary")), None)
    r.need(prim, "primary does not name one of the cards")
    doors = [x for x in d.get("doors") or [] if filled(x.get("label"))]
    r.need(len(doors) >= MIN_DOORS, f"{len(doors)} doors; find at least {MIN_DOORS} different moments or people that stop this customer")
    for x in doors:
        did, refs = x.get("id"), x.get("quote_refs") or []
        r.need(x.get("grade") in GRADES, f"{did}: needs a grade ({', '.join(GRADES)})")
        r.need(filled(x.get("what_stops_them")), f"{did}: what_stops_them is empty")
        missing = [q for q in refs if q not in qids]
        r.need(not missing, f"{did}: points at {', '.join(map(str, missing))}, which is not in quotes or counts")
        r.need(refs or x.get("grade") not in ("said", "counted"), f"{did}: graded '{x.get('grade')}' but points at no quote or count")
    ins = d.get("insight") or {}
    sentence = str(ins.get("sentence") or "")
    if r.need(filled(sentence) and "..." not in sentence, "no insight sentence"):
        r.need(ins.get("refs"), "the insight points at no quote or count", "FAIL" if status == "evidenced" else "WARN")
        bad = [x for x in ins.get("refs") or [] if x not in qids]
        r.need(not bad, f"the insight points at {', '.join(map(str, bad))}, which does not exist")
    buyers = [q for q in quotes if "buyer" in str(q.get("from")) and "not yet" not in str(q.get("from"))]
    weak = [f for f in ("moment", "want", "fear") if ((prim or {}).get(f) or {}).get("grade") not in ("said", "counted")]
    if status == "evidenced":
        r.need(len(buyers) >= MIN_QUOTES, f"{len(buyers)} buyer quotes; 'evidenced' needs {MIN_QUOTES}. Set status to 'hypothesis' or read more")
        r.need(not weak, f"primary card: {', '.join(weak)} not supported by a quote or a count. Set status to 'hypothesis' or find it")
    elif status == "hypothesis":
        r.add("NOTE", "hypothesis: say so in the first line of Gate 2, and send the questions in to_ask")
        r.need(d.get("to_ask"), "a hypothesis needs questions in to_ask")
    r.need(d.get("category_cliches"), "category_cliches is empty: the idea step needs to know what to avoid")
    r.need(len(quotes) >= 15, f"{len(quotes)} quotes; aim for 15 or more", "WARN")


def check_ideas(d, r, customer, brief):
    long = [x for x in d.get("longlist") or [] if filled(x.get("line"))]
    r.need(len(long) >= MIN_LONGLIST, f"{len(long)} ideas in the longlist; write at least {MIN_LONGLIST}")
    for x in long:
        r.need(x.get("move") in MOVES, f"{x.get('id')}: unknown move '{x.get('move')}'")
        kb = x.get("killed_by")
        r.need(kb in (None, "") or kb in KILLS, f"{x.get('id')}: killed_by must be empty or one of {', '.join(KILLS)}")
    used = {x.get("move") for x in long} & set(MOVES)
    r.need(len(used) >= MIN_MOVES, f"{len(used)} moves used; use at least {MIN_MOVES}")
    doors = {x.get("id") for x in (customer or {}).get("doors") or [] if filled(x.get("label"))}
    for door in sorted(doors, key=str):
        n = sum(x.get("door") == door for x in long)
        r.need(n >= 3, f"{n} ideas in the longlist go through door {door}; write at least 3", "WARN")
    guessed = {x.get("id") for x in (customer or {}).get("doors") or [] if x.get("grade") == "guess"}
    for a, b in itertools.combinations(long, 2):
        if alike(a["line"], b["line"]) > TWIN:
            r.add("FAIL", f"{a.get('id')} and {b.get('id')} are the same idea in other words")
    r.need(long and any(x.get("killed_by") for x in long), "nothing was killed: the tests were not applied")

    chosen = d.get("set") or []
    r.need(3 <= len(chosen) <= 5, f"{len(chosen)} ideas in the set; pick 3 to 5")
    levels = [i.get("level") for i in chosen]
    r.need(levels.count("control") == 1, f"{levels.count('control')} controls; the set needs exactly one")
    r.need(levels.count("fresh") >= 1, "no fresh idea in the set")
    ideas = [i for i in chosen if i.get("level") != "control"]
    for field, what in (("door", "door"), ("emotion", "emotion")):
        vals = [norm(i.get(field)) for i in ideas if filled(i.get(field))]
        r.need(len(vals) == len(set(vals)), f"two ideas in the set share the same {what}: it will feel like one ad")
    r.need(len(ideas) < 2 or len({i.get("stop_by") for i in ideas}) > 1, "every idea in the set stops the thumb the same way (stop_by)")
    r.need(levels.count("brave") <= 1, "more than one brave idea: one at a time")
    quotes = {q.get("id"): q for q in (customer or {}).get("quotes") or []}
    qids = set(quotes) | {c.get("id") for c in (customer or {}).get("counts") or []}
    pids = {p.get("id") for p in (brief or {}).get("proof_list") or []}
    cliches = (customer or {}).get("category_cliches") or []
    killed = {x.get("id") for x in long if x.get("killed_by")}
    for i in chosen:
        iid, control = i.get("id"), i.get("level") == "control"
        need = ["name", "idea", "first_frame", "first_line", "offer_arrives", "format", "made_with", "test_teaches", "moment", "emotion"]
        if not control:
            need += ["turn", "could_go_wrong", "beats", "move", "door"]
        gaps = [f for f in need if not filled(i.get(f))]
        r.need(not gaps, f"{iid}: missing {', '.join(gaps)}")
        r.need(i.get("from") not in killed, f"{iid}: comes from {i.get('from')}, which was killed")
        if customer is not None:
            bad = [q for q in i.get("quote_refs") or [] if q not in qids]
            r.need(not bad, f"{iid}: quote {', '.join(map(str, bad))} is not in the customer file")
        if brief is not None:
            bad = [p for p in i.get("proof_refs") or [] if p not in pids]
            r.need(not bad, f"{iid}: proof {', '.join(map(str, bad))} is not in the brief")
        for q in i.get("quotes_shown") or []:
            r.need(q in quotes, f"{iid}: shows quote {q}, which is not in the customer file")
            if q in quotes and quotes[q].get("permission") not in ("public", "yes"):
                r.add("WARN", f"{iid}: shows quote {q} without the buyer's permission; ask before Gate 4")
        if control:
            r.need(i.get("proof_refs"), f"{iid}: the control carries no proof; plain is fine, generic is not")
            continue
        r.need(not doors or i.get("door") in doors, f"{iid}: door '{i.get('door')}' is not in the customer file")
        if i.get("door") in guessed:
            r.add("NOTE", f"{iid}: its door {i.get('door')} is a guess; say so at Gate 2")
        r.need(i.get("stop_by") in STOPS, f"{iid}: stop_by must be one of {', '.join(STOPS)}")
        frames = [f for f in i.get("frames_tried") or [] if filled(f)]
        r.need(len(frames) >= 3, f"{iid}: {len(frames)} first frames tried; write 3 different ones")
        for a, b in itertools.combinations(frames, 2):
            r.need(alike(a, b) <= TWIN, f"{iid}: two of the frames tried are the same picture reworded")
        t = i.get("frame_test") or {}
        stop = t.get("stop")
        if r.need(isinstance(stop, (int, float)), f"{iid}: no frame test result (section 7 of 15_idea_engine.md)"):
            r.need(stop >= MIN_STOP, f"{iid}: the first frame scored {stop} in the frame test; it needs {MIN_STOP}. New frame, or drop the idea")
            r.need(t.get("misread") is False, f"{iid}: the test reader misread the first frame")
            r.need(t.get("beat_rivals") is not False, f"{iid}: a rival's opening ranked above it")
            r.need(t.get("beat_rivals") is not None, f"{iid}: not compared with real rival pictures; tell the owner", "WARN")
        if t.get("judge") == "self":
            r.add("WARN", f"{iid}: the frame test was done by its own author; tell the owner it was not independent")
        if (customer or {}).get("status") == "hypothesis" and not i.get("quote_refs"):
            r.add("WARN", f"{iid}: stands on a guess; say so at Gate 2 and ask the owner for real buyer words")
        else:
            r.need(i.get("quote_refs"), f"{iid}: stands on no quote or count")
        r.need(not spec(i.get("first_line")), f"{iid}: the first line is a spec line (price, date, departure, nights). That is the control's job")
        for c in cliches:
            if alike(i.get("first_line"), c) > 0.5:
                r.add("WARN", f"{iid}: the first line is close to the category cliche '{c}'")
        r.need(len(i.get("stretches") or []) >= 3, f"{iid}: fewer than 3 stretches; it may be a one-off", "WARN")
        s = i.get("scores") or {}
        low = [k for k in ("insight", "clarity") if not isinstance(s.get(k), (int, float)) or s[k] < 3]
        r.need(not low, f"{iid}: {', '.join(low)} under 3 or not scored")
    for a, b in itertools.combinations(chosen, 2):
        diff = sum(1 for f in ("moment", "move", "emotion", "first_frame", "format")
                   if norm(a.get(f)) != norm(b.get(f)) and alike(a.get(f), b.get(f)) <= TWIN)
        r.need(diff >= 3, f"{a.get('id')} and {b.get('id')} differ in only {diff} of 5 (moment, move, emotion, first frame, format)")


def check_hooks(d, r, ideas):
    concepts = d.get("concepts") or []
    if not r.need(concepts, "no concepts in the copy file"):
        return
    level = {i.get("id"): i.get("level") for i in (ideas or {}).get("set") or []}
    total = specs = 0
    for c in concepts:
        cid = c.get("id")
        control = (c.get("level") or level.get(cid)) == "control"
        for v in c.get("variants") or []:
            hooks = [h if isinstance(h, str) else h.get("text", "") for h in v.get("hooks") or []]
            name = f"{cid} {v.get('language')}"
            if not r.need(hooks, f"{name}: no hooks"):
                continue
            n = sum(spec(h) for h in hooks)
            total += len(hooks)
            specs += n
            if not control:
                r.need(n / len(hooks) <= SPEC_SHARE, f"{name}: {n} of {len(hooks)} hooks are spec lines (price, date, departure, nights)")
            for a, b in itertools.combinations(hooks, 2):
                if alike(a, b) > TWIN:
                    r.add("FAIL", f"{name}: two hooks are the same line reworded")
    if total:
        r.add("NOTE", f"{specs} of {total} hooks are spec lines")
    if not any((c.get("level") or level.get(c.get("id"))) == "control" for c in concepts):
        r.add("WARN", "no concept is marked control")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("customer", "ideas", "hooks"):
        s = sub.add_parser(name)
        s.add_argument("--file", required=True)
        s.add_argument("--json", action="store_true")
        if name == "ideas":
            s.add_argument("--customer", required=True)
            s.add_argument("--brief", required=True)
        if name == "hooks":
            s.add_argument("--ideas")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    r, d = Report(), load(a.file)
    if a.cmd == "customer":
        check_customer(d, r)
    elif a.cmd == "ideas":
        check_ideas(d, r, load(a.customer), load(a.brief))
    else:
        check_hooks(d, r, load(a.ideas) if a.ideas else None)
    fails = sum(x["level"] == "FAIL" for x in r.rows)
    if a.json:
        print(json.dumps({"check": a.cmd, "status": "FAIL" if fails else "PASS", "findings": r.rows}, indent=2, ensure_ascii=False))
    else:
        for x in r.rows:
            print(f"{x['level']}: {x['message']}")
        print(f"[{'FAIL' if fails else 'OK'}] {a.cmd}: {fails} to fix"
              + ("" if fails else ". Evidence and variety only; whether it is good is for the owner and the test."))
    sys.exit(2 if fails else 0)


if __name__ == "__main__":
    main()

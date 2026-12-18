"""The credit ledger of one episode: spend.json beside episode.json, mirrored into PROGRESS.md.

Run:  python3 spend.py <episode.json>                          show what is spent against the limit
      python3 spend.py <episode.json> add <credits> "<what>"   a spend check_clip.py did not see (a take that was
                                                               charged but never downloaded, an edit, a test)
      python3 spend.py <episode.json> allow "<the user's words>"   the user's yes to go past 80% of the limit
check_clip.py adds one line per new take by itself. The limit is series.budget_credits in episode.json.
guard_spend.mjs (the skill's hook on Flow's generate tool), story_lint.py and make_prompts.py read this file.
Exit code 1 when 80% or more is spent and no "allow" is recorded. Stdlib only.
"""
import datetime
import json
import os
import sys


def load(root):
    p = os.path.join(root, "spend.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"entries": []}


def total(L):
    return sum(int(e.get("credits", 0)) for e in L.get("entries", []))


def note_progress(root, line):
    p = os.path.join(root, "PROGRESS.md")
    text = open(p, encoding="utf-8").read() if os.path.exists(p) else "# Progress\n\n## Spent\n"
    if "## Spent" not in text:
        text = text.rstrip("\n") + "\n\n## Spent\n"
    head, tail = text.split("## Spent", 1)
    body, sep, rest = tail.partition("\n## ")
    text = head + "## Spent" + body.rstrip("\n") + "\n" + line + "\n" + (("\n## " + rest) if sep else "")
    open(p, "w", encoding="utf-8").write(text)


def record(root, what, credits, budget=None, estimated=False):
    L = load(root)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    L["entries"].append({"at": now, "what": what, "credits": int(credits), "estimated": bool(estimated)})
    json.dump(L, open(os.path.join(root, "spend.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    spent = total(L)
    note_progress(root, f"- {now} {what}: {int(credits)} cr{' (estimate)' if estimated else ''}; total {spent}"
                        + (f" of {budget}" if budget else ""))
    return spent


def archived(root):
    """Credits in ledgers of older versions kept in sub-folders (_archive_v2/spend.json ...). A remake does not
    reset the money: they count against the same limit."""
    n = 0
    for d in os.scandir(root):
        p = os.path.join(d.path, "spend.json")
        if d.is_dir() and os.path.exists(p):
            n += total(json.load(open(p, encoding="utf-8")))
    return n


def status(root, budget):
    L = load(root)
    old = archived(root)
    spent = total(L) + old
    allow = L.get("allow_past_80")
    line = (f"(incl. {old} in archived versions) " if old else "") + f"spent {spent}" + (f" of {budget} credits ({100 * spent / budget:.0f}%)" if budget else " credits (no limit set)")
    stop = bool(budget) and spent >= 0.8 * budget and not allow
    return spent, stop, line


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ep = os.path.abspath(sys.argv[1])
    root = os.path.dirname(ep)
    budget = json.load(open(ep, encoding="utf-8")).get("series", {}).get("budget_credits")
    cmd = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "add":
        if len(sys.argv) < 5 or not sys.argv[3].lstrip("-").isdigit():
            sys.exit("usage: spend.py <episode.json> add <credits> \"<what>\"")
        record(root, sys.argv[4], int(sys.argv[3]), budget)
    elif cmd == "allow":
        if len(sys.argv) < 4 or not sys.argv[3].strip():
            sys.exit("usage: spend.py <episode.json> allow \"<the user's own words>\"")
        L = load(root)
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        L["allow_past_80"] = {"at": now, "words": sys.argv[3]}
        json.dump(L, open(os.path.join(root, "spend.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        note_progress(root, f"- {now} user allowed spending past 80%: \"{sys.argv[3]}\"")
    elif cmd:
        sys.exit(__doc__)
    L = load(root)
    for e in L["entries"]:
        print(f"{e['at']}  {e['credits']:>4} cr  {e['what']}{'  (estimate)' if e.get('estimated') else ''}")
    spent, stop, line = status(root, budget)
    print(line)
    if budget and spent > budget:
        print("OVER  the limit is passed: nothing more is generated without a new limit from the user")
    if stop:
        print("STOP  80% of the limit is spent. Tell the user what is left to make and what it costs; after their "
              "yes: spend.py <episode.json> allow \"<their words>\"")
    sys.exit(1 if stop else 0)


if __name__ == "__main__":
    main()

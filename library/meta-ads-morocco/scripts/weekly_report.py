#!/usr/bin/env python3
"""
Weekly report for the CLIENT: plain words, four numbers, what changed, what is next.
No internal names, no tool names, no jargon. The numbers come from two exports;
the two written sections come from the Analyst (a notes file), never from this script.

  python3 weekly_report.py --this week.csv --last last_week.csv --client "Atlas Quad" \
      --result-word "WhatsApp request" --lang fr --notes notes.md --out report.md

--this / --last   Ads Manager exports for this week and the week before (ad level).
--result-word     what one result is, in the client's words (singular).
--notes           markdown with two headings the Analyst wrote:  ## Changed   and   ## Next
                  Without it the report is marked DRAFT and must not be sent.
--currency        default MAD.

Needs: python3 (standard library only).
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decision_engine as de  # noqa: E402

TXT = {
    "en": {"title": "Weekly ads report", "period": "Week of", "spent": "Spent", "results": "{w}s received",
           "cost": "Cost per {w}", "vs": "vs last week", "top": "Ads that brought the most {w}s",
           "changed": "What we changed this week", "next": "Plan for next week", "ad": "Ad", "none": "none",
           "draft": "DRAFT - sections missing, do not send", "new": "new", "same": "no change",
           "todo": "(to be written by the analyst before sending)"},
    "fr": {"title": "Rapport hebdomadaire des publicités", "period": "Semaine du", "spent": "Dépensé",
           "results": "{w}s reçues", "cost": "Coût par {w}", "vs": "vs semaine précédente",
           "top": "Les publicités qui ont apporté le plus de {w}s", "changed": "Ce que nous avons changé cette semaine",
           "next": "Plan pour la semaine prochaine", "ad": "Publicité", "none": "aucune",
           "draft": "BROUILLON - sections manquantes, ne pas envoyer", "new": "nouveau", "same": "stable",
           "todo": "(à rédiger par l'analyste avant envoi)"},
}


def totals(rows):
    s, n = sum(r["spend"] for r in rows), sum(r["results"] for r in rows)
    return s, n, (s / n if n else None)


def delta(now, before, t, lower_is_better=False):
    if before in (None, 0) or now is None:
        return t["new"]
    ch = 100.0 * (now - before) / before
    if abs(ch) < 1:
        return t["same"]
    return f"{ch:+.0f}%"


def section(notes, heading):
    m = re.search(rf"^##\s*{heading}\s*\n(.*?)(?=^##\s|\Z)", notes, re.S | re.M | re.I)
    return m.group(1).strip() if m and m.group(1).strip() else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--this", required=True)
    p.add_argument("--last", required=True)
    p.add_argument("--client", required=True)
    p.add_argument("--week-of", default="", help="first day of the week, as the client writes dates")
    p.add_argument("--result-word", default="result")
    p.add_argument("--lang", choices=sorted(TXT), default="fr")
    p.add_argument("--currency", default="MAD")
    p.add_argument("--notes")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--map", default="")
    p.add_argument("--out")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    t, w, cur = dict(TXT[a.lang]), a.result_word, a.currency
    for k in ("results", "cost", "top"):          # a label that starts with the result word still gets a capital
        s = t[k].format(w=w)
        t[k] = (s[:1].upper() + s[1:]).replace("{", "{{").replace("}", "}}")
    now, _ = de.load_rows(a.this, de.parse_map(a.map))
    old, _ = de.load_rows(a.last, de.parse_map(a.map))
    (s1, n1, c1), (s0, n0, c0) = totals(now), totals(old)
    notes = Path(a.notes).read_text(encoding="utf-8") if a.notes else ""
    changed, nxt = section(notes, "Changed"), section(notes, "Next")
    draft = not (changed and nxt)

    L = [f"# {t['title']} - {a.client}"]
    if draft:
        L.append(f"**{t['draft']}**")
    if a.week_of:
        L.append(f"{t['period']} {a.week_of}")
    L += ["", f"| | | {t['vs']} |", "|---|---|---|",
          f"| {t['spent']} | {s1:.0f} {cur} | {delta(s1, s0, t)} |",
          f"| {t['results'].format(w=w)} | {n1:g} | {delta(n1, n0, t)} |",
          f"| {t['cost'].format(w=w)} | {f'{c1:.0f} {cur}' if c1 else '-'} | {delta(c1, c0, t)} |", "",
          f"## {t['top'].format(w=w)}", ""]
    best = [r for r in sorted(now, key=lambda r: -r["results"]) if r["results"] > 0][:a.top]
    if best:
        L += [f"| {t['ad']} | {t['results'].format(w=w)} | {t['cost'].format(w=w)} |", "|---|---|---|"]
        L += [f"| {r['name'].replace('|', '-')} | {r['results']:g} | {r['spend'] / r['results']:.0f} {cur} |" for r in best]
    else:
        L.append(t["none"])
    L += ["", f"## {t['changed']}", "", changed or t["todo"], "", f"## {t['next']}", "", nxt or t["todo"], ""]
    md = "\n".join(L)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        print(f"{'DRAFT ' if draft else ''}report written to {a.out}")
    else:
        print(md)
    if draft:
        print("warning: DRAFT. Add --notes with '## Changed' and '## Next' before this goes to the client.", file=sys.stderr)


if __name__ == "__main__":
    main()

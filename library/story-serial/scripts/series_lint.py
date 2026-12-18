"""Check the five-episode plan (series.json), and every written episode against it.

Run:  python3 series_lint.py <series.json> [<episode.json> ...] [--lock]
series.json is written at Stage 3, endings first, before any script (fields: references/episode-schema.md).
With episode files it also checks continuity: each episode opens on the answer to the last cliffhanger, the cliffhanger
kind matches the plan, the planted prop is in the episodes that plant, flip and pay it off, no episode before the last
says the payoff_words, and the cast, language and shape are the same in every episode.
--lock (only after the user says yes to the map) writes series.lock; from then on any change to the map FAILS.
Exit code 1 on errors. Stdlib only.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story_lint import CLIFF_KINDS, SHAPES, SLOP_NAMES, SLOP_WORDS, words  # noqa: E402

ROLES = {1: "hook and rule: the hardest question of the series is asked here",
         2: "wrong solution: the hero's first fix closes a trap",
         3: "midpoint reversal: the hero now looks guilty, or the goal turns out to be the wrong one",
         4: "lowest point: the prop changes meaning and a clock starts",
         5: "need over want: the prop pays off and the cost is shown"}
CAST_LOCK = ("name", "look", "short", "video_short", "voice", "pitch_band", "tts_voice")


def lint_series(P):
    err, warn = [], []
    for k in ("title", "language", "shape", "premise", "known_situation", "contrast", "viewer_job"):
        if not P.get(k):
            err.append(f"{k} is missing")
    if P.get("shape") and P["shape"] not in SHAPES:
        err.append(f"shape must be one of {sorted(SHAPES)}")
    if not P.get("promise"):
        err.append("promise is missing: the big question of the whole series in one line (will she pay the debt? "
                   "who stole the crystal?). It is shown in episode 1, never hidden")
    irony = 0
    for e in P.get("episodes") or []:
        k = e.get("knows") or {}
        miss = [x for x in ("audience", "hero", "opponent") if not k.get(x)]
        if miss:
            err.append(f"episode {e.get('n')}: knows.{'/'.join(miss)} missing: what the audience, the hero and the "
                       "opponent each know at the end of the episode (the information gap drives the suspense)")
        elif k["audience"].strip().casefold() != k["hero"].strip().casefold():
            irony += 1
    if P.get("episodes") and irony == 0:
        warn.append("in no episode does the audience know more than the hero: give them a secret the hero does not "
                    "have (dramatic irony), so every scene asks 'when will he find out?'")
    if P.get("episodes") and not P.get("payoff_words"):
        err.append("payoff_words is missing: 2-4 words of the final payoff, in the series language (what episode 5 "
                   "shows: e.g. the gift that calms the beast). No earlier episode may use them")
    if words(P.get("premise")) > 25:
        err.append(f"premise is {words(P.get('premise'))} words: one line of 25 words or fewer that raises a "
                   "question without help")
    low = " ".join(str(P.get(k) or "") for k in ("title", "title_en", "premise")).casefold()
    slop = [w for w in SLOP_NAMES + SLOP_WORDS if re.search(rf"\b{w}\b", low)]
    if slop:
        warn.append(f"{slop} in the title or premise: these mark machine-written fiction")
    sp = P.get("spine") or {}
    for k in ("hero", "want", "need", "opponent", "opponent_logic", "cost"):
        if not sp.get(k):
            err.append(f"spine.{k} is missing")
    if words(sp.get("opponent_logic")) > 12:
        err.append(f"spine.opponent_logic is {words(sp.get('opponent_logic'))} words: the opponent's reason, as "
                   "they would say it, in 12 words or fewer")
    if sp.get("want") and sp.get("want") == sp.get("need"):
        err.append("spine.want and spine.need are the same: the want is what the hero chases, the need is what "
                   "they must accept to get out")

    eps = P.get("episodes") or []
    if [e.get("n") for e in eps] != [1, 2, 3, 4, 5]:
        err.append("episodes must list n = 1, 2, 3, 4, 5 in order")
        return err, warn
    kinds = []
    for e in eps:
        n = e["n"]
        for k in ("question", "turn"):
            if not e.get(k):
                err.append(f"episode {n}: {k} is missing ({'the one question this episode asks' if k == 'question' else 'the reversal near 60%, in one line'})")
        if n > 1 and not e.get("opens_on"):
            err.append(f"episode {n}: opens_on is missing (the answer to episode {n - 1}'s cliffhanger, shown in the "
                       "first 6-8 s)")
        if n < 5:
            c = e.get("cliffhanger") or {}
            if c.get("kind") not in CLIFF_KINDS:
                err.append(f"episode {n}: cliffhanger.kind must be one of {list(CLIFF_KINDS)}")
            else:
                kinds.append(c["kind"])
            for k in ("moment", "new_problem"):
                if not c.get(k):
                    err.append(f"episode {n}: cliffhanger.{k} is missing"
                               + (" (what is now at stake that was not before; holding the old question for one "
                                  "more episode is not a cliffhanger)" if k == "new_problem" else ""))
            if e.get("ending"):
                err.append(f"episode {n}: only episode 5 has an ending")
        else:
            if not e.get("ending"):
                err.append("episode 5: ending is missing (what the last picture shows, every thread closed)")
            if e.get("cliffhanger"):
                err.append("episode 5 ends the story: no cliffhanger")
    dup = sorted({k for k in kinds if kinds.count(k) > 1})
    if dup:
        err.append(f"cliffhanger kind(s) {dup} are used twice: the four cliffhangers must be four different kinds "
                   f"(planned: {kinds})")

    prop = P.get("prop") or {}
    for k in ("name", "word", "plant", "flip", "payoff"):
        if not prop.get(k):
            err.append(f"prop.{k} is missing")
    if all(isinstance(prop.get(k), int) for k in ("plant", "flip", "payoff")):
        if not prop["plant"] < prop["flip"] < prop["payoff"]:
            err.append("prop: plant, flip and payoff must be three episodes in that order")
        if prop["plant"] != 1:
            warn.append("prop.plant is not episode 1: a prop seen late reads as a trick, plant it in episode 1")
        if prop["payoff"] != 5:
            warn.append("prop.payoff is not episode 5: the planted prop is what the ending turns on")
    threads = P.get("threads") or []
    if not threads:
        err.append("threads is empty: list every open question with the episode that opens it and the one that closes it")
    for t in threads:
        if not (t.get("id") and isinstance(t.get("opens"), int)):
            err.append(f"thread {t}: needs id and opens")
        elif not isinstance(t.get("closes"), int):
            err.append(f"thread '{t['id']}' never closes: episode 5 leaves nothing open")
        elif not t["opens"] <= t["closes"] <= 5:
            err.append(f"thread '{t['id']}': closes must be an episode from {t['opens']} to 5")
    return err, warn


def lint_episodes(P, paths):
    err, warn = [], []
    prop = P.get("prop") or {}
    plan = {e.get("n"): e for e in P.get("episodes") or []}
    first_cast = None
    for path in paths:
        E = json.load(open(path, encoding="utf-8"))
        S, clips = E.get("series", {}), E.get("clips") or []
        n = S.get("episode")
        tag = f"episode {n} ({os.path.basename(os.path.dirname(os.path.abspath(path)))})"
        if n not in plan:
            err.append(f"{tag}: series.episode is not 1-5")
            continue
        if S.get("shape") != P.get("shape"):
            err.append(f"{tag}: series.shape is '{S.get('shape')}', the series plan says '{P.get('shape')}'")
        if S.get("language") != P.get("language"):
            err.append(f"{tag}: series.language is '{S.get('language')}', the series is locked to '{P.get('language')}'")
        if not clips:
            err.append(f"{tag}: no clips")
            continue
        kind = clips[-1].get("cliffhanger_kind")
        want = (plan[n].get("cliffhanger") or {}).get("kind")
        if n < 5 and kind != want:
            err.append(f"{tag}: the last clip's cliffhanger_kind is '{kind}', the plan says '{want}'")
        text = " ".join([c.get("still") or "" for c in clips]
                        + [r.get("line") or "" for c in clips for r in c.get("timeline", [])]
                        + [r.get("action") or "" for c in clips for r in c.get("timeline", [])]).casefold()
        if n in (prop.get("plant"), prop.get("flip"), prop.get("payoff")) and prop.get("word"):
            if str(prop["word"]).casefold() not in text:
                job = {prop.get("plant"): "plants", prop.get("flip"): "flips", prop.get("payoff"): "pays off"}[n]
                err.append(f"{tag}: this episode {job} the prop, but '{prop['word']}' is in no line, action or "
                           "still. Put it on screen")
        cast = {cid: {k: c.get(k) for k in CAST_LOCK} for cid, c in (E.get("cast") or {}).items()}
        if first_cast is None:
            first_cast = (n, cast)
        else:
            for cid, c in cast.items():
                base = first_cast[1].get(cid)
                if base is None:
                    warn.append(f"{tag}: '{cid}' is not in episode {first_cast[0]}'s cast: a new character needs "
                                "the user's yes and a portrait")
                    continue
                agreed = {ch.get("field") for ch in P.get("cast_changes") or []
                          if ch.get("who") == cid and ch.get("why") and isinstance(ch.get("from"), int) and n >= ch["from"]}
                drift = [k for k in CAST_LOCK if c.get(k) != base.get(k)]
                for k in [k for k in drift if k in agreed]:
                    warn.append(f"{tag}: cast.{cid}.{k} changed from this episode on (cast_changes in series.json)")
                drift = [k for k in drift if k not in agreed]
                if drift:
                    err.append(f"{tag}: cast.{cid} differs from episode {first_cast[0]} in {drift}: copy the cast "
                               "block unchanged, or record the change the user asked for in series.json cast_changes")
    return err, warn


LOCKED_KEYS = ("premise", "promise", "shape", "spine", "prop", "threads", "episodes", "payoff_words")


def map_lock(P, path, write):
    """series.lock beside series.json: the approved map. Once it exists, the map cannot change without the user."""
    lock = os.path.join(os.path.dirname(os.path.abspath(path)), "series.lock")
    body = json.dumps({k: P.get(k) for k in LOCKED_KEYS}, ensure_ascii=False, sort_keys=True)
    h = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
    if write:
        json.dump({"hash": h, "approved": "write only after the user said yes to this map"},
                  open(lock, "w", encoding="utf-8"), indent=1)
        print(f"LOCKED  series.lock {h}: the map is now fixed for every later episode")
        return []
    if os.path.exists(lock):
        if json.load(open(lock, encoding="utf-8")).get("hash") != h:
            return [f"series.json changed after the user approved the map (series.lock): premise, spine, prop, threads, "
                    f"episodes and payoff_words are fixed. Put it back, or show the user the change and only after "
                    f"their yes run series_lint.py series.json --lock again"]
    return []


def spent_early(P, paths):
    """payoff_words: words of the series' final payoff (e.g. 'calms the beast'). No episode before
    payoff_words_episode (default 5) may say them: an ending spent in episode 3 leaves episode 5 with nothing."""
    pw = [w for w in P.get("payoff_words") or [] if w.strip()]
    last = int(P.get("payoff_words_episode", 5))
    err = []
    for p in paths:
        E = json.load(open(p, encoding="utf-8"))
        n = E.get("series", {}).get("episode")
        if not isinstance(n, int) or n >= last:
            continue
        text = " ".join(" ".join(str(r.get(k, "")) for k in ("line", "action")) for c in E.get("clips", [])
                        for r in c.get("timeline", []))
        hit = [w for w in pw if w in text]
        if hit:
            err.append(f"episode {n} uses the payoff {hit} that belongs to episode {last}: the ending is spent early; "
                       f"give episode {n} another turn")
    return err


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    write_lock = "--lock" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--lock"]
    P = json.load(open(args[0], encoding="utf-8"))
    err, warn = lint_series(P)
    if len(args) > 1 and not err:
        e2, w2 = lint_episodes(P, args[1:])
        err, warn = err + e2, warn + w2
        err += spent_early(P, args[1:])
    err += map_lock(P, args[0], write_lock and not err)
    print(f"{P.get('title', '?')}: {P.get('shape', '?')}, {P.get('language', '?')}")
    print(f"premise: {P.get('premise', '')}")
    for e in P.get("episodes") or []:
        c = e.get("cliffhanger") or {}
        end = f"ends on {c.get('kind', '?')}: {c.get('moment', '')}" if e.get("n", 0) < 5 else f"ending: {e.get('ending', '')}"
        print(f"  {e.get('n')}. {ROLES.get(e.get('n'), '')}\n     {end}")
    if len(sys.argv) > 2:
        print(f"episode files checked: {len(sys.argv) - 2}")
    for w in warn:
        print("WARN ", w)
    for e in err:
        print("ERROR", e)
    print("\nRESULT:", "FAIL - fix the errors and run again" if err else "PASS")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()

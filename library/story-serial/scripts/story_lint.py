"""Check an episode.json before any credit is spent: structure, story, pace, cast, cost.

Run:  python3 story_lint.py <episode.json>
Prints every error (must fix) and warning (decide), then the clip table and the credit cost. Exit code 1 on errors.
Story rules are in references/story-engine.md; a five-episode series is also checked by series_lint.py.
Stdlib only.
"""
import json
import math
import os
import re
import sys

MOODS = {"tension", "dark", "tender", "hope"}
SCALES = {None, "hijaz", "minor", "major", "comedy"}
SHAPES = {"injustice", "lesson", "mystery", "comedy", "escape", "body_drama", "rivalry", "heartwarming",
          "known_format"}
CAST_KINDS = {
    None, "animals", "people", "humans", "fruits", "vegetables", "produce",
    "food", "objects", "vehicles", "robots", "body", "fantasy", "hybrid", "custom",
}
VIDEO_TOOLS = {None, "veo-lite", "omni-flash"}
FLOW_PLANS = {None, "ultra", "pro"}
RESOLUTIONS = {None, "360p", "720p"}
FORMATS = {None, "5x93s", "custom"}
VOICE_MODES = {None, "flow", "external"}
PITCH_BANDS = {None, "low", "mid", "high"}
# the beat each story shape cannot work without; required in episode 1 and in one-offs (references/story-engine.md)
KEY_BEAT = {"injustice": ("secret", "the viewer must learn what the hero does not know"),
            "lesson": ("mistake", "the character must make the mistake the audience makes, on screen"),
            "mystery": ("clue", "the viewer must get a clue the characters argue about"),
            "comedy": ("misread", "one character must misunderstand something the viewer understands"),
            "escape": ("obstacle", "something must block the escape or plan on screen"),
            "body_drama": ("trigger", "the human habit or substance must arrive on screen to trigger the reaction"),
            "rivalry": ("challenge", "the test or contest between the rivals must be set on screen"),
            "heartwarming": ("sacrifice", "the outcast must step up at real cost on screen"),
            "known_format": ("ritual", "the borrowed format's ritual (the vote, the verdict, the test, the reveal) "
                                       "must happen on screen")}
CLIFF_KINDS = ("danger", "revelation", "decision", "arrival", "reversal", "irony", "mystery")
LINKS = ("but", "so")
# formal/MSA words that make colloquial Arabic dialects sound stiff or translated (references/voices-and-dialect.md)
ARABIC_MSA = ("سوف", "ينبغي", "لذلك", "حيث", "الذي", "التي", "حسناً", "سأنتقم", "المصير", "الوفاء",
              "أمانة", "تضحية", "لماذا", "لا أصدق")
MOROCCAN_EXTRA_MSA = ("مملكة", "عرش", "شرارة", "مزوّر", "مزور", "بالعدل", "نركعش")
# a cast of realistic people (series.cast_kind "people", references/human-cast.md)
RISK_BEATS = ("secret", "plot")  # their lines admit or plan a wrong: Flow refused them with realistic people
GLOSS = r"\b(beautiful|handsome|pretty|attractive|gorgeous|model|perfect|flawless|stunning|glowing|photorealistic)\b"
RATE, RATE_LONG = 3, 6 # Flow credits a second at 720p up to 10 s, and after (Omni 1.2 Flash, read 2026-12-13)
# names and words that mark a story as machine-written (Cornell, Oct 2026: found in about 90% of LLM stories)
SLOP_NAMES = ("elias", "elara", "mara")
SLOP_WORDS = ("lighthouse", "keeper")
# a line that explains the lesson to the viewer instead of doing something to another character
STATED_MORAL = ("the lesson is", "moral of", "always remember", "never forget that", "teaches us", "la morale",
                "la leçon", "العبرة", "الدرس هو", "تعلمنا", "نتعلم")


def words(s):
    return len(re.findall(r"\S+", s or ""))


def word_set(s):
    return {w.strip(".,!?؟،:;\"'«»").casefold() for w in re.findall(r"\S+", s or "")} - {""}


def credits(sec, tool="omni-flash", resolution="720p", plan=None, per_clip=None):
    if per_clip is not None:
        return int(per_clip)
    if tool == "veo-lite":
        return 5 if plan == "ultra" else 10  # Ultra 5 cr/clip, Pro 10 cr/clip (Flow live quote is truth)
    if resolution == "360p":
        return min(sec, 10) + 2 * max(0, sec - 10)
    return RATE * min(sec, 10) + RATE_LONG * max(0, sec - 10)


def story_checks(E, strict, err, warn):
    """Story rules of references/story-engine.md that a script can test. strict = a 5x93s episode."""
    S, cast, clips = E.get("series", {}), E.get("cast", {}), E.get("clips", [])
    hard = err if strict else warn
    n = len(clips)
    ep = S.get("episode")
    beats = [c.get("beat") for c in clips]
    genre = S.get("shape", "injustice")

    first_ok = "answer" if (strict and isinstance(ep, int) and ep > 1) else "hook"
    if beats[0] != first_ok:
        err.append("clip 1: beat must be 'hook' (conflict on screen from second 0)" if first_ok == "hook" else
                   f"clip 1: episode {ep} must open on beat 'answer': the answer to episode {ep - 1}'s cliffhanger, "
                   "shown in the first 6-8 s, no recap")
    if genre not in SHAPES:
        err.append(f"series.shape must be one of {sorted(SHAPES)} (see references/story-engine.md)")
    key = KEY_BEAT.get(genre)
    if key and first_ok == "hook":
        if key[0] not in beats:
            err.append(f"shape '{genre}': no clip has beat '{key[0]}' ({key[1]})")
        elif beats.index(key[0]) + 1 > math.ceil(0.5 * n):
            err.append(f"the '{key[0]}' beat is clip {beats.index(key[0]) + 1}; it must come in the first half")

    last = clips[-1]
    if last.get("beat") not in ("cliffhanger", "ending"):
        err.append("the last clip's beat must be 'cliffhanger' (a series) or 'ending' (a one-off)")
    elif last.get("beat") == "cliffhanger":
        text = " ".join(r.get("line") or "" for r in last.get("timeline", []))
        if not re.search(r"[?؟]", text) and not re.search(r"[?؟]", E.get("card", {}).get("cta") or ""):
            warn.append("neither the cliffhanger nor card.cta asks anything: give the viewer a job (a question, a "
                        "side to pick, a name to write in the comments)")
        kind = last.get("cliffhanger_kind")
        if kind not in CLIFF_KINDS:
            hard.append(f"the cliffhanger clip needs \"cliffhanger_kind\": one of {list(CLIFF_KINDS)}; it must open "
                        "a new problem, not hold the old question for another episode")

    if strict:
        rev = [i + 1 for i, b in enumerate(beats) if b == "reversal"]
        lo, hi = math.ceil(0.45 * n), math.floor(0.75 * n)
        if not rev:
            err.append(f"no clip has beat 'reversal': each episode turns once, near 60% (clip {lo} to {hi} of {n}); "
                       "what the hero believed flips, best shown on a face")
        else:
            if len(rev) > 1:
                warn.append(f"{len(rev)} reversals (clips {rev}): two turns in 93 s and neither lands; keep one")
            if not lo <= rev[0] <= hi:
                err.append(f"the reversal is clip {rev[0]}; it belongs near 60% of the episode (clip {lo} to {hi})")
        if ep == 5 and "cost" not in beats:
            err.append("episode 5 needs a 'cost' beat: what winning took from the hero, shown on screen")
        bad_link = [c.get("n") for c in clips[1:] if c.get("link") and c.get("link") not in LINKS]
        if bad_link:
            err.append(f"clip(s) {bad_link}: \"link\" must be \"but\" or \"so\". A beat joined to the last one by "
                       "\"and then\" can be cut without loss: rewrite it or cut it")
        no_link = [c.get("n") for c in clips[1:] if not c.get("link")]
        if no_link:
            warn.append(f"clip(s) {no_link} have no \"link\": say how each follows from the clip before, \"but\" "
                        "(something blocks it) or \"so\" (it causes this)")

    lines, per_clip, exchanges, silent_beats, short_lines = [], [], 0, 0, 0
    for c in clips:
        prev, nw, speakers = 0.0, 0, []
        for r in c.get("timeline", []):
            to = r.get("to", 0)
            if r.get("line"):
                lines.append((c.get("n"), r["line"]))
                nw += words(r["line"])
                if words(r["line"]) <= 6:
                    short_lines += 1
                if r.get("who") not in speakers:
                    speakers.append(r.get("who"))
            elif to - prev >= 1.5:
                silent_beats += 1
            prev = to
        if len(speakers) == 2:
            exchanges += 1
        if nw:
            per_clip.append(nw)
        live = [s for s in speakers if cast.get(s, {}).get("on_screen", True)]
        if c.get("beat") in RISK_BEATS and live and len(c.get("on_screen", [])) == 1:
            hard.append(f"clip {c.get('n')}: a '{c.get('beat')}' spoken aloud by a character who is alone. Nobody "
                        "explains the story to nobody: show the trick silently, or put a partner in the clip who "
                        "objects")
    if exchanges < 2:
        (hard if exchanges == 0 else warn).append(
            f"{exchanges} clip(s) with two speakers: an episode of one-person lines is a row of speeches. Write at "
            "least 2 exchanges (one speaks, the other answers)")
    if not short_lines:
        hard.append("no line of 6 words or fewer: the hardest moment is a short line, add at least one")
    if not silent_beats:
        hard.append("no silent beat: give one moment (a timeline row of 1.5 s or more with an action and no line) "
                    "to a face that reacts")
    elif strict and silent_beats < 4:
        warn.append(f"only {silent_beats} silent beat(s) >= 1.5 s across {n} clips: aim for >= 4 visual breathing/action "
                    "beats so the episode feels like cinema, not wall-to-wall talking")
    places_seq = [c.get("place") for c in clips if c.get("place")]
    seen_places, prev_place, returns = set(), None, []
    for idx, pl in enumerate(places_seq, 1):
        if pl != prev_place:
            if prev_place is not None:
                seen_places.add(prev_place)
            if pl in seen_places:
                returns.append((idx, pl))
            prev_place = pl
    switches = sum(1 for i in range(1, len(places_seq)) if places_seq[i] != places_seq[i - 1])
    if len(returns) >= 2 or switches > 5:
        hard.append(f"location ping-pong ({switches} switches, returned at {returns}; flow: {' -> '.join(places_seq)}): "
                    "move forward through 3-4 continuous scene blocks instead of bouncing back and forth")
    elif returns:
        warn.append(f"clip {returns[0][0]} returns to '{returns[0][1]}' after leaving it: verify this cut is motivated "
                    "and does not break spatial order")
    same_place_run, prev_pl = [], None
    for c in clips:
        pl = c.get("place")
        if pl == prev_pl:
            same_place_run.append(c)
        else:
            same_place_run = [c]
            prev_pl = pl
        if len(same_place_run) >= 3:
            last3 = [re.sub(r"[^a-z0-9 -]", "", (x.get("framing") or "").lower()) for x in same_place_run[-3:]]
            shots = [next((k for k in ("close", "wide", "over-the-shoulder", "ots", "low-angle", "high-angle", "two-shot", "pov") if k in f), "mid") for f in last3]
            if len(set(shots)) == 1:
                warn.append(f"clips {[x.get('n') for x in same_place_run[-3:]]} in '{pl}' repeat the same framing ({shots[0]}): "
                            "vary shot size and camera angle (wide -> OTS -> tight close-up -> low-angle)")
    if len(per_clip) >= 8 and max(per_clip) - min(per_clip) <= 2:
        warn.append(f"every speaking clip holds {min(per_clip)}-{max(per_clip)} words: the same length each time "
                    "sounds recited; mix short and long")
    sets = [(n_, word_set(t)) for n_, t in lines if words(t) >= 6]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            a, b = sets[i][1], sets[j][1]
            if sets[i][0] != sets[j][0] and len(a & b) / max(len(a | b), 1) >= 0.6:
                warn.append(f"clips {sets[i][0]} and {sets[j][0]} share most of their words: the second one repeats "
                            "instead of moving the story")
    for n_, t in lines:
        low = t.casefold()
        hit = [p for p in STATED_MORAL if p in low]
        if hit:
            warn.append(f"clip {n_}: the line states the lesson ({hit[0]}). The story shows it; a character never "
                        "explains it")
    morals = [c.get("n") for c in clips if c.get("moral")]
    if morals:
        warn.append(f"clip(s) {morals}: \"moral\" is now \"quote\". A quote is a line worth repeating, aimed at "
                    "another character, never a lesson for the viewer")
    quotes = sum(1 for c in clips if c.get("quote") or c.get("moral"))
    if quotes < n // 5:
        warn.append(f"{quotes} clip(s) marked \"quote\": true; a line worth repeating every 20-30 s is what gets shared")
    named = " ".join([S.get("title_en") or "", S.get("title") or ""] + [c.get("name", "") for c in cast.values()])
    slop = [w for w in SLOP_NAMES + SLOP_WORDS if re.search(rf"\b{w}\b", named.casefold())]
    if slop:
        warn.append(f"{slop} in a name or the title: these mark machine-written fiction; pick a name from the "
                    "story's own street")


HIDDEN = re.compile(r"\b(hidden|hides|hiding|under|beneath|covered|concealed|inside|tucked|behind)\b", re.I)
STILL_CAMS = re.compile(r"^\s*(static|locked|subtle slow push|slow push|very slow push)", re.I)


def retention_checks(E, strict, err, warn):
    """What the 18 Dec 2026 monster-academy audit found: no mute-proof hook, wall-to-wall talk, a secret shown openly,
    a frozen camera, an ending on a poster. references/retention.md explains each rule."""
    hard = err if strict else warn
    clips = E.get("clips", [])
    hook = (E.get("hook_text") or "").replace("\\N", " ")
    if not hook:
        hard.append("hook_text is missing: the goal, deadline or danger in 12 words or fewer, on screen for the first "
                    "3 s (finish_film.py draws it). Most viewers start on mute")
    elif words(hook) > 12:
        hard.append(f"hook_text is {words(hook)} words: 12 or fewer, readable in 2 s")
    if clips:
        tl = clips[0].get("timeline") or [{}]
        if not (tl[0].get("action") or "").strip():
            hard.append("clip 1: the first timeline row needs an 'action' the viewer SEES in second 1 (the sneeze, the "
                        "slap, the theft). A line about something off screen does not hook on mute")
    card = E.get("card", {})
    q = card.get("question", "")
    if not q:
        hard.append("card.question is missing: the question the last 1.5 s ask, a job for the comments (who did it? "
                    "which side?), drawn over the cliffhanger picture. There is no end card")
    elif not q.strip().endswith(("؟", "?")):
        warn.append("card.question should end with a question mark: it asks the viewer something")
    if float(card.get("seconds", 0) or 0) > 0:
        hard.append(f"card.seconds is {card['seconds']}: an end card after the cliffhanger is where viewers swipe; "
                    "set 0 and let finish_film.py put card.question over the last picture")
    total = talk = 0.0
    for c in clips:
        p0 = 0.0
        for r in c.get("timeline", []):
            t1 = float(r.get("to", p0))
            if r.get("line"):
                talk += t1 - p0
            p0 = t1
        total += float(c.get("seconds", p0) or p0)
    if total:
        share = talk / total
        if share > 0.8:
            hard.append(f"lines fill {share:.0%} of the episode: 75 % or less, so faces react and actions land "
                        "(the audited episodes talked 80-95 % and lost viewers in the middle)")
        elif share > 0.7:
            warn.append(f"lines fill {share:.0%} of the episode: aim for 60-70 %")
    for s in E.get("secrets", []):
        word, reveal = (s.get("word") or "").lower(), int(s.get("reveal_clip", 0) or 0)
        for c in clips:
            if not word or c.get("n", 0) >= reveal:
                continue
            for k in ("still", "setup", "framing"):
                txt = c.get(k) or ""
                if word in txt.lower() and not HIDDEN.search(txt):
                    hard.append(f"clip {c.get('n')}: '{word}' is in the picture ({k}) before its reveal in clip "
                                f"{reveal}, and nothing says it is hidden: viewers see the secret before the "
                                f"characters do and the reveal is dead. Write where it is hidden")
                    break
    cams = [(s.get("camera") or "static locked-off camera").lower() for c in clips for s in c.get("shots") or []] \
        or [(c.get("camera") or "static locked-off camera").lower() for c in clips]
    if cams:
        still = sum(1 for x in cams if STILL_CAMS.search(x))
        top = max(cams.count(x) for x in set(cams))
        if still > len(cams) / 2:
            warn.append(f"{still} of {len(cams)} shots have a static or slow push-in camera: the picture freezes. "
                        "Give most clips a move with a reason (whip to the listener, crash zoom on the reveal, "
                        "low angle on the threat, handheld on the chase)")
        elif top > len(cams) / 3:
            warn.append(f"{top} shots repeat the same camera '{max(set(cams), key=cams.count)}': vary it")


CHANCE = re.compile(r"\b(phone|faints?|fainted|passes out|coma|wakes? up|it was (all )?a dream|by chance|"
                    r"coincidence|out of nowhere)\b", re.I)


def shot_checks(E, strict, err, warn):
    """The habits of the most-used open-source drama tools (Toonflow, huobao-drama, zenstory, shuohao), 18 Dec 2026:
    several shots per generation, one speaker per shot, no radio drama, new information every 15 s, few places,
    sound effects on the hits, an ending the characters cause. references/retention.md explains each one."""
    hard = err if strict else warn
    S, cast, clips = E.get("series", {}), E.get("cast", {}), E.get("clips", [])
    mode = S.get("video_mode") or "reference"
    t0, learned, runs, sfx_clips = 0.0, [0.0], 0, 0
    for c in clips:
        n, sec = c.get("n"), float(c.get("seconds", 0) or 0)
        shots = c.get("shots") or []
        if not shots:
            hard.append(f"clip {n}: no 'shots'. Plan 2-4 shots of 1.5-4 s with hard cuts (size, camera, who), so the "
                        "8 s clip is not one frozen picture. The measured drama average is one shot every 2.5 s")
        else:
            prev = 0.0
            if not 2 <= len(shots) <= 4:
                hard.append(f"clip {n}: {len(shots)} shots; 2-4 per clip")
            for k, s in enumerate(shots):
                ln = float(s.get("to", 0)) - prev
                if ln < 1.2 or ln > 4.0:
                    hard.append(f"clip {n} shot {k + 1}: {ln:.1f} s; keep shots 1.2-4 s")
                if s.get("on") and s["on"] not in cast and s["on"] != "place":
                    err.append(f"clip {n} shot {k + 1}: 'on' is '{s['on']}', not a cast id or \"place\"")
                rows, p = [], 0.0
                for r in c.get("timeline", []):
                    if r.get("line") and prev - 0.05 <= p < float(s["to"]) - 0.05:
                        rows.append(r.get("who"))
                    p = float(r.get("to", p))
                if len(set(rows)) > 1:
                    hard.append(f"clip {n} shot {k + 1}: {len(set(rows))} speakers start a line in one shot. One "
                                "speaker per shot; the answer goes in the next shot, on the listener")
                prev = float(s.get("to", prev))
            if abs(prev - sec) > 0.05:
                err.append(f"clip {n}: the shots end at {prev:g} s, the clip lasts {sec:g} s")
            if any(s.get("sfx") for s in shots):
                sfx_clips += 1
        if c.get("sfx"):
            sfx_clips += 1
        for r in c.get("timeline", []):
            runs = runs + 1 if r.get("line") else 0
            if runs > 4:
                hard.append(f"clip {n}: more than 4 lines in a row with no silent action between: a radio drama. Put "
                            "an action or a reaction every 2-3 lines")
                runs = 0
        if c.get("learns"):
            learned.append(t0)
        t0 += sec
    learned.append(t0)
    gaps = [b - a for a, b in zip(learned, learned[1:])]
    if not any(c.get("learns") for c in clips):
        hard.append("no clip has 'learns' (what the viewer newly understands): something new every 15 s or less "
                    "keeps people watching (identity, motive, relationship, leverage)")
    elif max(gaps) > 15.5:
        hard.append(f"{max(gaps):.0f} s pass with nothing new to learn: give a clip in that stretch a 'learns' (a "
                    "secret seen, a motive, a betrayal), 15 s at most between them")
    places = sorted({c.get("place") for c in clips})
    if len(places) > 3:
        hard.append(f"{len(places)} places in one episode ({', '.join(map(str, places))}): 3 at most, or the viewer "
                    "spends the episode finding out where they are")
    faces = sorted({i for c in clips for i in c.get("on_screen", [])})
    if len(faces) > 4:
        hard.append(f"{len(faces)} characters on screen in one episode: 3-4 at most")
    elif len(faces) == 4:
        warn.append("4 characters on screen in one episode: 3 is easier to follow")
    if clips:
        if not (clips[0].get("shots") or [{}])[0].get("sfx") and strict:
            err.append("clip 1, shot 1 has no 'sfx': the hook lands with a sound (a slap, a crash, a gasp)")
        if sfx_clips < len(clips) * 0.6:
            hard.append(f"only {sfx_clips} of {len(clips)} clips have a sound effect cue ('sfx' on a shot): put one "
                        "on every hit, fall, door, throw and reveal; Veo makes the sound when the prompt names it")
        last = clips[-1]
        if last.get("beat") == "cliffhanger":
            txt = " ".join(f"{r.get('action', '')} {r.get('line', '')}" for r in last.get("timeline", []))
            hit = CHANCE.search(txt)
            if hit:
                hard.append(f"the cliffhanger rests on '{hit.group(0)}': a phone, a knock, a faint or chance is "
                            "not a cliffhanger. End on something a character chose or revealed")
    speakers = [i for i, c in cast.items() if c.get("on_screen", True)]
    missing = [i for i in speakers if not cast[i].get("video_id")]
    if missing:
        warn.append(f"no video_id for {missing}: a short visible description (\"the lemon bride\") names them in "
                    "the clip prompts better than a name the model cannot see")
    hero = S.get("hero") or next((i for i, c in cast.items() if re.search(r"\bhero\b", c.get("role") or "")), None)
    if not any(c.get("signature") for c in cast.values()):
        warn.append("no character has a 'signature' (an ability or habit only they have, shown twice, the second "
                    "time bigger): it gives the viewer a reason to wait for them")
    elif hero and cast.get(hero, {}).get("signature"):
        uses = sum(1 for c in clips if c.get("uses_signature"))
        if uses < 2:
            warn.append(f"the hero's signature ({cast[hero]['signature']}) is used in {uses} clip(s): twice, the "
                        "second time bigger (mark the clips \"uses_signature\": true)")
    if mode == "keyframe":
        warn.append("video_mode is keyframe: every clip starts on a posed still. Reference mode (character sheets "
                    "as references) lets the model stage moving shots")


def lint(E):
    err, warn = [], []
    S = E.get("series", {})
    for k in ("title", "episode", "language", "whisper_language", "style"):
        if not S.get(k):
            err.append(f"series.{k} is missing")
    cast, places, clips = E.get("cast", {}), E.get("places", {}), E.get("clips", [])
    if not clips:
        return ["clips is empty"], warn, []
    for cid, c in cast.items():
        if not c.get("name"):
            err.append(f"cast.{cid}: name is missing")
        if not c.get("voice"):
            err.append(f"cast.{cid}: voice is missing (describe it in words: age, sex, pitch, texture, mood)")
        if c.get("on_screen", True) and not (c.get("look") and c.get("short")):
            err.append(f"cast.{cid}: an on-screen character needs 'look' (portrait) and 'short' (one clause)")
        if c.get("pitch_band") not in PITCH_BANDS:
            err.append(f"cast.{cid}: pitch_band must be 'low', 'mid' or 'high'")
    for pid, p in places.items():
        if not (isinstance(p, dict) and p.get("look") and p.get("short")):
            err.append(f"places.{pid}: needs 'look' and 'short'")
    if S.get("cast_kind") not in CAST_KINDS:
        err.append(f"series.cast_kind, when present, must be one of {sorted(k for k in CAST_KINDS if k)}")
    if S.get("video_tool") not in VIDEO_TOOLS:
        err.append(f"series.video_tool, when present, must be one of {sorted(k for k in VIDEO_TOOLS if k)}")
    if S.get("flow_plan") not in FLOW_PLANS:
        err.append("series.flow_plan, when present, must be \"ultra\" or \"pro\"")
    if S.get("initial_resolution") not in RESOLUTIONS:
        err.append("series.initial_resolution, when present, must be \"360p\" or \"720p\"")
    if S.get("format") not in FORMATS:
        err.append("series.format, when present, must be \"5x93s\" or \"custom\"")
    if S.get("voice_mode") not in VOICE_MODES:
        err.append("series.voice_mode, when present, must be \"flow\" or \"external\"")
    if E.get("music", {}).get("scale") not in SCALES:
        err.append(f"music.scale, when present, must be one of {sorted(k for k in SCALES if k)}")
    video_tool = S.get("video_tool") or "omni-flash"
    flow_plan = S.get("flow_plan")
    per_clip_cr = S.get("credits_per_clip")
    init_res = S.get("initial_resolution") or "720p"
    if video_tool == "veo-lite" and init_res == "360p":
        warn.append("series.initial_resolution is '360p' with video_tool 'veo-lite': Veo 3.1 - Lite generates at 720p "
                    "(360p is Omni Flash only); Flow will use 720p then the 1080p upscaled download")
    strict_5x93 = S.get("format") == "5x93s" or S.get("target_seconds") == 93
    target_sec = int(S.get("target_seconds") or (93 if strict_5x93 else 0))
    lang_low = (S.get("language") or "").lower()
    wlang = (S.get("whisper_language") or "").lower()
    wmodel = (S.get("whisper_model") or "").lower()
    is_fusha = any(k in lang_low for k in ("fusha", "msa", "modern standard"))
    is_moroccan = any(k in lang_low for k in ("moroccan", "darija")) and not any(
        k in lang_low for k in ("algerian", "tunisian"))
    is_arabic_dialect = (wlang == "ar" or any(k in lang_low for k in (
        "arabic", "darija", "egyptian", "masri", "iraqi", "baghdadi", "gulf", "khaleeji",
        "levantine", "shami", "algerian", "tunisian", "saudi"))) and not is_fusha
    if not is_moroccan and "morocco-darija" in wmodel:
        err.append("series.whisper_model uses the Moroccan Darija model on a non-Moroccan language: use 'small' "
                   "(fast cached default) or 'medium'/'large-v3' (references/voices-and-dialect.md)")
    if is_arabic_dialect and not S.get("accent"):
        warn.append(f"series.accent is not set for {S.get('language')}: make_prompts.py / make_voices.py will add a "
                    "default regional street-accent cue, or set series.accent yourself (references/voices-and-dialect.md)")
    if S.get("voice_mode") == "external":
        seen_tts = {}
        for cid, c in cast.items():
            tv = c.get("tts_voice")
            if tv:
                if tv in seen_tts:
                    warn.append(f"cast.{cid} and cast.{seen_tts[tv]} share tts_voice '{tv}': give every speaking "
                                "character a distinct voice (references/voices-and-dialect.md)")
                seen_tts[tv] = cid
    if S.get("cast_kind") in ("people", "humans"):
        for cid, c in cast.items():
            if not c.get("on_screen", True):
                continue
            if c.get("person") not in ("man", "woman"):
                err.append(f"cast.{cid}: with a people cast set \"person\" to \"man\" or \"woman\" (it ties the name "
                           "to the portrait in every keyframe)")
            gloss = sorted({m.lower() for m in re.findall(GLOSS, c.get("look", "") + " " + c.get("short", ""), re.I)})
            if gloss:
                warn.append(f"cast.{cid}: {gloss} in the look pulls the image model's default polished face back; "
                            "describe the face as it is (references/human-cast.md)")
            if words(c.get("look")) < 40:
                warn.append(f"cast.{cid}: a {words(c.get('look'))}-word look gives the default face; write the seven "
                            "casting fields (age and build, face shape, eyes, brows and nose, one asymmetry, skin, one mark)")
        if "matte" not in S.get("render", "").lower():
            warn.append("series.render does not say the skin is matte: faces came out oily and plastic without it "
                        "(wording in references/human-cast.md)")
        risky = [c for c in clips if c.get("risk") or c.get("beat") in RISK_BEATS]
        if risky:
            bare = [c.get("n") for c in risky if not c.get("plan_b")]
            warn.append(f"people cast: clip(s) {[c.get('n') for c in risky]} hold a line that admits or plans a wrong. "
                        "Flow refused such lines with realistic people whatever the picture: make them FIRST after "
                        "the test clip, and show the user a softer plan-B wording at Stage 5, before any credit is spent"
                        + (f"; no \"plan_b\" written yet for clip(s) {bare}" if bare else "; plan_b is written for each"))

    rows, silent_clips = [], []
    for i, c in enumerate(clips):
        tag = f"clip {c.get('n', i + 1)}"
        if c.get("n") != i + 1:
            err.append(f"{tag}: 'n' must count 1, 2, 3 ... (found {c.get('n')} at position {i + 1})")
        sec = c.get("seconds", 0)
        if strict_5x93:
            if not isinstance(sec, int) or not 6 <= sec <= 10:
                err.append(f"{tag}: in 5x93s series format, seconds must be a whole number from 6 to 10 (found {sec})")
                sec = 8
            elif video_tool == "veo-lite" and sec > 8:
                err.append(f"{tag}: {sec} s is over the 8 s that Veo 3.1 - Lite generates; use 6-8 s slots for "
                           "veo-lite (run plan_93s.py --tool veo-lite) or switch series.video_tool to 'omni-flash'")
        else:
            if not isinstance(sec, int) or not 4 <= sec <= 15:
                err.append(f"{tag}: seconds must be a whole number from 4 to 15")
                sec = 8
            elif sec > 10:
                warn.append(f"{tag}: {sec} s costs double after second 10 ({credits(sec, video_tool, init_res, flow_plan, per_clip_cr)} credits); split it if you can")
        if c.get("place") not in places:
            err.append(f"{tag}: place '{c.get('place')}' is not in places")
        if c.get("mood") not in MOODS:
            err.append(f"{tag}: mood must be one of {sorted(MOODS)}")
        on = c.get("on_screen", [])
        for cid in on:
            if cid not in cast:
                err.append(f"{tag}: on_screen '{cid}' is not in cast")
            elif not cast[cid].get("on_screen", True):
                err.append(f"{tag}: '{cid}' is a voice-only character and cannot be on screen")
        if not on:
            err.append(f"{tag}: on_screen is empty")
        if len(on) > 2:
            (err if len(on) > 3 else warn).append(
                f"{tag}: {len(on)} characters on screen; 1 or 2 keeps them on-model (Flow takes 3 reference pictures)")
        if not c.get("still"):
            err.append(f"{tag}: 'still' (what the keyframe picture shows) is missing")
        tl = c.get("timeline", [])
        if not tl:
            err.append(f"{tag}: timeline is empty")
            continue
        prev, speak_s, nwords, speakers, first_word, last_word = 0.0, 0.0, 0, [], None, 0.0
        for r in tl:
            to = r.get("to", 0)
            if to <= prev:
                err.append(f"{tag}: timeline 'to' values must rise ({to} after {prev})")
            line, who = r.get("line"), r.get("who")
            if line:
                if who not in cast:
                    err.append(f"{tag}: line spoken by '{who}', who is not in cast")
                elif cast[who].get("on_screen", True) and who not in on:
                    err.append(f"{tag}: '{who}' speaks but is not in on_screen")
                dur = max(to - prev, 0.01)
                if words(line) / dur > 3.6:
                    err.append(f"{tag}: {words(line)} words in {dur:.1f} s ({prev}-{to}) cannot be said; cut words or add time")
                speak_s += dur
                nwords += words(line)
                if who not in speakers:
                    speakers.append(who)
                if is_arabic_dialect:
                    msa_list = ARABIC_MSA + (MOROCCAN_EXTRA_MSA if is_moroccan else ())
                    hits = [w for w in msa_list if re.search(rf"(?:^|\s|و|ف|ب|ل|ال){re.escape(w)}(?:\s|[.،!؟]|$)", line)]
                    if hits:
                        warn.append(f"{tag}: formal/MSA word(s) {hits} in a {S.get('language')} line: replace with "
                                    "everyday street speech (references/voices-and-dialect.md)")
                first_word = prev if first_word is None else first_word
                last_word = to
            elif not r.get("action"):
                err.append(f"{tag}: a timeline row needs an action or a line")
            prev = to
        if prev > sec:
            err.append(f"{tag}: timeline ends at {prev} s but the clip is {sec} s")
        if len(speakers) > 2:
            err.append(f"{tag}: {len(speakers)} speakers; the model mixes voices past 2")
        if not nwords:
            silent_clips.append(c.get("n", i + 1))
        else:
            pace = nwords / speak_s
            if pace > 3.0:
                err.append(f"{tag}: {pace:.1f} words a second; over 3.0 the model drops or rushes words")
            elif pace > 2.6:
                warn.append(f"{tag}: {pace:.1f} words a second is fast; 2.0-2.5 is safe")
            if is_arabic_dialect and strict_5x93:
                w_cap = 14 if len(speakers) == 2 else 11
                if nwords > w_cap:
                    warn.append(f"{tag}: {nwords} Arabic words in {sec} s (aim <= {w_cap} so speech finishes by ~5.5 s "
                                "and leaves 2-3 s of visual action without chopping words at 93 s)")
            quiet, p0 = 0.0, 0.0
            for r in c.get("timeline", []):
                t1 = float(r.get("to", p0))
                if not r.get("line"):
                    quiet = max(quiet, t1 - p0)
                p0 = t1
            if speak_s / sec < 0.5 and quiet < 1.5:
                warn.append(f"{tag}: speech fills only {100 * speak_s / sec:.0f}% of the clip and no row is a silent "
                            "beat (1.5 s or more without a line): shorten the clip or plan the reaction")
            if last_word > sec - 0.4:
                warn.append(f"{tag}: the last word ends at {last_word} s of {sec}; leave 0.5 s or the join clips it")
        rows.append((c.get("n", i + 1), c.get("beat", ""), c.get("place", ""), sec,
                     credits(sec, video_tool, init_res, flow_plan, per_clip_cr), nwords,
                     "+".join(speakers), first_word, last_word))
    if len(silent_clips) > 2:
        warn.append(f"clips {silent_clips} have no speech: one or two silent clips is a choice, more drags")

    story_checks(E, strict_5x93, err, warn)
    retention_checks(E, strict_5x93, err, warn)
    shot_checks(E, strict_5x93, err, warn)
    if rows and ((rows[0][7] is None and clips[0].get("beat") == "hook") or (rows[0][7] or 0) > 1.0):
        err.append("clip 1: the first word must start within the first second (no intro, no establishing shot)")
    last = clips[-1]
    if strict_5x93:
        ep_num = S.get("episode")
        if not isinstance(ep_num, int) or not 1 <= ep_num <= 5:
            err.append(f"5x93s series must have series.episode between 1 and 5 (found {ep_num})")
        elif ep_num in (1, 2, 3, 4) and last.get("beat") != "cliffhanger":
            err.append(f"5x93s series Episode {ep_num} must end on beat 'cliffhanger' (only Episode 5 ends on 'ending')")
        elif ep_num == 5 and last.get("beat") != "ending":
            err.append("5x93s series Episode 5 must end on beat 'ending': every thread closed")
        total_sec = sum(r[3] for r in rows)
        if target_sec and total_sec != target_sec:
            err.append(f"5x93s series clip durations sum to {total_sec} s, must equal exactly {target_sec} s "
                       "(run scripts/plan_93s.py to get valid 6-10 s clip durations)")
    card = E.get("card", {})
    if not card.get("title"):
        err.append("card.title is missing")
    covers = E.get("covers") or {}
    if not covers.get("start"):
        warn.append("no covers.start: the film gets no thumbnail; the cover is the picture a viewer sees in the grid "
                    "before deciding to tap")
    if covers.get("start") and not covers.get("end") and last.get("beat") == "cliffhanger":
        warn.append("no covers.end: a series ends on the next episode's question as a picture, not on a plain card")
    for w in ("start", "end"):
        k = covers.get(w)
        if not k:
            continue
        for f in ("art", "place", "on_screen"):
            if not k.get(f):
                err.append(f"covers.{w}.{f} is missing")
        if k.get("place") and k["place"] not in places:
            err.append(f"covers.{w}.place '{k['place']}' is not in places")
        bad = [i for i in k.get("on_screen", []) if i not in cast or not cast[i].get("on_screen", True)]
        if bad:
            err.append(f"covers.{w}.on_screen: {bad} are not on-screen cast ids")
        if len(k.get("on_screen", [])) > 3:
            warn.append(f"covers.{w}: more than 3 faces; at grid size nobody reads them, keep 1-3")
        if k.get("layout", "top") not in ("top", "split"):
            err.append(f"covers.{w}.layout must be \"top\" or \"split\"")
        if re.search(r"\b(title|caption|text that says|the words)\b", k.get("art", ""), re.I):
            warn.append(f"covers.{w}.art asks for text in the picture; the model misspells it, make_cover.py draws it")
    return err, warn, rows


def ledger(path):
    """spend.json beside the episode file, written by spend.py and check_clip.py."""
    p = os.path.join(os.path.dirname(os.path.abspath(path)), "spend.json")
    if not os.path.exists(p):
        return None
    L = json.load(open(p, encoding="utf-8"))
    root = os.path.dirname(p)
    old = 0
    for d in os.scandir(root):
        q = os.path.join(d.path, "spend.json")
        if d.is_dir() and os.path.exists(q):
            old += sum(int(e.get("credits", 0)) for e in json.load(open(q, encoding="utf-8")).get("entries", []))
    return {"spent": sum(int(e.get("credits", 0)) for e in L.get("entries", [])) + old,
            "allow": bool(L.get("allow_past_80"))}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    E = json.load(open(sys.argv[1], encoding="utf-8"))
    err, warn, rows = lint(E)
    print(f"{'#':>2} {'beat':12} {'place':10} {'s':>3} {'cr':>3} {'words':>5}  speakers")
    for n, beat, place, sec, cr, nw, sp, _, _ in rows:
        print(f"{n:>2} {beat[:12]:12} {place[:10]:10} {sec:>3} {cr:>3} {nw:>5}  {sp}")
    total = sum(r[4] for r in rows)
    S = E.get("series", {})
    strict_93 = S.get("format") == "5x93s" or S.get("target_seconds") == 93
    if strict_93:
        target_s = int(S.get("target_seconds") or 93)
        print(f"\n{len(rows)} clips, exact {target_s} s target ({target_s // 60}:{target_s % 60:02d} including start/end covers)")
    else:
        film = sum((r[8] or r[3]) - (r[7] or 0) + 0.5 for r in rows) + float(E.get("card", {}).get("seconds", 2.4))
        print(f"\n{len(rows)} clips, {sum(r[3] for r in rows)} s generated, film about {film:.0f} s")
    plan_note = ""
    if S.get("video_tool") == "veo-lite" and not S.get("flow_plan") and S.get("credits_per_clip") is None:
        plan_note = " (Pro 10 cr/clip ceiling; set series.flow_plan: 'ultra' for 5 cr/clip)"
    print(f"Flow credits: {total} if every clip passes first time; plan {math.ceil(total * 1.25)} (25% for retakes){plan_note}. "
          "Portraits, keyframes and covers are free.")
    budget = S.get("budget_credits")
    if strict_93 and not budget:
        err.append("series.budget_credits is missing: the agreed Flow credit limit, retakes included (BRIEF.md)")
    if budget and total * 1.25 > budget:
        err.append(f"planned {math.ceil(total * 1.25)} credits is over the agreed budget of {budget}")
    led = ledger(sys.argv[1])
    if led and budget:
        pct = 100 * led["spent"] / budget
        print(f"Spent so far (spend.json): {led['spent']} of {budget} credits ({pct:.0f}%).")
        if led["spent"] >= 0.8 * budget and not led["allow"]:
            err.append(f"{led['spent']} of {budget} credits are spent (80% or more): stop, tell the user what is left "
                       "and what it costs, and record their yes with spend.py <episode.json> allow \"<their words>\"")
    for w in warn:
        print("WARN ", w)
    for e in err:
        print("ERROR", e)
    print("\nRESULT:", "FAIL - fix the errors and run again" if err else "PASS")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()

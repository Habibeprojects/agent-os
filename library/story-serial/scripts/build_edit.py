"""Write edit.json from the kept takes: trims around the speech, music moods at the story turns, covers & end card.

Run:  python3 build_edit.py <episode.json> <out file, e.g. out/ep1_v1.mp4> [--without 5,6]
--without leaves the listed clips out: a PARTIAL cut for the user to watch while those clips are blocked (a Flow
refusal, a line waiting for approval). Name such a file as a cut (out/ep1_cut12_v1.mp4), never as the episode, and
tell the user which beats are missing. episode.json is not changed.
Reads checks.json (written by check_clip.py). In 5x93s format, hits exact target_seconds (93.00 s) INCLUDING the
0.25 s start thumbnail and 2.00 s end cover by trimming only silent post-speech tails (never cutting into speech).
edit.json can be edited by hand afterwards (a trim, a gain, the music level) before assemble.py. Stdlib only.
"""
import json
import os
import subprocess
import sys

LEAD, TAIL, DEFAULT_DISSOLVE = 0.20, 0.35, 0.0


def media_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else 0.0


def balance_strict_93(rows, target_clips_s):
    """Adjust clip end times smoothly to hit exact target_clips_s without clipping speech or violating 6-10 s."""
    cur = sum(r["end"] - r["start"] + r.get("pad", 0.0) for r in rows)
    delta = round(cur - target_clips_s, 2)
    if abs(delta) < 0.005:
        return
    if delta > 0:
        # Pass 1: trim only safe silent post-speech tail above max(6.0, speech_end + 0.25)
        slacks = [max(0.0, r["end"] - max(6.0, r["_speech_end"] + 0.25)) for r in rows]
        tot_slack = sum(slacks)
        if tot_slack > 0:
            take = min(delta, tot_slack)
            for i, r in enumerate(rows):
                if slacks[i] <= 0:
                    continue
                cut = round(take * (slacks[i] / tot_slack), 2)
                cut = min(cut, slacks[i])
                r["end"] = round(r["end"] - cut, 2)
        # Pass 2: settle any small rounding or tight-budget remainder without ever cutting into speech
        rem = round(sum(r["end"] - r["start"] + r.get("pad", 0.0) for r in rows) - target_clips_s, 2)
        for floor_pad in (0.12, 0.0):
            if rem <= 0.005:
                break
            order = sorted(range(len(rows)), key=lambda i: rows[i]["end"] - rows[i]["_speech_end"], reverse=True)
            for i in order:
                if rem <= 0.005:
                    break
                floor = max(6.0, rows[i]["_speech_end"] + floor_pad)
                avail = round(max(0.0, rows[i]["end"] - floor), 2)
                if avail <= 0:
                    continue
                cut = min(rem, avail)
                rows[i]["end"] = round(rows[i]["end"] - cut, 2)
                rem = round(rem - cut, 2)
        if rem > 0.05:
            tight = [f"c{r['_n']:02d} (speech_end {r['_speech_end']:.2f}s)" for r in rows if r["_speech_end"] > 7.2]
            sys.exit(f"ERROR: cannot fit exact {target_clips_s:.2f} s without cutting into speech ({rem:.2f} s over). "
                     f"Too many wall-to-wall clips: {', '.join(tight) or 'multiple clips'}. "
                     f"Shorten lines to <=11 words (<=5.5 s speech) or use voice_mode 'external' (locked synced TTS).")
    else:
        # Need to add time: first restore unused native clip tail up to 10.0 s, then gentle pad
        need = round(-delta, 2)
        order = sorted(range(len(rows)), key=lambda i: rows[i]["_raw_dur"] - rows[i]["end"], reverse=True)
        for i in order:
            if need <= 0.005:
                break
            cap = min(rows[i]["_raw_dur"], 10.0)
            avail = round(max(0.0, cap - rows[i]["end"]), 2)
            if avail <= 0:
                continue
            add = min(need, avail)
            rows[i]["end"] = round(rows[i]["end"] + add, 2)
            need = round(need - add, 2)
        if need > 0.005:
            rows[-1]["pad"] = round(rows[-1].get("pad", 0.0) + need, 2)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ep = os.path.abspath(sys.argv[1])
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    S = E.get("series", {})
    cj = os.path.join(root, "checks.json")
    if not os.path.exists(cj):
        sys.exit("checks.json is missing: run check_clip.py on every clip first")
    checks = json.load(open(cj, encoding="utf-8"))
    without = set()
    if "--without" in sys.argv:
        try:
            without = {int(x) for x in sys.argv[sys.argv.index("--without") + 1].split(",")}
        except (IndexError, ValueError):
            sys.exit("--without wants clip numbers separated by commas, e.g. --without 5,6")
        unknown = sorted(without - {c["n"] for c in E["clips"]})
        if unknown:
            sys.exit(f"--without: no clip {unknown} in episode.json")
    dissolve = float(S.get("dissolve", DEFAULT_DISSOLVE))
    voice_mode = S.get("voice_mode") or "flow"
    strict_93 = S.get("format") == "5x93s" or S.get("target_seconds") == 93
    target_total = float(S.get("target_seconds") or 93.0)

    cover = {w: f"covers/{w}_final.png" for w in ("start", "end")
             if os.path.exists(os.path.join(root, "covers", f"{w}_final.png"))}
    card = dict(E.get("card", {}))
    if strict_93 and not without:
        start_s = float(E.get("covers", {}).get("start_seconds", 0.25)) if "start" in cover else 0.0
        raw_card_s = card.get("seconds")
        card_s = float(raw_card_s) if (raw_card_s is not None and float(raw_card_s) > 0) else 0.0
        card["seconds"] = round(card_s, 2)
    else:
        start_s = float(E.get("covers", {}).get("start_seconds", 0.3)) if "start" in cover else 0.0
        card.setdefault("seconds", 0.0)
        card_s = float(card["seconds"])
    if "start" in cover:
        cover["start_seconds"] = round(start_s, 2)

    clips, missing = [], []
    for c in E["clips"]:
        if c["n"] in without:
            continue
        k = checks.get(str(c["n"]), {})
        take = k.get("takes", {}).get(k.get("keep"))
        if not take:
            missing.append(c["n"])
            continue
        vf = take.get("voice_file")
        # Only auto-attach voices/vNN*.wav when voice_mode is explicitly "external" (never hijack native Flow audio!)
        if not vf and voice_mode == "external":
            for cand_name in (f"v{c['n']:02d}_sync.wav", f"v{c['n']:02d}.wav", f"v{c['n']:02d}.mp3", f"v{c['n']:02d}.m4a"):
                cand = os.path.join(root, "voices", cand_name)
                if os.path.exists(cand):
                    vf = os.path.relpath(cand, root)
                    break
        raw_dur = float(take["duration"])
        vdur = media_dur(os.path.join(root, vf)) if vf else 0.0
        sp_end = round(vdur, 2) if (vf and vdur > 0) else float(take.get("speech_end", raw_dur))
        if strict_93:
            slot = float(c["seconds"])
            a = 0.0
            want_end = max(slot, min(raw_dur, round(sp_end + 0.30, 2))) if (raw_dur > slot) else slot
            b = round(min(want_end, raw_dur), 2)
            pad = round(max(0.0, slot - raw_dur), 2)
        elif vf:
            a = 0.0
            tail_pad = 0.35 if vf.endswith("_sync.wav") else 0.45
            want = round(vdur + tail_pad, 2) if vdur > 0 else round(raw_dur - 0.25, 2)
            safe_max = round(max(1.0, raw_dur - 0.25), 2)
            b = min(want, safe_max)
            pad = round(max(0.0, want - b), 2)
        else:
            a = max(0.0, round(take["speech_start"] - LEAD, 2))
            b = min(round(sp_end + TAIL, 2), round(raw_dur - 0.03, 2))
            pad = round(max(0.0, sp_end + TAIL - b), 2)
        row = {"file": take["file"], "start": a, "end": b, "_n": c["n"], "_mood": c["mood"], "_speech_end": sp_end, "_raw_dur": raw_dur}
        if pad:
            row["pad"] = pad
        if vf:
            row["voice_file"] = vf
            row["voice_delay"] = 0.0
            row["fx_db"] = float(c.get("fx_db", -4.0))
        if c.get("sfx_files"):
            row["sfx"] = c["sfx_files"]
        clips.append(row)
    if missing:
        sys.exit(f"no kept take for clip(s) {missing}: check them with check_clip.py (or set \"keep\" in checks.json); "
                 f"for a partial cut to show the user, add --without {','.join(str(n) for n in missing)}")
    if not clips:
        sys.exit("--without removed every clip")

    if strict_93 and not without:
        dissolve_loss = dissolve * max(0, len(clips) - 1)
        clips_target = round(target_total - start_s - card_s + dissolve_loss, 2)
        balance_strict_93(clips, clips_target)

    sections, t, mood = [], start_s, None
    clean_clips = []
    for row in clips:
        m = row.pop("_mood")
        row.pop("_speech_end", None)
        row.pop("_raw_dur", None)
        if m != mood:
            mood = m
            sections.append(f"{int(round(t))}:{mood}")
        t += (row["end"] - row["start"] + row.get("pad", 0.0)) - dissolve
        clean_clips.append(row)
    total_s = round(t + (dissolve if clean_clips else 0.0) + card_s, 2)

    music = dict(E.get("music", {}))
    music.setdefault("db", -18)
    enhance = S.get("initial_resolution") == "360p" or bool(S.get("enhance"))
    edit = {"clips": clean_clips, "dissolve": dissolve, "sections": ",".join(sections), "card": card, "music": music,
            "enhance": enhance, "out": sys.argv[2]}
    if cover:
        edit["cover"] = cover
    json.dump(edit, open(os.path.join(root, "edit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    clips_dur = round(sum(r["end"] - r["start"] + r.get("pad", 0.0) for r in clean_clips), 2)
    print(f"edit.json: {len(clean_clips)} clips ({clips_dur:.2f} s) + start {start_s:.2f} s + end {card_s:.2f} s = "
          f"{total_s:.2f} s, music {','.join(sections)}, covers: "
          + (", ".join(w for w in ("start", "end") if w in cover) or "NONE"))
    if without:
        beats = ", ".join(f"{c['n']} ({c.get('beat', '?')})" for c in E["clips"] if c["n"] in without)
        print(f"PARTIAL CUT without clip(s) {beats}: not the finished episode. Tell the user which beats are missing; "
              f"review it with: review_film.py <episode.json> <film> --without {','.join(str(n) for n in sorted(without))}")
    for w in ("start", "end"):
        if w not in cover:
            print(f"WARN  no covers/{w}_final.png: the film gets no {w} thumbnail "
                  + ("(the grid will show a random first frame)" if w == "start" else "(plain text card instead)")
                  + "; draw prompts/covers.json and run make_cover.py, then this again")


if __name__ == "__main__":
    main()

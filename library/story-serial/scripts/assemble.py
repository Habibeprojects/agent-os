"""Build the episode from edit.json: start cover, trims, voice levelling, dissolves, music bed, end cover, loudness.

Run:  python3 assemble.py <edit.json>          (edit.json is written by build_edit.py; paths are relative to it)
Output: the "out" file, 1080x1920, 30 fps, about -14 LUFS. It refuses to overwrite an existing file: change "out".
Every clip is levelled to the same speech loudness first, so voices from different takes sit at one level.
External voices: the clip's own sound (hits, doors, steps, room) stays under the dub at "fx_db" (default -4 dB) and
is pushed down while the voice speaks; "fx_db": "off" drops it. "sfx": [{"file", "at", "db"}] lays sound-effect files
over a clip at exact seconds.
Music: a bed synthesized by make_bed.py (no licence needed), or your own file with "music": {"file": "bed.mp3"}.
Covers ("cover" in edit.json, from make_cover.py): the start cover is held for start_seconds as the film's first
frames, the end cover replaces the plain text card. Without them the film opens on clip 1 and ends on the text card.

Needs: ffmpeg with libass on PATH (or FFMPEG set); pip install numpy scipy (for the synthesized bed).
"""
import json
import os
import re
import subprocess
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
EDIT = os.path.abspath(sys.argv[1])
ROOT = os.path.dirname(EDIT)
HERE = os.path.dirname(os.path.abspath(__file__))
FF = os.environ.get("FFMPEG", "ffmpeg")
E = json.load(open(EDIT, encoding="utf-8"))
D = float(E.get("dissolve", 0.25))
CARD = E.get("card", {})
CARD_S = float(CARD.get("seconds", 0.0))
MUSIC = E.get("music", {})
TMP = os.path.join(ROOT, "out", "tmp")
os.makedirs(TMP, exist_ok=True)
VOICE_LUFS = -16.0
ENHANCE = bool(E.get("enhance", False))
# Optional post-upscale enhancement when source clips were generated at 360p/720p and not already 1080p upscaled in Flow
ENHANCE_VF = ",hqdn3d=1.5:1.5:4:4,unsharp=5:5:0.45:3:3:0.0" if ENHANCE else ""
OUT = os.path.join(ROOT, E["out"])
if os.path.exists(OUT):
    sys.exit(f"{OUT} exists: never overwrite a delivered file, change \"out\" in edit.json")


def run(args, cwd=None):
    r = subprocess.run([FF, "-hide_banner", "-nostats"] + args, capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    return r.stderr


def has_audio(path):
    probe = os.environ.get("FFPROBE", "ffprobe")
    r = subprocess.run([probe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                        path], capture_output=True, text=True)
    return bool(r.stdout.strip())


def add_sfx(part, sfx, n):
    """Lay sound-effect files over a finished part: [{"file": "sfx/slap.wav", "at": 0.4, "db": -3}]."""
    ins, chains = [], []
    for k, s in enumerate(sfx):
        ins += ["-i", os.path.join(ROOT, s["file"])]
        ms = int(round(float(s.get("at", 0)) * 1000))
        chains.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms},"
                      f"volume={float(s.get('db', -3)):.2f}dB[s{k}]")
    mix = "[0:a]" + "".join(f"[s{k}]" for k in range(len(sfx)))
    tmp = part.replace(".mov", "_sfx.mov")
    run(["-y", "-i", part] + ins + ["-filter_complex", ";".join(chains) + f";{mix}amix=inputs={len(sfx) + 1}:"
         f"duration=first:normalize=0,atrim=0:{n:.3f}[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy",
         "-c:a", "pcm_s16le", tmp])
    os.replace(tmp, part)


def lufs(path, a, b):
    err = run(["-ss", str(a), "-to", str(b), "-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(m[-1]) if m else -20.0


def card_ass(path):
    """End card: title, part line, small call to action. The page draws the text, never the video model."""
    lines = [(CARD.get("title", ""), 210, "&H0078C8F0", 800, 1), (CARD.get("part", ""), 110, "&H00F2F2F2", 1010, 0),
             (CARD.get("cta", ""), 60, "&H00B8C4D0", 1180, 0)]
    sample = "".join(t for t, *_ in lines)
    arabic = bool(re.search(r"[\u0600-\u06FF]", sample))
    font = CARD.get("font") or ("Geeza Pro" if arabic and sys.platform == "darwin" else
                                "Noto Naskh Arabic" if arabic else "Georgia")
    styles, events = [], []
    for i, (text, size, colour, y, bold) in enumerate(lines):
        if not text:
            continue
        size = int(min(size, 960 / (0.5 * max(len(text), 1))))  # keep one line inside 1080 px
        styles.append(f"Style: L{i},{font},{size},{colour},&H000000FF,&H00000000,&H00000000,{bold},0,0,0,100,100,0,0,"
                      "1,0,0,5,60,60,0,1")
        events.append(f"Dialogue: 0,0:00:0{0.3 * i:.2f},0:00:30.00,L{i},,0,0,0,,{{\\pos(540,{y})\\fad(250,0)}}{text}")
    open(path, "w", encoding="utf-8").write(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding\n" + "\n".join(styles) + "\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(events) + "\n")
    return font


parts, lens = [], []
for i, c in enumerate(E["clips"]):
    src = os.path.join(ROOT, c["file"])
    a, b = float(c.get("start", 0)), float(c["end"])
    pad = float(c.get("pad", 0))  # hold the last frame: for takes whose speech runs to the end of the file
    n = b - a + pad
    out = os.path.join(TMP, f"p{i:02d}.mov")
    vf = os.path.join(ROOT, c["voice_file"]) if c.get("voice_file") else None
    if vf and os.path.exists(vf):
        # Locked external voice track (recorded / Gemini TTS / ElevenLabs) replaces the clip's Flow voice cleanly
        gain = max(-12.0, min(14.0, VOICE_LUFS - lufs(vf, 0, n) + float(c.get("gain_db", 0))))
        delay_ms = int(round(float(c.get("voice_delay", 0.0)) * 1000))
        vfilt = ("scale=1080:1920:flags=lanczos" + ENHANCE_VF + ",fps=30,format=yuv420p,setsar=1"
                 + (f",tpad=stop_mode=clone:stop_duration={pad}" if pad else ""))
        dly = f"adelay={delay_ms}|{delay_ms}," if delay_ms > 0 else ""
        fx = c.get("fx_db", -4.0)
        if fx in (None, "off") or not has_audio(src):
            afilt = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,{dly}volume={gain:.2f}dB,"
                     f"apad=whole_dur={n:.3f},atrim=0:{n:.3f},afade=t=in:d=0.03,"
                     f"afade=t=out:st={max(0.0, n - 0.06):.3f}:d=0.06[a]")
        else:
            # the clip's own sound (hits, doors, steps, room) stays under the dubbed voice; while the voice speaks it
            # is pushed down hard, so the take's own speech does not double the dub
            afilt = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,{dly}volume={gain:.2f}dB,"
                     f"apad=whole_dur={n:.3f},atrim=0:{n:.3f},asplit=2[vo][key];"
                     f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume={float(fx) + gain:.2f}dB,"
                     f"apad=whole_dur={n:.3f},atrim=0:{n:.3f}[fx];"
                     f"[fx][key]sidechaincompress=threshold=0.01:ratio=20:attack=5:release=250:makeup=1[fxd];"
                     f"[vo][fxd]amix=inputs=2:duration=first:normalize=0,afade=t=in:d=0.03,"
                     f"afade=t=out:st={max(0.0, n - 0.06):.3f}:d=0.06[a]")
        run(["-y", "-ss", str(a), "-to", str(b), "-i", src, "-i", vf,
             "-filter_complex", f"[0:v]{vfilt}[v];{afilt}", "-map", "[v]", "-map", "[a]",
             "-t", f"{n:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "pcm_s16le", out])
        if c.get("sfx"):
            add_sfx(out, c["sfx"], n)
        parts.append(out)
        lens.append(n)
        print(f"clip {i + 1:02d} {c['file']} + {c['voice_file']}: {n:.2f} s, gain {gain:+.1f} dB, "
              f"clip sound {'off' if fx in (None, 'off') else f'{fx} dB under the voice'}")
        continue
    gain = max(-12.0, min(14.0, VOICE_LUFS - lufs(src, a, b) + float(c.get("gain_db", 0))))
    run(["-y", "-ss", str(a), "-to", str(b), "-i", src,
         "-vf", "scale=1080:1920:flags=lanczos" + ENHANCE_VF + ",fps=30,format=yuv420p,setsar=1"
                + (f",tpad=stop_mode=clone:stop_duration={pad}" if pad else ""),
         "-af", f"aresample=48000,aformat=channel_layouts=stereo,volume={gain:.2f}dB,"
                + (f"apad=pad_dur={pad}," if pad else "")
                + f"afade=t=in:d=0.04,afade=t=out:st={n - 0.08:.3f}:d=0.08",
         "-t", f"{n:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "pcm_s16le", out])
    if c.get("sfx"):
        add_sfx(out, c["sfx"], n)
    parts.append(out)
    lens.append(n)
    print(f"clip {i + 1:02d} {c['file']}: {n:.2f} s, gain {gain:+.1f} dB")

COVER = E.get("cover", {})
STILL = ["-vf", "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,"
         "format=yuv420p,setsar=1", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "pcm_s16le"]
if COVER.get("start") and float(COVER.get("start_seconds", 0.3)) > 0:
    # the thumbnail is the film's first frames (a hard cut into clip 1): platforms take the grid picture from there
    cs = float(COVER.get("start_seconds", 0.3))
    still = os.path.join(TMP, "cover_start.mov")
    run(["-y", "-loop", "1", "-t", str(cs), "-i", os.path.join(ROOT, COVER["start"]), "-f", "lavfi", "-t", str(cs),
         "-i", "anullsrc=r=48000:cl=stereo"] + STILL + ["-t", str(cs), still])
    joined = os.path.join(TMP, "p00_cover.mov")
    run(["-y", "-i", still, "-i", parts[0], "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "pcm_s16le", joined])
    parts[0] = joined
    lens[0] += cs
    print(f"start cover: {cs} s of {COVER['start']}, then a cut into clip 1")

if CARD_S > 0 and COVER.get("end"):
    card = os.path.join(TMP, "card.mov")
    run(["-y", "-loop", "1", "-t", str(CARD_S), "-i", os.path.join(ROOT, COVER["end"]), "-f", "lavfi", "-t", str(CARD_S),
         "-i", "anullsrc=r=48000:cl=stereo"] + STILL + ["-t", str(CARD_S), card])
    parts.append(card)
    lens.append(CARD_S)
    print(f"end cover: {CARD_S} s of {COVER['end']}")
elif CARD_S > 0 and CARD.get("title"):
    font = card_ass(os.path.join(TMP, "card.ass"))
    card = os.path.join(TMP, "card.mov")
    # run inside TMP so the subtitles filter gets a plain file name (paths with spaces or colons break it)
    run(["-y", "-f", "lavfi", "-i", f"color=c=0x{CARD.get('background', '1c1014')}:s=1080x1920:r=30:d={CARD_S}",
         "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={CARD_S}", "-vf", "subtitles=card.ass,format=yuv420p",
         "-c:v", "libx264", "-crf", "14", "-c:a", "pcm_s16le", "-t", str(CARD_S), "card.mov"], cwd=TMP)
    parts.append(card)
    lens.append(CARD_S)
    print(f"end card: {CARD_S} s, font {font}")

inputs = []
for p in parts:
    inputs += ["-i", p]
fc, off = [], 0.0
starts = [0.0]
if D <= 0.01:
    # Crisp hard cuts: zero ghosting/double-exposure when cutting between shots in the same room
    pairs = "".join(f"[{i}:v][{i}:a]" for i in range(len(parts)))
    fc.append(f"{pairs}concat=n={len(parts)}:v=1:a=1[vcat][acat]")
    for i in range(1, len(parts)):
        off += lens[i - 1]
        starts.append(off)
    v, a = "[vcat]", "[acat]"
    total = off + lens[-1]
else:
    v, a = "[0:v]", "[0:a]"
    for i in range(1, len(parts)):
        off += lens[i - 1] - D
        starts.append(off)
        fc.append(f"{v}[{i}:v]xfade=transition=fade:duration={D}:offset={off:.3f}[v{i}]")
        fc.append(f"{a}[{i}:a]acrossfade=d={D}:c1=tri:c2=tri[a{i}]")
        v, a = f"[v{i}]", f"[a{i}]"
    total = off + lens[-1]

bed_db = float(MUSIC.get("db", -13))
if MUSIC.get("file"):
    mpath = os.path.join(ROOT, MUSIC["file"])
    dur_r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", mpath],
                           capture_output=True, text=True)
    mdur = float(dur_r.stdout.strip()) if dur_r.returncode == 0 and dur_r.stdout.strip() else 0.0
    bed_in = (["-stream_loop", "-1"] if mdur and mdur + 0.5 < total else []) + ["-i", mpath]
    fade_in = "afade=t=in:d=0.02," if MUSIC.get("raw") else f"afade=t=in:d=0.3,"
    bed_f = (f"[{len(parts)}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.2f},"
             f"{fade_in}afade=t=out:st={total - 1.5:.2f}:d=1.5,volume={bed_db}dB[bed]")
else:
    bed = os.path.join(ROOT, "out", "bed.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "make_bed.py"), f"{total:.2f}", bed,
                    "--sections", E.get("sections") or "0:tension", "--scale", MUSIC.get("scale", "hijaz"),
                    "--bpm", str(MUSIC.get("bpm", 92))], check=True)
    bed_in = ["-i", bed]
    bed_f = f"[{len(parts)}:a]aresample=48000,volume={bed_db}dB[bed]"
fc += [bed_f, f"{a}[bed]amix=inputs=2:duration=first:normalize=0[mix]", "[mix]loudnorm=I=-14:TP=-1.0:LRA=7[aout]"]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
run(["-y"] + inputs + bed_in + ["-filter_complex", ";".join(fc), "-map", v, "-map", "[aout]",
    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.2f}", "-movflags", "+faststart", OUT])
json.dump({"total": total, "starts": starts, "lens": lens, "cover_start": float(COVER.get("start_seconds", 0.3))
           if COVER.get("start") else 0.0}, open(os.path.join(TMP, "timing.json"), "w"))
print(f"{OUT}: {total:.2f} s; clip starts: " + ", ".join(f"{s:.2f}" for s in starts))
print("Next: python3 review_film.py <episode.json> <this file>  (format, loudness, every line in the mix, pictures).")

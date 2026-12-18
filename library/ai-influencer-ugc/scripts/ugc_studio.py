#!/usr/bin/env python3
"""Deterministic helper CLI for the ai-influencer-ugc skill.

Subcommands:
  init         Scaffold the full AI UGC character folder tree + BRIEF.md & PROGRESS.md
  dna-check    Lint Character_DNA_Plain.txt against forensic DNA rules
  script-check Lint a UGC script for 7-14 word pacing, hook, and spoken runtime
  mix          Deterministic 3-layer sound mix (Voice, Music, Action SFX w/ 0.05s fades, low-passed Ambient)
  qc-sheet     Generate a 9:16/16:9 contact sheet with safe-area guides (drawn on sheet only) + media probe

Needs: python3 (stdlib) + ffmpeg / ffprobe on PATH (for mix and qc-sheet).
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

BANNED_DNA_WORDS = [
    "gorgeous", "stunning", "beautiful", "handsome", "attractive", "pretty", "hot", "sexy",
    "cinematic", "masterpiece", "photorealistic", "hyperrealistic", "8k", "4k", "bokeh",
    "studio lighting", "dramatic lighting", "golden hour", "neon", "film grain",
    "coffee shop", "cafe", "kitchen", "office", "beach", "street", "park", "bedroom",
    "makeup", "lipstick", "eyeliner", "necklace", "earrings", "sunglasses", "jewelry",
    "flawless skin", "perfect skin",
]

ETHNIC_SHORTCUTS = [
    "asian", "european", "african", "latina", "latino", "hispanic", "caucasian", "middle eastern",
]

AGE_RANGE_PATTERNS = [
    r"\b(early|mid|late)[-\s]+(teens|twenties|thirties|forties|fifties|20s|30s|40s|50s)\b",
    r"\bin (her|his|their) (20s|30s|40s|50s|twenties|thirties|forties)\b",
    r"\b\d{2}\s*[-–to]+\s*\d{2}\s*(years?\s*old|yo)\b",
]


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.dir).resolve()
    name = args.name.strip()
    char_dir = root / name if root.name != name else root

    subdirs = [
        "BASE",
        "BIBLE/outfits",
        "SCENES/products",
        "B_ROLL/Lifestyle",
        "B_ROLL/Cinematic",
        "B_ROLL/Product",
        "B_ROLL/Screen_Recordings",
        "VOICE",
        "MOTION",
        "SOUND_LIBRARY/Ambient",
        "SOUND_LIBRARY/SFX",
        "SOUND_LIBRARY/Music",
        "CLIENT_DELIVERABLES/Scripts",
        "CLIENT_DELIVERABLES/Exports",
        "CLIENT_DELIVERABLES/Thumbnails",
        "CLIENT_DELIVERABLES/Consent",
    ]
    for sd in subdirs:
        (char_dir / sd).mkdir(parents=True, exist_ok=True)

    today = datetime.date.today().isoformat()
    brief = char_dir / "BRIEF.md"
    if not brief.exists():
        brief.write_text(
            f"# {name} — AI UGC Project Brief\n\n"
            f"- **Created:** {today}\n"
            f"- **Goal / Offer:** [fill]\n"
            f"- **Target Audience & Platform:** [9:16 Reels/TikTok/Shorts | 16:9 YouTube]\n"
            f"- **Emotion Profile (video-director):** [trust | warm | curious | proof | hype]\n"
            f"- **Money Agreement (Flow credits & voice):** Flow Nano Banana stills = 0 credits (Pro); "
            f"Flow video clip budget = [fill N credits]; Gemini TTS = [free / paid].\n"
            f"- **Verified Facts & Sources:**\n  - [Every claim or number in scripts must list its source here]\n"
            f"- **Likeness & Compliance:** Original synthetic character (or signed consent in `CLIENT_DELIVERABLES/Consent/`). "
            f"AI disclosure enabled where required.\n",
            encoding="utf-8",
        )

    progress = char_dir / "PROGRESS.md"
    if not progress.exists():
        progress.write_text(
            f"# {name} — Production Progress Log\n\n"
            f"## Status\n- [ ] Phase 1: Character DNA locked (`dna-check` PASS)\n"
            f"- [ ] Phase 2: Base Portrait locked (`BASE/CharacterBase_Final.png`) & registered in Flow\n"
            f"- [ ] Phase 3: Character Bible (10–12 stills) + Scenes + Product shots\n"
            f"- [ ] Phase 4: Voice locked (`VOICE/{name.lower()}_voice_base.wav`)\n"
            f"- [ ] Phase 5: Talking / Native-Audio Video clips (`clip_tools.mjs sheet` PASS)\n"
            f"- [ ] Phase 6: 4-Type B-Roll library populated\n"
            f"- [ ] Phase 7: 3-Layer Sound Mix (`ugc_studio.py mix`) + safe-area captions\n"
            f"- [ ] Phase 8: QC sheet + Eyes-Closed Listen Test + `CLIENT_DELIVERABLES/`\n\n"
            f"## Spend Log (Google Flow Confirm Cards)\n| Date | Clip / Batch | Credits | Refunded | Notes |\n|---|---|---|---|---|\n\n"
            f"## Rejected Takes\n| Take | Reason | Fix Applied |\n|---|---|---|\n",
            encoding="utf-8",
        )

    print(f"OK: initialized AI UGC workspace at {char_dir} ({len(subdirs)} folders, BRIEF.md, PROGRESS.md)")
    return 0


def cmd_dna_check(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"FAIL: file not found: {path}")
        return 1
    raw = path.read_text(encoding="utf-8").strip()
    # Extract DNA paragraph (text before IDENTITY ANCHORS if present)
    parts = re.split(r"(?im)^#*\s*identity\s+anchors\b.*$", raw, maxsplit=1)
    dna_block = re.sub(r"(?im)^#*\s*character\s+dna\s*:?\s*$", "", parts[0]).strip()
    lower = dna_block.lower()

    errors: list[str] = []
    warnings: list[str] = []

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", dna_block) if s.strip()]
    if not (4 <= len(sentences) <= 8):
        errors.append(f"DNA paragraph has {len(sentences)} sentences (target 4–6; allow up to 8).")

    if not re.search(r"\b\d{2}-year-old\b|\b\d{2}\s+years?\s+old\b", lower):
        errors.append("Missing exact integer age (e.g., '24-year-old').")

    for pat in AGE_RANGE_PATTERNS:
        m = re.search(pat, lower)
        if m:
            errors.append(f"Age range detected ({m.group(0)!r}); replace with one exact integer age.")

    for w in BANNED_DNA_WORDS:
        if re.search(r"\b" + re.escape(w) + r"\b", lower):
            errors.append(f"Banned non-DNA term found: {w!r} (keep DNA strictly facial anatomy + plain neutral shirt).")

    for eth in ETHNIC_SHORTCUTS:
        if re.search(r"\b" + re.escape(eth) + r"\b", lower):
            warnings.append(f"Broad ethnic shortcut {eth!r} found; prefer concrete eye/nose/hair/skin-undertone traits.")

    if not any(k in lower for k in ("pore", "imperfection", "freckle", "texture", "matte")):
        errors.append("Missing realistic skin texture cue (e.g., 'visible pores', 'matte natural texture', 'subtle imperfections').")

    if len(parts) < 2 or not parts[1].strip():
        warnings.append("Missing 'IDENTITY ANCHORS' checklist section below the paragraph (recommended 6–8 bullets for Flow Character Info).")

    if not any(k in lower for k in ("t-shirt", "shirt", "crew neck", "crew-neck", "top")):
        warnings.append("No plain neutral shirt mentioned (recommended plain black/beige crew-neck t-shirt to avoid female safety-filter refusals).")

    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print(f"OK: Character DNA passed ({len(sentences)} sentences, {len(dna_block.split())} words, 0 errors, {len(warnings)} warnings)")
    return 0


def cmd_script_check(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"FAIL: file not found: {path}")
        return 1
    raw = path.read_text(encoding="utf-8")
    # Strip markdown headers and bracketed stage directions
    clean_lines = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or (s.startswith("[") and s.endswith("]")):
            continue
        clean_lines.append(s)
    text = " ".join(clean_lines)
    words = text.split()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

    errors: list[str] = []
    warnings: list[str] = []

    if not words:
        print("FAIL: script has no spoken words.")
        return 1

    est_sec = len(words) / 2.6
    long_sents = [(i + 1, len(s.split()), s) for i, s in enumerate(sentences) if len(s.split()) > 16]
    if long_sents:
        for idx, wc, s in long_sents:
            errors.append(f"Sentence {idx} has {wc} words (target 7–14, hard max 16): {s[:70]!r}")

    if args.max_seconds and est_sec > args.max_seconds * 1.15:
        errors.append(f"Estimated duration {est_sec:.1f}s exceeds --max-seconds {args.max_seconds}s ({len(words)} words at 2.6 w/s).")

    first_wc = len(sentences[0].split()) if sentences else 0
    if first_wc > 12:
        warnings.append(f"Opening hook sentence has {first_wc} words; tighten to <=10 words for a crisp 0–3 s scroll-stop.")

    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    print(f"OK: script passed ({len(words)} words, {len(sentences)} sentences, ~{est_sec:.1f}s spoken, 0 errors, {len(warnings)} warnings)")
    return 0


def ffprobe_json(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        stderr=subprocess.DEVNULL,
    ).decode("utf-8")
    return json.loads(out)


def has_audio_stream(info: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in info.get("streams", []))


def cmd_mix(args: argparse.Namespace) -> int:
    vid = Path(args.video).resolve()
    out = Path(args.out).resolve()
    if not vid.exists():
        print(f"FAIL: input video not found: {vid}")
        return 1
    if vid == out:
        print("FAIL: refusing to overwrite source video; choose a new --out path.")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)

    info = ffprobe_json(vid)
    dur = float(info["format"]["duration"])
    target_i = -14.0 if args.target == "social" else -16.0

    inputs: list[str] = ["-i", str(vid)]
    filters: list[str] = []
    mix_labels: list[str] = []
    next_idx = 1

    # 1. Dialogue / Voice track (-6 to -8 dB relative anchor)
    voice_label = None
    if args.voice:
        vpath = Path(args.voice).resolve()
        if not vpath.exists():
            print(f"FAIL: voice file not found: {vpath}")
            return 1
        inputs += ["-i", str(vpath)]
        filters.append(f"[{next_idx}:a]highpass=f=80,volume=0dB,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[vo]")
        voice_label = "[vo]"
        mix_labels.append("[vo]")
        next_idx += 1
    elif has_audio_stream(info):
        filters.append(f"[0:a]highpass=f=80,volume=0dB,atrim=0:{dur:.3f}[vo]")
        voice_label = "[vo]"
        mix_labels.append("[vo]")

    # 2. Layer 1 — Ambient Base (-20 to -25 dB, default -22 dB + Low-Pass Filter)
    if args.ambient:
        apath = Path(args.ambient).resolve()
        if not apath.exists():
            print(f"FAIL: ambient file not found: {apath}")
            return 1
        inputs += ["-stream_loop", "-1", "-i", str(apath)]
        filters.append(
            f"[{next_idx}:a]atrim=0:{dur:.3f},asetpts=N/SR/TB,lowpass=f=3500,"
            f"volume={args.ambient_db}dB,afade=t=in:st=0:d=0.25,afade=t=out:st={max(0.0, dur - 0.35):.3f}:d=0.35[amb]"
        )
        mix_labels.append("[amb]")
        next_idx += 1

    # 3. Layer 2 — Action SFX (-15 to -18 dB, default -16 dB, 0.05s fade in & out)
    for idx_sfx, spec in enumerate(args.sfx or []):
        if ":" not in spec:
            print(f"FAIL: --sfx must be '<seconds>:<filepath>', got {spec!r}")
            return 1
        t_str, f_str = spec.split(":", 1)
        t_sec = float(t_str)
        spath = Path(f_str).resolve()
        if not spath.exists():
            print(f"FAIL: SFX file not found: {spath}")
            return 1
        s_info = ffprobe_json(spath)
        s_dur = float(s_info["format"]["duration"])
        delay_ms = int(round(t_sec * 1000))
        fade_out_st = max(0.0, s_dur - 0.05)
        inputs += ["-i", str(spath)]
        lbl = f"[sfx{idx_sfx}]"
        filters.append(
            f"[{next_idx}:a]afade=t=in:st=0:d=0.05,afade=t=out:st={fade_out_st:.3f}:d=0.05,"
            f"volume={args.sfx_db}dB,adelay={delay_ms}|{delay_ms},apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}{lbl}"
        )
        mix_labels.append(lbl)
        next_idx += 1

    # 4. Layer 3 — Music (-10 to -12 dB, ducked under voice if voice present)
    if args.music:
        mpath = Path(args.music).resolve()
        if not mpath.exists():
            print(f"FAIL: music file not found: {mpath}")
            return 1
        inputs += ["-stream_loop", "-1", "-i", str(mpath)]
        music_base = f"[mus_raw]"
        filters.append(
            f"[{next_idx}:a]atrim=0:{dur:.3f},asetpts=N/SR/TB,volume={args.music_db}dB,"
            f"afade=t=in:st=0:d=0.35,afade=t=out:st={max(0.0, dur - 0.5):.3f}:d=0.5{music_base}"
        )
        if voice_label:
            # Split voice for sidechain ducking + final mix
            filters.append(f"{voice_label}asplit=2[vo_mix][vo_sc]")
            mix_labels = ["[vo_mix]" if x == voice_label else x for x in mix_labels]
            filters.append(f"{music_base}[vo_sc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=250[mus]")
            mix_labels.append("[mus]")
        else:
            mix_labels.append(music_base)
        next_idx += 1

    if not mix_labels:
        print("FAIL: no audio tracks to mix (provide --voice, --ambient, --music, --sfx, or a video with audio).")
        return 1

    if len(mix_labels) == 1:
        filters.append(f"{mix_labels[0]}loudnorm=I={target_i}:TP=-1.0:LRA=11[aout]")
    else:
        joined = "".join(mix_labels)
        filters.append(
            f"{joined}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            f"loudnorm=I={target_i}:TP=-1.0:LRA=11[aout]"
        )

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("FAIL: ffmpeg mix error:", res.stderr.strip())
        return 1

    print(
        f"OK: mixed {len(mix_labels)} layer(s) -> {out} "
        f"(dur={dur:.2f}s, target={target_i:.0f} LUFS, ambient={args.ambient_db}dB, sfx={args.sfx_db}dB, music={args.music_db}dB)"
    )
    return 0


def cmd_qc_sheet(args: argparse.Namespace) -> int:
    vid = Path(args.video).resolve()
    out = Path(args.out).resolve()
    if not vid.exists():
        print(f"FAIL: video not found: {vid}")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)

    info = ffprobe_json(vid)
    vstream = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    if not vstream:
        print("FAIL: no video stream found")
        return 1
    w, h = int(vstream["width"]), int(vstream["height"])
    dur = float(info["format"]["duration"])
    cols, rows = args.cols, args.rows
    total_frames = cols * rows
    fps = max(0.2, total_frames / max(0.5, dur))

    # Draw safe-area guide lines on the QC contact sheet ONLY (never on the video)
    # Upper-third eye band (y=25%..38%) and bottom-third caption zone (y=67%)
    vf_parts = [f"fps={fps:.4f}", "scale=360:-2"]
    if h > w:
        vf_parts.append("drawbox=x=0:y=ih*0.25:w=iw:h=2:color=cyan@0.7:t=fill")
        vf_parts.append("drawbox=x=0:y=ih*0.38:w=iw:h=2:color=cyan@0.7:t=fill")
        vf_parts.append("drawbox=x=0:y=ih*0.67:w=iw:h=2:color=yellow@0.8:t=fill")
    vf_parts.append(f"tile={cols}x{rows}:padding=6:margin=6:color=black")

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(vid), "-frames:v", "1", "-vf", ",".join(vf_parts), str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("FAIL: ffmpeg qc-sheet error:", res.stderr.strip())
        return 1

    audio_ok = has_audio_stream(info)
    aspect = "9:16 portrait (safe-area guides drawn)" if h > w else "landscape/square"
    print(f"OK: wrote {out} ({w}x{h}, {dur:.2f}s, audio={audio_ok}, {aspect})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold AI UGC character workspace")
    p_init.add_argument("dir", help="Parent folder or character folder path")
    p_init.add_argument("--name", required=True, help="Character folder name (e.g., Amira)")
    p_init.set_defaults(func=cmd_init)

    p_dna = sub.add_parser("dna-check", help="Lint Character_DNA_Plain.txt against forensic DNA rules")
    p_dna.add_argument("file", help="Path to Character_DNA_Plain.txt")
    p_dna.set_defaults(func=cmd_dna_check)

    p_scr = sub.add_parser("script-check", help="Lint UGC script for 7-14 word pacing and duration")
    p_scr.add_argument("file", help="Path to script text file")
    p_scr.add_argument("--max-seconds", type=float, default=0, help="Optional maximum duration in seconds")
    p_scr.set_defaults(func=cmd_script_check)

    p_mix = sub.add_parser("mix", help="Apply 3-layer sound design mix + loudness normalization")
    p_mix.add_argument("--video", required=True, help="Input video file")
    p_mix.add_argument("--voice", help="Optional voiceover WAV/MP3 (replaces/adds dialogue)")
    p_mix.add_argument("--ambient", help="Ambient room-tone/wind track (looped + low-pass filtered)")
    p_mix.add_argument("--music", help="Background music track (sidechain-ducked under voice)")
    p_mix.add_argument("--sfx", action="append", help="Action SFX as '<seconds>:<filepath>' (repeatable)")
    p_mix.add_argument("--ambient-db", type=float, default=-22.0, help="Ambient dB level (default -22)")
    p_mix.add_argument("--sfx-db", type=float, default=-16.0, help="Action SFX dB level (default -16)")
    p_mix.add_argument("--music-db", type=float, default=-12.0, help="Music dB level before ducking (default -12)")
    p_mix.add_argument("--target", choices=["social", "general"], default="social", help="social=-14 LUFS, general=-16 LUFS")
    p_mix.add_argument("--out", required=True, help="Output MP4 path (must differ from --video)")
    p_mix.set_defaults(func=cmd_mix)

    p_qc = sub.add_parser("qc-sheet", help="Create QC contact sheet with portrait safe-area guides")
    p_qc.add_argument("video", help="Input MP4 file")
    p_qc.add_argument("out", help="Output PNG path")
    p_qc.add_argument("--cols", type=int, default=4)
    p_qc.add_argument("--rows", type=int, default=2)
    p_qc.set_defaults(func=cmd_qc_sheet)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

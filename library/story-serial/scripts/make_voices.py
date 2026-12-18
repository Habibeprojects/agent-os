"""Generate locked studio character voices (voices/vNN.wav) from episode.json using Gemini TTS.

Run:  python3 make_voices.py <episode.json> [--clips 1,2] [--model gemini-2.5-flash-preview-tts] [--dry-run] [--force]
Reads series.language, series.accent, cast.<id>.voice / tts_voice / tts_style, and clips[].timeline from episode.json.
Writes 24 kHz WAV files to voices/v01.wav ... voices/vNN.wav next to episode.json (0 Flow credits).
Existing voice files are skipped unless --force or --clips is explicitly given.
Requires GEMINI_API_KEY in the environment (never printed). Stdlib only.
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave

DEFAULT_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_VOICES = ("Fenrir", "Puck", "Algenib", "Orus", "Kore", "Aoede", "Charon", "Zephyr", "Leda", "Iapetus",
                  "Enceladus", "Autonoe")


def default_accent(lang):
    low = (lang or "").lower()
    if any(k in low for k in ("fusha", "msa", "modern standard")):
        return "clear expressive Modern Standard Arabic (Fusha) storytelling cadence, crisp pronunciation"
    if "algerian" in low:
        return "authentic everyday Algiers Algerian Darija street accent — never Modern Standard Arabic"
    if "tunisian" in low:
        return "authentic everyday Tunis Tunisian Darija street accent — never Modern Standard Arabic"
    if any(k in low for k in ("darija", "moroccan")):
        return ("authentic everyday Moroccan Darija accent (Casablanca/Marrakech street cadence), "
                "natural colloquial Moroccan pronunciation — never Modern Standard Arabic, never Egyptian or Gulf")
    if any(k in low for k in ("egyptian", "masri")):
        return ("authentic everyday Cairo Egyptian Arabic (Masri) street accent (hard g for ج) — "
                "never Modern Standard Arabic, never Gulf or Moroccan")
    if any(k in low for k in ("iraqi", "baghdadi")):
        return ("authentic everyday Baghdadi Iraqi Arabic street accent (natural Iraqi g/ch cadence) — "
                "never Modern Standard Arabic, never Egyptian or Levantine")
    if any(k in low for k in ("saudi white", "saudi", "riyadh", "najdi", "hijazi")):
        return ("authentic everyday Saudi White Dialect (clear modern urban Saudi Arabic spoken across Riyadh and Jeddah — "
                "never Modern Standard Arabic, never Egyptian or Levantine)")
    if any(k in low for k in ("gulf", "khaleeji", "emirati", "kuwaiti")):
        return ("authentic everyday Gulf Khaleeji Arabic street accent (Riyadh/Dubai cadence) — "
                "never Modern Standard Arabic, never Egyptian")
    if any(k in low for k in ("levantine", "shami", "syrian", "lebanese", "jordanian", "palestinian")):
        return ("authentic everyday Levantine Shami Arabic street accent (Damascus/Beirut/Amman cadence) — "
                "never Modern Standard Arabic")
    if "english" in low:
        return "natural everyday conversational English with contractions and lively rhythm"
    if "french" in low:
        return "natural everyday spoken French with casual rhythm — never stiff textbook French"
    if "spanish" in low:
        return "natural everyday conversational Spanish with lively street rhythm"
    return f"natural native street-level {lang}"


def assign_voices(cast):
    """Return {cast_id: gemini_prebuilt_voice_name}, keeping every speaker distinct."""
    out = {}
    used = {c["tts_voice"] for c in cast.values() if c.get("tts_voice")}
    pool = [v for v in DEFAULT_VOICES if v not in used]
    for cid, c in cast.items():
        if c.get("tts_voice"):
            out[cid] = c["tts_voice"]
        else:
            out[cid] = pool.pop(0) if pool else DEFAULT_VOICES[len(out) % len(DEFAULT_VOICES)]
    return out


def build_request(clip, cast, voice_map, lang, accent):
    spoken = [r for r in clip.get("timeline", []) if r.get("line")]
    if not spoken:
        return None, None
    speakers = []
    for r in spoken:
        if r["who"] not in speakers:
            speakers.append(r["who"])

    if len(speakers) == 1:
        cid = speakers[0]
        c = cast[cid]
        vname = voice_map[cid]
        style_bits = [c.get("voice", "").rstrip(".")]
        if c.get("tts_style"):
            style_bits.append(c["tts_style"].rstrip("."))
        acts = [r.get("action", "").strip() for r in spoken if r.get("action")]
        if acts:
            style_bits.append(f"Scene energy: {'; '.join(acts)}")
        text = " ".join(r["line"].strip() for r in spoken)
        prompt = (
            f"Perform the following line in {lang}.\n"
            f"Accent & dialect: {accent}.\n"
            f"Character voice & acting: {'. '.join(b for b in style_bits if b)}.\n"
            "Speak ONLY the exact dialogue below, naturally and expressively at brisk cartoon-story pace. "
            "Do NOT add any intro, commentary, translation, or extra words.\n\n"
            f"{text}"
        )
        speech_cfg = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vname}}}
        return prompt, speech_cfg

    # Two speakers in one clip: use Gemini TTS multiSpeakerVoiceConfig
    speaker_notes = []
    speaker_cfgs = []
    script_lines = []
    for cid in speakers:
        c = cast[cid]
        vname = voice_map[cid]
        note = c.get("voice", "").rstrip(".")
        if c.get("tts_style"):
            note += f"; {c['tts_style'].rstrip('.')}"
        speaker_notes.append(f"- {c['name']}: {note}")
        speaker_cfgs.append({"speaker": c["name"], "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vname}}})
    for r in spoken:
        script_lines.append(f"{cast[r['who']]['name']}: {r['line'].strip()}")
    prompt = (
        f"Perform the following dialogue in {lang}.\n"
        f"Accent & dialect: {accent}.\n"
        "Character voices:\n" + "\n".join(speaker_notes) + "\n"
        "Speak ONLY the exact lines below in order with lively, natural cartoon-story energy. "
        "Do NOT speak the character names and do NOT add any extra words.\n\n"
        + "\n".join(script_lines)
    )
    speech_cfg = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": speaker_cfgs}}
    return prompt, speech_cfg


def call_tts(api_key, model, prompt, speech_cfg):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": speech_cfg,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code in (429, 500, 503) and attempt < 5:
                if "PerDay" in body or "daily" in body.lower():
                    raise SystemExit(f"Gemini TTS daily quota exhausted (HTTP {e.code}): {body[:500]}")
                m = re.search(r'"retryDelay"\s*:\s*"(\d+)s"', body) or re.search(r"retry in (\d+(?:\.\d+)?)s", body, re.I)
                wait_s = int(float(m.group(1))) + 2 if m else (22 * attempt if e.code == 429 else 4 * attempt)
                print(f"  [HTTP {e.code}] rate limit/transient — waiting {wait_s} s before retry {attempt}/4...", flush=True)
                time.sleep(wait_s)
                continue
            raise SystemExit(f"Gemini TTS HTTP {e.code}: {body[:500]}")
        except urllib.error.URLError as e:
            if attempt < 5:
                time.sleep(4 * attempt)
                continue
            raise SystemExit(f"Gemini TTS network error: {e.reason}")
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    for p in parts:
        inline = p.get("inlineData") or p.get("inline_data")
        if inline and inline.get("data"):
            return base64.b64decode(inline["data"]), inline.get("mimeType") or inline.get("mime_type") or ""
    raise SystemExit(f"Gemini TTS returned no audio data: {json.dumps(data, ensure_ascii=False)[:400]}")


def save_wav(path, raw, mime):
    if "wav" in mime.lower() or raw[:4] == b"RIFF":
        with open(path, "wb") as f:
            f.write(raw)
        with wave.open(path, "rb") as w:
            return w.getnframes() / float(w.getframerate() or 24000)
    m = re.search(r"rate=(\d+)", mime)
    rate = int(m.group(1)) if m else 24000
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(raw)
    return len(raw) / (2.0 * rate)


def render_edge_clip(clip, cast, out_wav):
    spoken = [r for r in clip.get("timeline", []) if r.get("line")]
    if not spoken:
        return 0.0
    ff = os.environ.get("FFMPEG", "ffmpeg")
    edge_bin = shutil.which("edge-tts") or os.path.join(os.path.dirname(sys.executable), "edge-tts")
    if not os.path.exists(edge_bin):
        sys.exit("edge-tts not found; install with pip install edge-tts")
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for idx, r in enumerate(spoken):
            c = cast[r["who"]]
            ev = c.get("edge_voice") or ("ar-SA-ZariyahNeural" if "female" in (c.get("voice") or "").lower() else "ar-SA-HamedNeural")
            ep = c.get("edge_pitch") or "+0Hz"
            er = c.get("edge_rate") or "+5%"
            mp3 = os.path.join(td, f"p{idx}.mp3")
            wav = os.path.join(td, f"p{idx}.wav")
            subprocess.run([edge_bin, "--voice", ev, f"--pitch={ep}", f"--rate={er}",
                            "--text", r["line"].strip(), "--write-media", mp3], check=True)
            subprocess.run([ff, "-v", "error", "-y", "-i", mp3,
                            "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-45dB,areverse",
                            "-ac", "1", "-ar", "24000", wav], check=True)
            parts.append(wav)
        if len(parts) == 1:
            shutil.copyfile(parts[0], out_wav)
        else:
            gap = os.path.join(td, "gap.wav")
            subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                            "-t", "0.18", gap], check=True)
            lst = os.path.join(td, "list.txt")
            with open(lst, "w", encoding="utf-8") as f:
                for i, p in enumerate(parts):
                    if i:
                        f.write(f"file '{gap}'\n")
                    f.write(f"file '{p}'\n")
            subprocess.run([ff, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                            "-ac", "1", "-ar", "24000", out_wav], check=True)
    with wave.open(out_wav, "rb") as w:
        return w.getnframes() / float(w.getframerate() or 24000)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ap = argparse.ArgumentParser(description="Generate studio voices/vNN.wav from episode.json using Gemini or Edge TTS.")
    ap.add_argument("episode", help="Path to episode.json")
    ap.add_argument("--clips", help="Comma-separated clip numbers to generate/regenerate (e.g. 1,4)")
    ap.add_argument("--engine", choices=("gemini", "edge"), default="gemini", help="TTS engine: gemini or edge (default: gemini)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini TTS model (default: {DEFAULT_MODEL})")
    ap.add_argument("--dry-run", action="store_true", help="Print voice map and prompts without calling the API")
    ap.add_argument("--force", action="store_true", help="Overwrite existing voices/vNN.wav files")
    args = ap.parse_args()

    ep_path = os.path.abspath(args.episode)
    root = os.path.dirname(ep_path)
    E = json.load(open(ep_path, encoding="utf-8"))
    S, cast, clips = E["series"], E["cast"], E["clips"]
    lang = S["language"]
    accent = S.get("accent") or default_accent(lang)
    voice_map = assign_voices(cast)

    want = None
    if args.clips:
        try:
            want = {int(x) for x in args.clips.split(",") if x.strip()}
        except ValueError:
            sys.exit("--clips expects comma-separated integers, e.g. --clips 1,3")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if args.engine == "gemini" and not args.dry_run and not api_key:
        sys.exit("GEMINI_API_KEY is not set in the environment")

    vdir = os.path.join(root, "voices")
    if not args.dry_run:
        os.makedirs(vdir, exist_ok=True)

    print(f"Engine:   {args.engine}")
    print(f"Language: {lang}")
    print(f"Accent:   {accent}")
    if args.engine == "edge":
        print("Cast Edge map: " + ", ".join(
            f"{cid}->{c.get('edge_voice', 'default')}({c.get('edge_pitch', '+0Hz')},{c.get('edge_rate', '+5%')})"
            for cid, c in cast.items()))
    else:
        print("Cast TTS map: " + ", ".join(f"{cid}->{voice_map[cid]}" for cid in cast))

    made = 0
    for c in clips:
        n = c["n"]
        if want is not None and n not in want:
            continue
        prompt, speech_cfg = build_request(c, cast, voice_map, lang, accent)
        if not prompt:
            print(f"clip {n:02d}: no spoken line, skipping")
            continue
        out = os.path.join(vdir, f"v{n:02d}.wav")
        if os.path.exists(out) and not args.force and want is None and not args.dry_run:
            print(f"clip {n:02d}: voices/v{n:02d}.wav exists (pass --force or --clips {n} to regenerate)")
            continue
        if args.dry_run:
            print(f"\n--- clip {n:02d} -> voices/v{n:02d}.wav ({json.dumps(speech_cfg)}) ---")
            print(prompt)
            continue
        if args.engine == "edge":
            dur = render_edge_clip(c, cast, out)
        else:
            raw, mime = call_tts(api_key, args.model, prompt, speech_cfg)
            dur = save_wav(out, raw, mime)
        made += 1
        print(f"clip {n:02d} -> voices/v{n:02d}.wav ({dur:.2f} s, clip={c['seconds']} s)")
        if dur > c["seconds"] - 0.3:
            print(f"  WARN  voice is {dur:.2f} s for an {c['seconds']} s clip; trim wording or sync_voices.py will speed it up")

    if not args.dry_run:
        print(f"\nDone: {made} voice file(s) generated. Send the user clip 1 and each character's first line: "
              f"a person hears the voices before any clip is queued.")


if __name__ == "__main__":
    main()

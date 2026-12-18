#!/usr/bin/env python3
"""
Voice-over with ElevenLabs (REST API). In the Claude app the ElevenLabs
connector can be used instead; this script is for Claude Code.

STATUS: written against the documented text-to-speech endpoint and NOT run
against the live API from where it was written. First call = one short line.

Darija warning: synthetic Arabic voices lean towards standard Arabic or other
dialects. A Darija script read by them can sound foreign to Moroccans, and that
kills trust. Rules:
  1. A native speaker listens to EVERY generated Darija line before it is used.
  2. If it sounds off, use French voice-over, or record a real Moroccan voice
     (a phone voice note is enough and often performs better).
  3. Write Darija for the voice in Arabic script with vowels only where needed.

  set ELEVENLABS_API_KEY=...
  python3 gen_voice.py --text "..." --voice-id <id> --out 04_creatives/a1_vo.mp3 --approved
  python3 gen_voice.py --list-voices
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io/v1"


def call(path, key, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"error: ElevenLabs returned HTTP {e.code}: {e.read().decode(errors='replace')[:400]}")
    except Exception as e:
        sys.exit(f"error: request failed: {e}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--text"); p.add_argument("--text-file")
    p.add_argument("--voice-id"); p.add_argument("--out")
    p.add_argument("--model", default=os.environ.get("META_ADS_VOICE_MODEL", "eleven_multilingual_v2"))
    p.add_argument("--list-voices", action="store_true")
    p.add_argument("--approved", action="store_true")
    a = p.parse_args()
    key = os.environ.get("ELEVENLABS_API_KEY")
    if a.list_voices:
        if not key:
            sys.exit("error: set ELEVENLABS_API_KEY")
        for v in json.loads(call("/voices", key)).get("voices", []):
            labels = v.get("labels") or {}
            print(f"{v['voice_id']}  {v['name']:<24} {labels.get('language', '')} {labels.get('accent', '')}")
        return
    text = a.text or (Path(a.text_file).read_text(encoding="utf-8") if a.text_file else None)
    if not text or not a.voice_id or not a.out:
        sys.exit("error: need --text (or --text-file), --voice-id and --out")
    if not a.approved:
        print(f"DRY RUN (nothing spent). Would voice {len(text)} characters with voice {a.voice_id}, model {a.model}.")
        print("Add --approved after the owner agrees. Characters are billed against the ElevenLabs plan.")
        return
    if not key:
        sys.exit("error: set ELEVENLABS_API_KEY")
    audio = call(f"/text-to-speech/{a.voice_id}?output_format=mp3_44100_128", key,
                 {"text": text, "model_id": a.model})
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(audio)
    print(f"saved {out} ({len(audio) // 1024} KB). A native speaker must listen before this is used.")


if __name__ == "__main__":
    main()

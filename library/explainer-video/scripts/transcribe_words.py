"""Word times for a reference video or any audio: python3 transcribe_words.py <video-or-audio> <out.json> [--lang en]
Writes [{"w": word, "s": start, "e": end}] on the file's own clock, for clip_tools.mjs sheet --words.
Needs: pip install faster-whisper (first run downloads the "small" model, about 460 MB) and ffmpeg on PATH.
For our own voiced films use word_times.py instead: it corrects pauses against the line files.
"""
import json
import os
import subprocess
import sys

if len(sys.argv) < 3:
    sys.exit("usage: python3 transcribe_words.py <video-or-audio> <out.json> [--lang en]")
import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else None
# decode with ffmpeg (16 kHz mono float32) instead of faster-whisper's PyAV decoder, which breaks when PyAV updates
pcm = subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-i", src, "-f", "f32le", "-ac", "1",
                      "-ar", "16000", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, dtype=np.float32)
model = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8")
segments, info = model.transcribe(audio, word_timestamps=True, language=lang)
words = []
for seg in segments:
    for w in seg.words or []:
        words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
json.dump(words, open(out, "w", encoding="utf-8"), indent=1)
print(f"{out}: {len(words)} words, language {info.language}")

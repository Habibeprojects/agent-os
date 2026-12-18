"""Word times for a narration take: prints "start<TAB>end<TAB>word" lines.

Needs: faster-whisper (the studio venv has it, with small.en cached in tools/models; run with HF_HUB_OFFLINE=1 inside
Claude's sandbox). Usage:
    HF_HUB_OFFLINE=1 $STUDIO_PYTHON -I transcribe_words.py narration.mp3 > narration.words.tsv
Check the words against VOICEOVER.md: whisper spells sound-alikes its own way ("argon" for argan); a very short word
(0.1 s) may be a clipped one: listen there.
"""
import sys
from faster_whisper import WhisperModel

m = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = m.transcribe(sys.argv[1], language="en", word_timestamps=True)
for s in segs:
    for w in s.words:
        print(f"{w.start:.2f}\t{w.end:.2f}\t{w.word.strip()}")

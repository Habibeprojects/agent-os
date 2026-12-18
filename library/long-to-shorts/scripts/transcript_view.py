"""Readable timed transcript for picking moments.
Usage: python transcript_view.py <words.json> [out.md] [--gap 0.7]
words.json: transcribe_words.py output [{w,s,e}], word_times.py output {line: [...]}, or WhisperX-like JSON.
Prints one sentence per line as "[mm:ss.s - mm:ss.s] text" (breaks on . ? ! or a pause over --gap seconds) and
writes the same to out.md (default: next to words.json as transcript.md). Needs: python3 (stdlib only).
"""
import json
import sys
from pathlib import Path


def flatten(j):
    if isinstance(j, list):
        items = j
    elif isinstance(j.get("segments"), list):
        items = [w for s in j["segments"] for w in s.get("words", [])]
    elif isinstance(j.get("words"), list):
        items = j["words"]
    else:
        items = [w for v in j.values() if isinstance(v, list) for w in v]
    out = []
    for x in items:
        w = str(x.get("w", x.get("word", x.get("text", "")))).strip()
        s = x.get("s", x.get("start"))
        e = x.get("e", x.get("end", s))
        if w and s is not None:
            out.append((float(s), float(e), w))
    return sorted(out)


def ts(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def sentences(words, gap):
    cur, out = [], []
    for i, (s, e, w) in enumerate(words):
        cur.append((s, e, w))
        nxt = words[i + 1][0] if i + 1 < len(words) else None
        if w[-1:] in ".?!" or nxt is None or nxt - e > gap:
            out.append((cur[0][0], cur[-1][1], " ".join(x[2] for x in cur)))
            cur = []
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    gap = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.7
    if not args:
        sys.exit(__doc__)
    src = Path(args[0])
    out = Path(args[1]) if len(args) > 1 and args[1] != str(gap) else src.with_name("transcript.md")
    lines = [f"[{ts(s)} - {ts(e)}] {t}" for s, e, t in sentences(flatten(json.loads(src.read_text(encoding="utf-8"))), gap)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\n{len(lines)} sentences -> {out}")

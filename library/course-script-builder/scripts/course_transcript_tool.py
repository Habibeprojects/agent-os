from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

from faster_whisper import WhisperModel

VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS


@dataclass
class TranscriptResult:
    source: str
    duration_seconds: float | None
    language: str | None
    segment_count: int
    transcript_path: str
    srt_path: str
    txt_path: str
    status: str
    error: str | None = None


def sanitize_name(name: str) -> str:
    name = re.sub(r"[\\/:*?\"<>|]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name or "untitled"


def format_ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def discover_media(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix.lower() in MEDIA_EXTS else []
    return sorted([p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in MEDIA_EXTS])


def write_transcript_files(out_dir: Path, src: Path, info, segments: list[dict]) -> tuple[Path, Path, Path]:
    stem = sanitize_name(src.stem)
    transcript_md = out_dir / f"{stem}.md"
    transcript_txt = out_dir / f"{stem}.txt"
    transcript_srt = out_dir / f"{stem}.srt"

    full_text = "\n".join(seg["text"].strip() for seg in segments if seg["text"].strip()).strip()

    md_lines = [
        f"# {src.name}",
        "",
        f"- Source: `{src}`",
        f"- Language: `{getattr(info, 'language', None)}`",
        f"- Duration seconds: `{round(getattr(info, 'duration', 0.0) or 0.0, 2)}`",
        f"- Segments: `{len(segments)}`",
        "",
        "## Full transcript",
        "",
        full_text or "[empty]",
        "",
        "## Timestamped segments",
        "",
    ]
    for seg in segments:
        md_lines.append(f"- `{seg['start']:.2f}` → `{seg['end']:.2f}`: {seg['text'].strip()}")

    srt_lines = []
    for i, seg in enumerate(segments, start=1):
        srt_lines.extend([
            str(i),
            f"{format_ts(seg['start'])} --> {format_ts(seg['end'])}",
            seg['text'].strip(),
            "",
        ])

    transcript_md.write_text("\n".join(md_lines), encoding="utf-8")
    transcript_txt.write_text(full_text + ("\n" if full_text else ""), encoding="utf-8")
    transcript_srt.write_text("\n".join(srt_lines), encoding="utf-8")
    return transcript_md, transcript_srt, transcript_txt


def transcribe_one(model: WhisperModel, src: Path, out_dir: Path, language: str | None) -> TranscriptResult:
    try:
        segments_iter, info = model.transcribe(
            str(src),
            beam_size=5,
            vad_filter=True,
            word_timestamps=False,
            language=language,
            condition_on_previous_text=False,
        )
        segments = []
        for seg in segments_iter:
            segments.append({"start": float(seg.start), "end": float(seg.end), "text": seg.text})
        md_path, srt_path, txt_path = write_transcript_files(out_dir, src, info, segments)
        return TranscriptResult(
            source=str(src),
            duration_seconds=float(getattr(info, "duration", 0.0) or 0.0),
            language=getattr(info, "language", None),
            segment_count=len(segments),
            transcript_path=str(md_path),
            srt_path=str(srt_path),
            txt_path=str(txt_path),
            status="ok",
        )
    except Exception as exc:
        return TranscriptResult(
            source=str(src),
            duration_seconds=None,
            language=None,
            segment_count=0,
            transcript_path="",
            srt_path="",
            txt_path="",
            status="error",
            error=str(exc),
        )


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Transcribe local course media files with faster-whisper.")
    parser.add_argument("input", help="Course folder or single media file")
    parser.add_argument("--output", help="Output folder for transcripts. Defaults to <input>/transcripts")
    parser.add_argument("--model", default="tiny.en", help="Whisper model name, default tiny.en")
    parser.add_argument("--language", default="en", help="Language code, default en. Use auto to disable forcing.")
    parser.add_argument("--compute-type", default="int8", help="faster-whisper compute type, default int8")
    return parser.parse_args(list(argv))


def main(argv: Iterable[str]) -> int:
    args = parse_args(argv)
    src = Path(args.input).expanduser()
    if not src.exists():
        print(json.dumps({"status": "error", "error": f"Input not found: {src}"}, ensure_ascii=False))
        return 2

    out_root = Path(args.output).expanduser() if args.output else (src if src.is_dir() else src.parent) / "transcripts"
    out_root.mkdir(parents=True, exist_ok=True)

    media_files = discover_media(src)
    if not media_files:
        print(json.dumps({"status": "error", "error": f"No media files found in {src}"}, ensure_ascii=False))
        return 3

    language = None if str(args.language).lower() == "auto" else args.language
    model = WhisperModel(args.model, device="cpu", compute_type=args.compute_type)

    results = []
    for media in media_files:
        rel = media.relative_to(src) if src.is_dir() else Path(media.name)
        target_dir = out_root / rel.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        results.append(asdict(transcribe_one(model, media, target_dir, language)))

    manifest = {
        "status": "ok",
        "input": str(src),
        "output": str(out_root),
        "model": args.model,
        "language": language or "auto",
        "file_count": len(media_files),
        "results": results,
    }
    manifest_path = out_root / "transcript_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": "ok",
        "input": str(src),
        "output": str(out_root),
        "manifest": str(manifest_path),
        "file_count": len(media_files),
        "ok_count": sum(1 for r in results if r['status'] == 'ok'),
        "error_count": sum(1 for r in results if r['status'] != 'ok'),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

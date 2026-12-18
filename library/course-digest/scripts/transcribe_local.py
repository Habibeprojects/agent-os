"""Batch-transcribe local course media from raw_plan.json into _external/NNN.vtt.

    uv run --with mlx-whisper python3 transcribe_local.py --source COURSE_DIR --project DIGEST_DIR

On Apple Silicon (macOS arm64) uses mlx-whisper (GPU Metal, ~40x real-time) with the model loaded once in memory.
On other platforms falls back to faster-whisper if installed. Resumable, atomic VTT writes, copies duplicate media.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
import time
from pathlib import Path


def transcribe_mlx(todo: list[dict], src: Path, ext: Path, model: str, lang: str, prompt: str) -> dict[str, Path]:
    import mlx_whisper
    from mlx_whisper.writers import get_writer

    writer = get_writer("vtt", str(ext))
    by_media: dict[str, Path] = {}
    total_sec = sum(x["duration_ms"] for x in todo) / 1000.0
    done_sec = 0.0
    t0 = time.time()

    for idx, item in enumerate(todo, start=1):
        n = item["n"]
        mrel = item.get("media") or item.get("mp4")
        media = src / mrel
        vtt_out = ext / f"{n:03d}.vtt"
        by_media[mrel] = vtt_out
        dur_s = item["duration_ms"] / 1000.0
        if vtt_out.exists() and vtt_out.stat().st_size > 50:
            done_sec += dur_s
            print(f"[{idx}/{len(todo)}] CACHED L{n:03d} ({dur_s/60:.1f}m): {item['title']}", flush=True)
            continue
        t_start = time.time()
        res = mlx_whisper.transcribe(
            str(media),
            path_or_hf_repo=model,
            language=lang,
            condition_on_previous_text=False,
            initial_prompt=prompt or None,
            fp16=True,
            verbose=False,
        )
        tmp_stem = f"_tmp_{n:03d}"
        writer(res, str(ext / tmp_stem))
        (ext / f"{tmp_stem}.vtt").replace(vtt_out)
        dt = time.time() - t_start
        done_sec += dur_s
        avg_speed = done_sec / max(0.1, time.time() - t0)
        eta_m = ((total_sec - done_sec) / max(0.1, avg_speed)) / 60
        print(f"[{idx}/{len(todo)}] L{n:03d} {dur_s/60:5.1f}m -> {dt:5.1f}s ({dur_s/max(0.1,dt):4.1f}x RT) | ETA {eta_m:4.1f}m | {item['title']}", flush=True)
    return by_media


def fmt_vtt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def transcribe_faster_whisper(todo: list[dict], src: Path, ext: Path, model_size: str, lang: str, prompt: str) -> dict[str, Path]:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="auto", compute_type="auto")
    by_media: dict[str, Path] = {}
    for idx, item in enumerate(todo, start=1):
        n = item["n"]
        mrel = item.get("media") or item.get("mp4")
        vtt_out = ext / f"{n:03d}.vtt"
        by_media[mrel] = vtt_out
        if vtt_out.exists() and vtt_out.stat().st_size > 50:
            print(f"[{idx}/{len(todo)}] CACHED L{n:03d}: {item['title']}", flush=True)
            continue
        segs, _ = model.transcribe(str(src / mrel), language=lang, initial_prompt=prompt or None, condition_on_previous_text=False)
        lines = ["WEBVTT", ""]
        for s in segs:
            lines.append(f"{fmt_vtt_ts(s.start)} --> {fmt_vtt_ts(s.end)}")
            lines.append(s.text.strip())
            lines.append("")
        tmp = ext / f"_tmp_{n:03d}.vtt"
        tmp.write_text("\n".join(lines), encoding="utf-8")
        tmp.replace(vtt_out)
        print(f"[{idx}/{len(todo)}] L{n:03d} done: {item['title']}", flush=True)
    return by_media


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--model", default="mlx-community/whisper-large-v3-turbo")
    ap.add_argument("--fw-model", default="large-v3-turbo")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--backend", choices=["auto", "mlx", "faster-whisper"], default="auto")
    args = ap.parse_args()

    src = Path(args.source).resolve()
    proj = Path(args.project).resolve()
    ext = proj / "_external"
    ext.mkdir(parents=True, exist_ok=True)
    plan = json.loads((proj / "raw_plan.json").read_text(encoding="utf-8"))
    todo = [x for x in plan if (x.get("media") or x.get("mp4")) and not (x.get("duplicate_of") or x.get("duplicate_mp4_of"))]

    use_mlx = args.backend == "mlx" or (args.backend == "auto" and platform.system() == "Darwin" and platform.machine() == "arm64")
    if use_mlx:
        by_media = transcribe_mlx(todo, src, ext, args.model, args.lang, args.prompt)
    else:
        by_media = transcribe_faster_whisper(todo, src, ext, args.fw_model, args.lang, args.prompt)

    for item in plan:
        dup = item.get("duplicate_of") or item.get("duplicate_mp4_of")
        if dup and dup in by_media:
            src_vtt = by_media[dup]
            dst_vtt = ext / f"{item['n']:03d}.vtt"
            if src_vtt.exists() and not dst_vtt.exists():
                shutil.copyfile(src_vtt, dst_vtt)
                print(f"Copied duplicate L{item['n']:03d} from {src_vtt.name}", flush=True)


if __name__ == "__main__":
    main()

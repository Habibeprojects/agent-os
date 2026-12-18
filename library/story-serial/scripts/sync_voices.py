"""Align external studio voices (voices/vNN.wav) to each kept Flow clip's lip-movement speech window.

Run:  python3 sync_voices.py <episode.json> [--clips 1,2] [--dry-run]
Reads checks.json (kept video clip per n) and voices/vNN.(wav|mp3|m4a).
Measures the active speech span of the raw Flow video clip's audio (mouth motion timing) and the active speech span of
the external studio voice, then trims leading silence, applies gentle atempo (clamped 0.90-1.12), and adds the exact
start offset to produce voices/vNN_sync.wav (48 kHz stereo PCM).
build_edit.py automatically picks voices/vNN_sync.wav with voice_delay 0.0 (eliminating trailing dubbing lag).

Needs: ffmpeg and ffprobe on PATH (or FFMPEG / FFPROBE set), pip install numpy.
"""
import argparse
import json
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")
MIN_TEMPO, MAX_TEMPO = 0.96, 1.12


def media_dur(path):
    r = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else 0.0


def active_span(path):
    """Return (start_s, end_s, total_s) of active speech energy using 20 ms RMS frames."""
    import numpy as np
    r = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    samples = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    sr = 16000
    total = len(samples) / float(sr)
    frame = 320  # 20 ms
    nframes = len(samples) // frame
    if nframes < 3:
        return 0.0, total, total
    rms = np.sqrt(np.mean(samples[:nframes * frame].reshape(nframes, frame) ** 2, axis=1))
    p95 = float(np.percentile(rms, 95))
    if p95 < 0.008:
        return None  # near-silent track
    thr = max(0.018, 0.24 * p95)
    active = np.where(rms >= thr)[0]
    if len(active) == 0:
        return None
    return float(active[0] * 0.02), float((active[-1] + 1) * 0.02), total


def timeline_span(clip):
    prev, first, last = 0.0, None, None
    for r in clip.get("timeline", []):
        if r.get("line"):
            first = prev if first is None else first
            last = float(r["to"])
        prev = float(r["to"])
    return (first or 0.0, last or float(clip["seconds"]))


def find_voice(root, n):
    for ext in ("wav", "mp3", "m4a"):
        cand = os.path.join(root, "voices", f"v{n:02d}.{ext}")
        if os.path.exists(cand):
            return cand
    return None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ap = argparse.ArgumentParser(description="Lip-sync align voices/vNN.wav to kept clips -> voices/vNN_sync.wav.")
    ap.add_argument("episode", help="Path to episode.json")
    ap.add_argument("--clips", help="Comma-separated clip numbers to align (default: all)")
    ap.add_argument("--dry-run", action="store_true", help="Print computed alignment without writing files")
    args = ap.parse_args()

    ep_path = os.path.abspath(args.episode)
    root = os.path.dirname(ep_path)
    E = json.load(open(ep_path, encoding="utf-8"))
    cj = os.path.join(root, "checks.json")
    if not os.path.exists(cj):
        sys.exit("checks.json is missing: generate and check clips with check_clip.py first")
    checks = json.load(open(cj, encoding="utf-8"))

    want = None
    if args.clips:
        try:
            want = {int(x) for x in args.clips.split(",") if x.strip()}
        except ValueError:
            sys.exit("--clips expects comma-separated integers, e.g. --clips 1,3")

    print(f"{'clip':>4} {'vid_speech':>13} {'tts_speech':>13} {'trim':>6} {'tempo':>6} {'delay':>6} {'out_dur':>8}")
    done = 0
    for c in E["clips"]:
        n = c["n"]
        if want is not None and n not in want:
            continue
        k = checks.get(str(n), {})
        take = k.get("takes", {}).get(k.get("keep"))
        vf = find_voice(root, n)
        if not take or not vf:
            print(f"{n:>4}  skipped ({'no kept take' if not take else 'no voices/vNN file'})")
            continue
        clip_path = os.path.join(root, take["file"])
        clip_dur = float(take.get("duration") or media_dur(clip_path) or c["seconds"])
        vspan = active_span(clip_path)
        if vspan:
            v_start, v_end, _ = vspan
        else:
            v_start, v_end = timeline_span(c)
        tspan = active_span(vf)
        if not tspan:
            sys.exit(f"clip {n:02d}: could not detect speech energy in {vf}")
        t_start, t_end, _ = tspan

        trim_lead = max(0.0, t_start - 0.03)
        trim_end = t_end + 0.08
        tts_active = max(0.3, trim_end - trim_lead)
        safe_end = max(1.0, clip_dur - 0.30)
        target_end = min(v_end, safe_end)
        target_span = max(0.5, target_end - v_start)

        raw_tempo = tts_active / target_span
        if raw_tempo < 0.88:
            # Punchy short TTS line: keep 1.00x natural energy so build_edit.py trims tightly right after the line
            tempo = 1.0
        elif abs(raw_tempo - 1.0) <= 0.025 and (v_start + tts_active) <= safe_end:
            tempo = 1.0
        else:
            tempo = max(MIN_TEMPO, min(MAX_TEMPO, raw_tempo))
        scaled_dur = tts_active / tempo
        delay_s = max(0.0, min(v_start, safe_end - scaled_dur))
        out_dur = delay_s + scaled_dur

        print(f"{n:>4} {v_start:5.2f}-{v_end:5.2f}s {t_start:5.2f}-{t_end:5.2f}s "
              f"{trim_lead:5.2f}s {tempo:5.3f}x {delay_s:5.2f}s {out_dur:7.2f}s")
        if args.dry_run:
            continue

        out_path = os.path.join(root, "voices", f"v{n:02d}_sync.wav")
        delay_ms = int(round(delay_s * 1000))
        chain = [f"atrim=start={trim_lead:.3f}:end={trim_end:.3f}", "asetpts=PTS-STARTPTS"]
        if abs(tempo - 1.0) > 0.001:
            chain.append(f"atempo={tempo:.4f}")
        chain.append("aresample=48000,aformat=channel_layouts=stereo")
        if delay_ms > 0:
            chain.append(f"adelay={delay_ms}|{delay_ms}")
        chain.append("afade=t=in:d=0.015")
        r = subprocess.run([FF, "-v", "error", "-y", "-i", vf, "-af", ",".join(chain), "-c:a", "pcm_s16le", out_path],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"clip {n:02d} ffmpeg sync failed:\n{r.stderr[-1000:]}")
        done += 1

    if not args.dry_run:
        print(f"\nDone: wrote {done} lip-synced file(s) -> voices/vNN_sync.wav (build_edit.py picks these automatically with voice_delay 0.0).")


if __name__ == "__main__":
    main()

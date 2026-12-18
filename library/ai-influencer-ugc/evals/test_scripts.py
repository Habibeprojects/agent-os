#!/usr/bin/env python3
"""Offline smoke test for ai-influencer-ugc/scripts/ugc_studio.py (0 network, 0 credits)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "ugc_studio.py"


def run(args: list[str], expect_ok: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    if expect_ok and res.returncode != 0:
        raise AssertionError(f"Expected exit 0 for {args}, got {res.returncode}:\n{res.stdout}\n{res.stderr}")
    if not expect_ok and res.returncode == 0:
        raise AssertionError(f"Expected non-zero exit for {args}, got 0:\n{res.stdout}")
    return res


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="ugc_test_") as td:
        tmp = Path(td)

        # 1. init
        r = run(["init", str(tmp), "--name", "Amira"])
        assert "OK:" in r.stdout
        char = tmp / "Amira"
        assert (char / "BASE").is_dir()
        assert (char / "BIBLE" / "outfits").is_dir()
        assert (char / "CLIENT_DELIVERABLES" / "Consent").is_dir()
        assert (char / "BRIEF.md").is_file()
        assert (char / "PROGRESS.md").is_file()

        # 2. dna-check PASS
        good_dna = char / "BASE" / "Character_DNA_Plain.txt"
        good_dna.write_text(
            "CHARACTER DNA\n"
            "A 26-year-old woman with an oval face shape and a defined jawline. "
            "Medium-height cheekbones and balanced facial proportions. "
            "Almond-shaped dark brown eyes with a calm, confident gaze and gently arched medium eyebrows. "
            "Straight medium-width nose and full natural lips. "
            "Shoulder-length wavy dark brown hair with a middle part and light natural flyaways. "
            "Medium warm-toned skin with matte natural texture and faint visible pores, wearing a plain beige crew-neck t-shirt.\n\n"
            "IDENTITY ANCHORS\n"
            "- 26-year-old woman, oval face, defined jawline\n"
            "- Almond dark brown eyes, calm direct gaze\n",
            encoding="utf-8",
        )
        r = run(["dna-check", str(good_dna)], expect_ok=True)
        assert "OK:" in r.stdout

        # 3. dna-check FAIL (age range + banned glamour/scenery terms)
        bad_dna = char / "BASE" / "bad_dna.txt"
        bad_dna.write_text(
            "A gorgeous woman in her mid-twenties sitting in a coffee shop with cinematic lighting and flawless skin.",
            encoding="utf-8",
        )
        r = run(["dna-check", str(bad_dna)], expect_ok=False)
        assert "Age range detected" in r.stdout and "Banned non-DNA term" in r.stdout

        # 4. script-check PASS & FAIL
        good_scr = char / "MOTION" / "good_script.txt"
        good_scr.write_text(
            "Watch closely—this presenter was built with AI.\n"
            "Same face and same voice across every scene.\n"
            "No studio booking and no reshoots needed.\n"
            "Comment UGC for a quick sample.\n",
            encoding="utf-8",
        )
        run(["script-check", str(good_scr), "--max-seconds", "20"], expect_ok=True)

        bad_scr = char / "MOTION" / "bad_script.txt"
        bad_scr.write_text(
            "This single ridiculously long run on sentence keeps rambling without pausing for way more than sixteen spoken words which ruins lip sync pacing completely.\n",
            encoding="utf-8",
        )
        run(["script-check", str(bad_scr)], expect_ok=False)

        # 5. Synthetic 9:16 clip + voice + ambient + music + sfx -> mix & qc-sheet
        vid = char / "MOTION" / "draft.mp4"
        vo = char / "VOICE" / "vo.wav"
        amb = char / "SOUND_LIBRARY" / "Ambient" / "room.wav"
        mus = char / "SOUND_LIBRARY" / "Music" / "bed.wav"
        sfx = char / "SOUND_LIBRARY" / "SFX" / "tap.wav"
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=#223344:s=360x640:d=3:r=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid)])
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", str(vo)])
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=2", str(amb)])
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=2", str(mus)])
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.3", str(sfx)])

        # Overwrite refusal check
        run(["mix", "--video", str(vid), "--voice", str(vo), "--out", str(vid)], expect_ok=False)

        # Real 4-layer mix
        mixed = char / "MOTION" / "final_mixed.mp4"
        r = run([
            "mix",
            "--video", str(vid),
            "--voice", str(vo),
            "--ambient", str(amb),
            "--music", str(mus),
            "--sfx", f"1.0:{sfx}",
            "--target", "social",
            "--out", str(mixed),
        ], expect_ok=True)
        assert mixed.exists() and mixed.stat().st_size > 1000
        assert "mixed 4 layer(s)" in r.stdout

        # QC sheet
        sheet = char / "MOTION" / "final_qc.png"
        r = run(["qc-sheet", str(mixed), str(sheet), "--cols", "3", "--rows", "1"], expect_ok=True)
        assert sheet.exists() and sheet.stat().st_size > 1000
        assert "9:16 portrait" in r.stdout

    print("ALL SMOKE TESTS PASSED (init, dna-check, script-check, mix 4-layer, overwrite-guard, qc-sheet)")


if __name__ == "__main__":
    main()

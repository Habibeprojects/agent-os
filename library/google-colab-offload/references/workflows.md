# Google Colab Offload Workflows

## Contents
1. [Balance Check & 3-Second GPU Verification](#1-balance-check--3-second-gpu-verification)
2. [Private Uncensored AI (24 GB Cloud GPU, Port 11435)](#2-private-uncensored-ai-24-gb-cloud-gpu-port-11435)
3. [Batch Audio & Video Transcription (Whisper large-v3-turbo)](#3-batch-audio--video-transcription-whisper-large-v3-turbo)
4. [Headless 3D Blender Rendering & Camera-Locked Video](#4-headless-3d-blender-rendering--camera-locked-video)
5. [Docs-to-Granular Second-by-Second Video Prompting](#5-docs-to-granular-second-by-second-video-prompting)
6. [General Custom GPU Offload (PyTorch, OCR, Embeddings, FFmpeg)](#6-general-custom-gpu-offload-pytorch-ocr-embeddings-ffmpeg)

All script paths below are relative to this skill folder (`~/.agents/skills/google-colab-offload/`).

---

## 1. Balance Check & 3-Second GPU Verification
Use when checking remaining GPU budget or verifying Colab access after sign-in.

1. Run `colab usage` and convert balance to dollars (`CU * 0.0999`).
2. Time starter GPU boot: `colab new -s verify-gpu --gpu T4`.
3. Optional live green GPU meter in Chrome: `colab url -s verify-gpu --open`.
4. Run speed check: `colab exec -s verify-gpu -f scripts/gpu_speed_test.py`.
5. Shut down: `colab stop -s verify-gpu` and verify `colab sessions` shows `Active assignments: 0`.
6. Report table: `Balance ($ & CU) | Starter GPU Boot Time (s) | GPU Speedup | Active GPUs Remaining (0)`.

---

## 2. Private Uncensored AI (24 GB Cloud GPU, Port 11435)
Runs Ollama inside a private Colab VM over an encrypted SSH tunnel on **local port 11435** (avoiding any conflict with local Ollama on 11434) with `0.0 GB` local VRAM.

1. Launch GPU + primary model (`huihui_ai/qwen3-abliterated:14b`, auto-falls back to `T4` + `dolphin-llama3:8b` if `L4` is busy):
   ```bash
   python3 scripts/run_uncensored_colab.py --gpu L4 --session uncensored-live --keep
   ```
2. Open the encrypted SSH tunnel forwarding local `11435` -> Colab `11434`:
   ```bash
   ssh -f -N -o StrictHostKeyChecking=no -o ExitOnForwardFailure=yes \
     -o ProxyCommand='colab ssh -s uncensored-live --proxy-mode' \
     -L 11435:127.0.0.1:11434 root@colab
   ```
3. Verify tunnel health: `curl -s http://127.0.0.1:11435/api/tags` returns JSON models list.
4. Open `scripts/chat_ui.html` in the browser (`open scripts/chat_ui.html` on macOS).
5. Report table from `uncensored_receipt.json`: `Boot Time | Model Pull | Cloud VRAM Used | Laptop VRAM (0.0 GB) | Speed (tok/s) | Est. Cost / 10 min (~4¢ on L4)`.
6. **Add a second hot model on the same GPU (live switching):**
   ```bash
   colab exec -s uncensored-live -- "!ollama pull dolphin-llama3:8b"
   ```
   Confirm both models show in `curl -s http://127.0.0.1:11435/api/tags`.
7. **Shutdown when the user finishes chatting:**
   Kill the local `11435` SSH tunnel process, run `colab stop -s uncensored-live`, and verify `colab sessions` shows `Active assignments: 0`.
   *Policy note:* Private interactive sessions fit Colab's intended use; never host a 24/7 public API server.

---

## 3. Batch Audio & Video Transcription (Whisper large-v3-turbo)
Transcribes `.mp3`, `.wav`, `.m4a`, `.mp4`, `.mov`, `.mkv`, `.flac`, `.ogg`, `.webm`, `.aac` at ~14–20x realtime (~1¢ per hour of audio).

1. Confirm media files exist in the target input folder (automatically skips `README.txt` and non-media files).
2. Run:
   ```bash
   python3 scripts/run_media_factory.py --input-dir <input_folder> --output-dir <output_folder>
   ```
   (Defaults to `--gpu T4`, falls back to `L4`, auto-stops the GPU in `finally:`.)
3. Verify `.srt` files and `batch_receipt.json` exist and are non-empty in `<output_folder>`.
4. Confirm `colab sessions` shows `Active assignments: 0`.
5. Report table: `Recording | Audio Length | Transcribe Time | Speed (x) | Saved .srt | Est. Cost (¢)`.

*Laptop sleep note:* On Google AI Plus / Pro, keep the computer awake while the job runs. Google AI Ultra supports up to 24h background execution.

---

## 4. Headless 3D Blender Rendering & Camera-Locked Video
Installs Blender 5.2 LTS headless on Colab (`T4` GPU, Cycles OptiX), renders frames to H.264 MP4, downloads locally, and stops the VM. Typical 5s (120 frames @ 24fps) pass costs `< 1¢`.

1. **Default demo shot (blueprint rising into sunlit coffee shop):**
   ```bash
   python3 scripts/live_blender_colab.py --out <output.mp4>
   ```
2. **Custom 3D scenes (product shot, overhead city flythrough, architectural walkthrough):**
   Copy `scripts/live_blender_colab.py` to a working project script, customize `scene_code` (geometry, lighting, camera keyframes, frame count), and run it so the script's `finally: colab stop` guarantees cleanup.
3. Verify the downloaded MP4 plays and has expected duration (`ffprobe`), and confirm `colab sessions` shows `Active assignments: 0`.
4. **Styling the rough 3D camera pass into photoreal cinema video:**
   - **Zero extra subscription (the user default):** Feed the rendered MP4 or keyframe stills into **Google Flow** (via `google-flow` / `ai-influencer-ugc` skills) after checking Flow credit budget with the user.
   - **If Higgsfield MCP is explicitly connected and the user approves credit spend:**
     1. Upload MP4 via Higgsfield two-step media flow (`media_upload` -> PUT bytes -> `media_confirm`).
     2. Iterate cheaply on `magi_2` first (`video_references` = confirmed media ID, `duration` matching clip, `aspect_ratio: "16:9"`, `resolution: "1080p"`, `generate_audio: true`; omit `start_image` when `video_references` is set).
     3. Download to `./higgsfield_magi2_v1.mp4` (increment `v2`, `v3` per iteration).
     4. Reserve flagship 4K (`seedance_2_5` / `kling_4_0`) only for final approved hero shots.

---

## 5. Docs-to-Granular Second-by-Second Video Prompting
Use when preparing a camera-locked prompt for any video model (Veo 3.1, Omni, MAGI-2, Seedance 2.5, Kling).

1. Read the target model's official docs URL first to verify exact supported parameters (`mode`, `duration`, `resolution`, `aspect_ratio`, `audio`, camera syntax).
2. Draft a beat-by-beat timeline (e.g., `0–3s`, `3–7s`, `7–10s`) tailored to those exact parameters.
3. Wait for the user to approve the beat breakdown.
4. Render a matching headless 3D Blender camera pass on Colab (`--gpu T4`) to lock framing 1-to-1 as the video reference.

---

## 6. General Custom GPU Offload (PyTorch, OCR, Embeddings, FFmpeg)
Use whenever a coding, research, or media task would be slow or overheat the user's laptop CPU.

- **One-shot self-cleaning job (preferred):**
  ```bash
  colab run --gpu T4 path/to/job.py arg1 arg2
  ```
  Provisions a fresh VM, streams stdout cleanly (`[colab]` logs go to stderr), propagates exit codes, and releases the VM automatically even on error.
- **Multi-step job needing uploaded data or installed packages:**
  ```bash
  colab new -s <job-name> --gpu T4
  colab install -s <job-name> <pkg1> <pkg2>
  colab upload -s <job-name> ./local_input /content/input
  colab exec -s <job-name> -f ./remote_script.py
  colab download -s <job-name> /content/output ./local_output
  colab stop -s <job-name>
  colab sessions
  ```
- **Kernel persistence note:** Variables and imports persist across `colab exec` calls in the same session; working directory defaults to `/content`.
- **Parallel agent isolation:** Pass global `--config /tmp/<job>.json` before subcommands so concurrent jobs do not collide on `~/.config/colab-cli/sessions.json`.

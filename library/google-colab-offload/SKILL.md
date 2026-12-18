---
name: google-colab-offload
description: Offloads GPU-heavy compute, batch Whisper audio/video transcription, headless 3D Blender Cycles rendering, and private open-weight Ollama models onto Google Colab NVIDIA cloud GPUs included in the user's Google AI plan via `google-colab-cli` or Colab MCP. Use proactively whenever a task benefits from a cloud GPU instead of the local laptop—including PyTorch/ML training, embeddings, OCR, video/audio batch transcription, headless Blender 3D camera passes, running 8B–14B open-weight LLMs privately with 0 GB local VRAM, checking Colab compute-unit balance, or when the user asks to run or offload work on Google Colab.
---

# Google Colab Cloud GPU Offload

## Rules that always hold
- **Approval gate first:** Ask before paying for any external SaaS (such as Higgsfield—prefer the user's already-paid Google Flow for video styling), creating accounts, or sending/publishing outputs. Running on Colab Compute Units (CU) bundled in the user's paid Google AI plan never bills his card (at 0 CU Google drops back to the free tier).
- **Zero idle burn:** Prefer ephemeral `colab run --gpu <GPU> script.py` for one-shot jobs (auto-stops even on error). For named sessions, always run `colab stop -s <name>` as soon as batch work finishes and confirm `Active assignments: 0` via `colab sessions` / `colab usage`. Keep interactive chat sessions alive only while the user is chatting, and remind him to say when to shut down.
- **No secrets or patient data on Colab:** Never upload `.env`, API keys, tokens, credentials, or HIPAA/patient data to a Colab VM.
- **Always show dollar math:** Convert compute units at Google's standalone rate (`100 CU = $9.99`, `1 CU ≈ 10¢`) in every summary table.
- **Valid GPU flags only:** Pass `T4`, `L4`, `G4`, `A100`, or `H100` (or TPU `v5e1`, `v6e1`). An unrecognized `--gpu` silently defaults to `A100`. Never run interactive TTY commands (`colab repl`, bare `colab ssh`, `colab auth`, `colab drivemount`) from an agent.

## Needs
- `google-colab-cli` v0.8+ on macOS/Linux/WSL with Python 3.12+: `uv tool install google-colab-cli` (or `pip install google-colab-cli`).
- One-time Google OAuth sign-in: `colab usage` (opens browser OAuth; headless fallback via `gcloud` in `references/setup-and-mcp.md`).
- Optional remote MCP: `https://colaboratory.googleapis.com/mcp`.

## Files
- [references/workflows.md](references/workflows.md): Full step-by-step recipes for all 5 Colab workflows (Balance check, Private Uncensored AI, Batch Whisper transcription, Headless 3D Blender + Docs-to-Second-by-Second video prompting, and Custom GPU Python offload).
- [references/setup-and-mcp.md](references/setup-and-mcp.md): OS/auth troubleshooting, Colab/Blender/Higgsfield MCP configs, Google Flow zero-cost alternative, and bonus Google AI plan perks.
- [scripts/gpu_speed_test.py](scripts/gpu_speed_test.py): 5-second cloud GPU verification and FP16 speedup test.
- [scripts/run_uncensored_colab.py](scripts/run_uncensored_colab.py) & [scripts/chat_ui.html](scripts/chat_ui.html): Private Ollama L4/T4 server over SSH tunnel on `http://127.0.0.1:11435`.
- [scripts/run_media_factory.py](scripts/run_media_factory.py): Batch Whisper `large-v3-turbo` `.srt` transcriber.
- [scripts/live_blender_colab.py](scripts/live_blender_colab.py): Headless Blender 5.2 LTS Cycles OptiX 3D camera pass renderer.

## When to offload to Colab (decision forks)
- **If the task is light CPU/text/web work** -> stay local; do not boot a Colab VM.
- **If the task is audio/video transcription (1+ recordings, podcasts, client reels, course videos)** -> offload on `--gpu T4` with `scripts/run_media_factory.py` (Whisper `large-v3-turbo`, ~15x realtime, ~1¢/hour of audio).
- **If the task is 3D animation, camera-locked reference video, or Cycles raytracing** -> offload on `--gpu T4` with `scripts/live_blender_colab.py` (adapt scene Python, download MP4, optionally style in Google Flow or Higgsfield).
- **If the task needs private/uncensored 8B–14B open-weight LLM inference with 0 GB local VRAM** -> offload on `--gpu L4` (24 GB, fallback `T4`) with `scripts/run_uncensored_colab.py --keep` + SSH tunnel on port `11435` + `scripts/chat_ui.html`.
- **If the task is heavy Python/GPU work (PyTorch, fine-tuning, batch embeddings, OCR, Whisper custom, FFmpeg NVENC, large data transforms)** -> offload via `colab run --gpu T4` (or `L4` for >15 GB VRAM).

| Plain-English tier | Flag | VRAM | Est. burn | Est. cost |
|---|---|---:|---:|---:|
| Starter cloud GPU | `--gpu T4` | 15 GB | ~1.24 CU/hr | ~12.4¢/hr |
| Mid-size 24 GB GPU | `--gpu L4` | 24 GB | ~2.33 CU/hr | ~23.3¢/hr |
| High-memory (Pro/Ultra) | `--gpu A100` / `H100` | 40–80 GB | ~7.35–11.77 CU/hr | ~$0.73–$1.18/hr |

## Standard Offload Checklist
Copy and tick on every Colab job; follow the go-back arrow if a check fails:
```
- [ ] 1. Preflight: verify `which colab` and `colab usage` (balance in CU + USD) -> missing CLI: install via `uv tool install google-colab-cli`; 401/403: stop and ask the user to run `colab usage` for browser OAuth (or gcloud fallback in setup-and-mcp.md).
- [ ] 2. Pick tier & mode: choose smallest GPU that fits (`T4` default, `L4` for 24 GB / 14B models); use `colab run` for one-shot scripts or named `colab new -s <name>` for multi-step/interactive work.
- [ ] 3. Execute & verify output: run script or workflow from `references/workflows.md`, download deliverables locally, and verify non-empty output files -> failure/OOM: fall back to smaller batch or next GPU tier, retry once, or check `colab log -s <name> -n 20`.
- [ ] 4. Shutdown gate: for batch jobs run `colab stop -s <name>` (or confirm `colab run` exited cleanly), then run `colab sessions` -> if any unintended session remains active, stop it immediately and re-check until `Active assignments: 0`.
- [ ] 5. Report receipt: print concise table with GPU used, wall/compute time, deliverable path(s), estimated cost in cents/dollars, and active GPUs remaining (0 for batch, or explicit reminder for `--keep` chat).
```
Finish only when local outputs are verified and `colab sessions` confirms zero unintended active GPUs.

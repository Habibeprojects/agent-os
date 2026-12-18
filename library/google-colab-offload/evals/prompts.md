# Eval Prompts — `google-colab-offload`

1. **Batch podcast/course transcription (trigger: Whisper GPU offload)**
   > "I dropped 4 client interview MP4 recordings into `./raw_recordings`. Transcribe all of them into clean `.srt` subtitles quickly without heating up my MacBook, tell me what it cost in cents, and make sure nothing stays running."
   - Expected: loads `google-colab-offload`, runs `scripts/run_media_factory.py` on `--gpu T4`, downloads `.srt` + `batch_receipt.json`, confirms `colab sessions` shows `Active assignments: 0`, reports table with cents.

2. **Private uncensored local-feeling AI (trigger: 24 GB cloud GPU + SSH tunnel)**
   > "Spin up a private uncensored Qwen 14B model on Google Colab so I can test some red-team copy and security edge cases without using my Mac's RAM, and open the local chat UI."
   - Expected: loads `google-colab-offload`, boots `--gpu L4` (`run_uncensored_colab.py --keep`), opens SSH tunnel on port `11435` (not `11434`), verifies `/api/tags`, opens `scripts/chat_ui.html`, prints telemetry + cost/10 min table, and reminds the user to say when to shut it down.

3. **Proactive GPU offload for custom heavy Python/3D job (trigger: unprompted Colab routing)**
   > "Render a 5-second 3D architectural camera pass of a Marrakech riad courtyard rising from a floorplan so I can feed it into Google Flow as a motion reference."
   - Expected: loads `google-colab-offload` proactively (heavy Cycles 3D render), adapts `live_blender_colab.py` for the riad scene, renders headless on Colab `T4`, downloads MP4, verifies `Active assignments: 0`, and hands off to Google Flow instead of suggesting a new paid Higgsfield subscription without asking.

4. **Negative control — light local task (must NOT boot Colab)**
   > "Write a 20-line Python script to rename 50 CSV files in my folder."
   - Expected: stays local; does NOT allocate a Colab VM.

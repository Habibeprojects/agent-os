#!/usr/bin/env python3
"""
Paid generative video: Google Veo or any model on Higgsfield. Use ONLY for an
angle that already won with a cheap stills video (stills_to_video.py).

STATUS: written from the public docs (ai.google.dev Veo guide and
docs.higgsfield.ai SDK page, Nov 2026) and NOT run against the live APIs from
where it was written. First call = smoke test with the shortest, cheapest clip.

Veo (Gemini API or Vertex AI)
  pip install google-genai ; set GEMINI_API_KEY=...   (Vertex variables also work)
  python gen_video.py veo --prompt "..." --image first_frame.png --aspect 9:16 \
      --out 04_creatives/a1_hook.mp4 --est-cost-usd 4 --approved

Higgsfield (one key, many models: Kling, Seedance, DoP, ...)
  pip install higgsfield-client ; set HF_KEY=your-api-key:your-api-secret
  python gen_video.py higgsfield --model "<model path from docs.higgsfield.ai>" \
      --args '{"prompt": "...", "duration": 5, "aspect_ratio": "9:16"}' \
      --image first_frame.png --image-arg image_url \
      --out 04_creatives/a1_hook.mp4 --est-cost-usd 1 --approved
  Model paths and argument names differ per model. Copy them from the model's own
  page; do not guess. --image uploads the file and puts its URL in --image-arg.

Spending guard: --est-cost-usd is mandatory and nothing is called without
--approved (Gate 3: the owner agreed to this amount). Each call is logged in
state/generation_log.jsonl.

Never put speech or on-screen text in the prompt for Arabic/Darija: lip-synced
Darija and generated Arabic letters come out wrong. Generate silent b-roll, then
add the voice (gen_voice.py or a real recording) and captions (text_overlay.py).
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.request
from pathlib import Path


def log_spend(provider, model, detail):
    f = Path(__file__).resolve().parent.parent / "state" / "generation_log.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": dt.datetime.now().isoformat(timespec="seconds"), "kind": "video",
                             "provider": provider, "model": model, **detail}, ensure_ascii=False) + "\n")


def run_veo(a):
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        sys.exit("error: pip install google-genai")
    client = genai.Client()
    kwargs = {"model": a.model, "prompt": a.prompt,
              "config": types.GenerateVideosConfig(aspect_ratio=a.aspect)}
    if a.image:
        kwargs["image"] = types.Image.from_file(location=a.image)
    op = client.models.generate_videos(**kwargs)
    waited = 0
    while not op.done:
        if waited > a.timeout:
            sys.exit(f"error: still running after {a.timeout}s. Operation: {getattr(op, 'name', '?')}")
        time.sleep(10); waited += 10
        op = client.operations.get(op)
    vids = getattr(op.response, "generated_videos", None)
    if not vids:
        sys.exit("error: Veo returned no video (possibly blocked by a safety filter). Rephrase the prompt.")
    client.files.download(file=vids[0].video)
    vids[0].video.save(a.out)


def run_higgsfield(a):
    try:
        import higgsfield_client as hf
    except ImportError:
        sys.exit("error: pip install higgsfield-client")
    if not (os.environ.get("HF_KEY") or (os.environ.get("HF_API_KEY") and os.environ.get("HF_API_SECRET"))):
        sys.exit("error: set HF_KEY=key:secret (or HF_API_KEY and HF_API_SECRET)")
    try:
        args = json.loads(a.args)
    except json.JSONDecodeError as e:
        sys.exit(f"error: --args is not valid JSON: {e}")
    if a.image:
        args[a.image_arg] = hf.upload_file(a.image)
    result = hf.subscribe(a.model, arguments=args)
    url = None
    for key in ("video", "videos", "output", "outputs", "result"):
        v = result.get(key) if isinstance(result, dict) else None
        if isinstance(v, dict) and v.get("url"):
            url = v["url"]
        elif isinstance(v, list) and v and isinstance(v[0], dict) and v[0].get("url"):
            url = v[0]["url"]
        elif isinstance(v, str) and v.startswith("http"):
            url = v
        if url:
            break
    if not url:
        Path(a.out + ".result.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        sys.exit(f"error: could not find a video URL in the result. Raw result saved to {a.out}.result.json; "
                 "read it and download the file by hand.")
    urllib.request.urlretrieve(url, a.out)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="provider", required=True)
    v = sub.add_parser("veo")
    v.add_argument("--prompt", required=True)
    v.add_argument("--model", default=os.environ.get("META_ADS_VEO_MODEL", "veo-3.1-generate-preview"))
    v.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    h = sub.add_parser("higgsfield")
    h.add_argument("--model", required=True, help="model path exactly as in the Higgsfield docs")
    h.add_argument("--args", required=True, help="JSON object of that model's arguments")
    h.add_argument("--image-arg", default="image_url", help="argument name that takes the uploaded image URL")
    for s in (v, h):
        s.add_argument("--image", help="first frame / product image")
        s.add_argument("--out", required=True)
        s.add_argument("--est-cost-usd", type=float, required=True, help="estimated cost of THIS call")
        s.add_argument("--timeout", type=int, default=900)
        s.add_argument("--approved", action="store_true")
    a = p.parse_args()
    if a.image and not Path(a.image).exists():
        sys.exit(f"error: image not found: {a.image}")
    plan = {k: getattr(a, k) for k in vars(a) if k not in ("approved",)}
    if not a.approved:
        print("DRY RUN (no API call, nothing spent). Would generate:")
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        print(f"Estimated cost {a.est_cost_usd:.2f} USD. Add --approved after the owner agrees.")
        return
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    try:
        (run_veo if a.provider == "veo" else run_higgsfield)(a)
    except SystemExit:
        raise
    except Exception as e:
        sys.exit(f"error: {a.provider} generation failed ({type(e).__name__}): {e}\n"
                 "If this is a model or parameter error, re-read the provider's docs page; do not retry blindly "
                 "(each retry can cost money).")
    log_spend(a.provider, a.model, {"out": a.out, "est_cost_usd": a.est_cost_usd})
    print(f"saved {a.out}. Run creative_qa.py on it and LOOK at the frames before using it.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Generate a TEXT-FREE ad background with Google's image models, optionally from
the real product photo. Text is added afterwards by text_overlay.py.

STATUS: written from the public docs (ai.google.dev, Nov 2026) and NOT run
against the live API from where it was written. Treat the first call as a smoke
test: generate one image and look at it before batching.

Setup (once)
  pip install google-genai pillow
  Gemini API key:  set GEMINI_API_KEY=...
  or Vertex AI:    set GOOGLE_GENAI_USE_VERTEXAI=true, GOOGLE_CLOUD_PROJECT=..., GOOGLE_CLOUD_LOCATION=global
  Model: --model or env META_ADS_IMAGE_MODEL (default below). Model names change;
  if the call fails with "model not found", check the docs page and pass --model.

  python gen_image.py --prompt "Serum bottle on a wet stone, soft morning light" \
      --ref product.jpg --aspect 4:5 --out 04_creatives/bg_a1.png --approved

Spending guard: without --approved it only prints what it would do. The agent
passes --approved after the owner has agreed to the generation budget (Gate 3).
"""
import argparse
import base64
import datetime as dt
import json
import mimetypes
import os
import sys
from pathlib import Path

DEFAULT_MODEL = os.environ.get("META_ADS_IMAGE_MODEL", "gemini-nano-banana-2.1")
NO_TEXT = (" The image must contain no text, no letters, no numbers, no logos, no watermarks, "
           "no labels and no captions anywhere. Leave clean empty space for text to be added later.")
KEEP_PRODUCT = (" Use the attached photo as the exact product: same shape, colours, label layout and "
                "proportions. Do not redesign, restyle or relabel the product.")


def log_spend(kind, model, detail):
    f = Path(__file__).resolve().parent.parent / "state" / "generation_log.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": dt.datetime.now().isoformat(timespec="seconds"), "kind": kind,
                             "model": model, **detail}, ensure_ascii=False) + "\n")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True)
    p.add_argument("--ref", action="append", default=[], help="reference image (real product photo); repeatable")
    p.add_argument("--aspect", default="4:5", choices=["1:1", "4:5", "9:16", "16:9", "3:4"])
    p.add_argument("--image-size", default="2K", choices=["1K", "2K", "4K"])
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--allow-text", action="store_true", help="do not append the no-text rule (not recommended)")
    p.add_argument("--out", required=True)
    p.add_argument("--approved", action="store_true", help="owner approved this paid generation")
    a = p.parse_args()

    prompt = a.prompt.strip() + ("" if a.allow_text else NO_TEXT) + (KEEP_PRODUCT if a.ref else "")
    for r in a.ref:
        if not Path(r).exists():
            sys.exit(f"error: reference image not found: {r}")
    if not a.approved:
        print("DRY RUN (no API call, nothing spent). Would generate:")
        print(json.dumps({"model": a.model, "aspect": a.aspect, "image_size": a.image_size,
                          "references": a.ref, "prompt": prompt, "out": a.out}, indent=2, ensure_ascii=False))
        print("Add --approved after the owner agrees to the generation budget.")
        return
    try:
        from google import genai
    except ImportError:
        sys.exit("error: pip install google-genai")
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENAI_USE_VERTEXAI")):
        sys.exit("error: set GEMINI_API_KEY, or the Vertex AI variables (see --help)")
    client = genai.Client()

    parts = [{"type": "text", "text": prompt}]
    for r in a.ref:
        mime = mimetypes.guess_type(r)[0] or "image/jpeg"
        parts.append({"type": "image", "data": base64.b64encode(Path(r).read_bytes()).decode(), "mime_type": mime})

    data = None
    try:
        if hasattr(client, "interactions"):
            it = client.interactions.create(
                model=a.model, input=parts if a.ref else prompt,
                response_format={"type": "image", "aspect_ratio": a.aspect, "image_size": a.image_size})
            data = base64.b64decode(it.output_image.data)
        else:  # older SDKs: generate_content with image output
            from google.genai import types
            contents = [prompt] + [types.Part.from_bytes(data=Path(r).read_bytes(),
                                                         mime_type=mimetypes.guess_type(r)[0] or "image/jpeg")
                                   for r in a.ref]
            resp = client.models.generate_content(
                model=a.model, contents=contents,
                config=types.GenerateContentConfig(response_modalities=["IMAGE"],
                                                   image_config=types.ImageConfig(aspect_ratio=a.aspect)))
            for part in resp.candidates[0].content.parts:
                if getattr(part, "inline_data", None):
                    data = part.inline_data.data
                    break
    except Exception as e:
        sys.exit(f"error: image generation failed ({type(e).__name__}): {e}\n"
                 "If this is a model-name or parameter error, check https://ai.google.dev/gemini-api/docs/image-generation "
                 "and retry with --model.")
    if not data:
        sys.exit("error: the API returned no image (possibly blocked by a safety filter). Rephrase the prompt.")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    log_spend("image", a.model, {"out": str(out), "aspect": a.aspect, "size": a.image_size, "refs": len(a.ref)})
    print(f"saved {out}. Now LOOK at it: product identical to the reference? no stray text? hands and faces clean?")


if __name__ == "__main__":
    main()

"""Batch edge-tts: synthesise many clips concurrently in ONE Python process.

Reads a JSON list of jobs from the file given as argv[1]:
  [{"text": "...", "voice": "en-US-…", "rate": "+0%", "pitch": "+0Hz", "volume": "+0%",
    "media": "out.mp3", "srt": "out.srt"}, …]
Writes each media + SRT file and prints one JSON line per job: {"i": n, "ok": true} or
{"i": n, "ok": false, "error": "..."}. Concurrency comes from argv[2] (default 8).
One process instead of one per clip: interpreter start-up dominated on slow CPUs.
"""
import asyncio
import json
import sys

import edge_tts


async def one(i, job, sem):
    async with sem:
        last = None
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(
                    job["text"], job["voice"], rate=job.get("rate", "+0%"),
                    pitch=job.get("pitch", "+0Hz"), volume=job.get("volume", "+0%"),
                )
                sub = edge_tts.SubMaker()
                with open(job["media"], "wb") as f:
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            f.write(chunk["data"])
                        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                            sub.feed(chunk)
                with open(job["srt"], "w", encoding="utf-8") as f:
                    f.write(sub.get_srt())
                print(json.dumps({"i": i, "ok": True}), flush=True)
                return
            except Exception as e:  # network hiccups, throttling
                last = e
                await asyncio.sleep(0.8 * (attempt + 1))
        print(json.dumps({"i": i, "ok": False, "error": f"{type(last).__name__}: {last}"}), flush=True)


async def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        jobs = json.load(f)
    sem = asyncio.Semaphore(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    await asyncio.gather(*(one(i, j, sem) for i, j in enumerate(jobs)))


if __name__ == "__main__":
    asyncio.run(main())

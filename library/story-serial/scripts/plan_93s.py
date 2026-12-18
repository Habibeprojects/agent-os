"""Automatic clip-count and duration calculator for 5-episode x 93-second AI TV-style series.

Run:
  python3 plan_93s.py --tool omni-flash [--resolution 360p|720p] [--clips N] [--target 93] [--json]
  python3 plan_93s.py --tool veo-lite [--plan ultra|pro] [--clips N] [--target 93] [--json]
  python3 plan_93s.py --verify 10,10,10,7,7,7,7,7,7,7,7,7 --tool omni-flash

Guarantees:
  - Total episode duration = exact target (default 93 s = 1 min 33 s; 5 episodes = 465 s = 7 min 45 s).
  - Every individual clip is strictly between 6 and 10 seconds (6 <= s <= 10).
  - Respects each video tool's real capabilities:
      * omni-flash: native whole-second clips 6..10 s, supports 360p (1 cr/s) or 720p (3 cr/s) + 1080p upscale.
      * veo-lite:   fixed 8 s native generation (trimmed cleanly in assembly to 6..8 s; 720p native, 360p N/A,
                    free 1080p upscaled download; 5 cr/clip on Ultra, 10 cr/clip on Pro).
Stdlib only.
"""
import argparse
import json
import math
import sys

SERIES_EPISODES = 5
EPISODE_SECONDS = 93
MIN_CLIP_S = 6
MAX_CLIP_S = 10

TOOL_SPECS = {
    "omni-flash": {
        "label": "Omni 1.2 Flash (Google Flow)",
        "min_s": 6,
        "max_s": 10,
        "native_resolutions": ("360p", "720p"),
        "default_resolution": "360p",
        "supports_360p": True,
        "notes": "Supports whole-second 6-10 s clips and 360p initial generation (1 cr/s) or 720p (3 cr/s), then 1080p upscaled download/enhancement.",
    },
    "veo-lite": {
        "label": "Google Flow Veo 3.1 - Lite",
        "min_s": 6,
        "max_s": 8,
        "native_resolutions": ("720p",),
        "default_resolution": "720p",
        "supports_360p": False,
        "notes": "Native clips generate at fixed 8 s / 720p (360p not offered by Veo Lite); trim clips cleanly to 6-8 s in assembly for exact 93 s and download 1080p upscaled.",
    },
}


def valid_clip_counts(target, min_s, max_s):
    lo = math.ceil(target / max_s)
    hi = target // min_s
    return list(range(lo, hi + 1))


def distribute_even(target, n, min_s, max_s):
    """Balanced integer distribution of `target` seconds across `n` clips within [min_s, max_s]."""
    if n <= 0 or target < n * min_s or target > n * max_s:
        raise ValueError(f"Cannot sum {n} clips in [{min_s}, {max_s}] s to {target} s.")
    base = target // n
    rem = target - base * n
    # Put longer clips on key dramatic beats (hook, midpoint turn, cliffhanger/climax)
    durs = [base] * n
    if rem > 0:
        priority = []
        if n >= 1:
            priority.append(0)
        if n >= 2:
            priority.append(n - 1)
        mid = n // 2
        if mid not in priority:
            priority.append(mid)
        for idx in range(n):
            if idx not in priority:
                priority.append(idx)
        for idx in priority[:rem]:
            durs[idx] += 1
    assert sum(durs) == target and all(min_s <= d <= max_s for d in durs)
    return durs


def distribute_dramatic(target, n, min_s, max_s):
    """Cinema-paced distribution (e.g. 3 x 10 s anchor beats + 9 x 7 s dialogue beats = 93 s on 12 clips)."""
    if target == 93 and n == 12 and max_s >= 10 and min_s <= 7:
        # Hook (10s), Midpoint twist (10s), Finale/Cliffhanger (10s), 9 brisk 7s beats = 93s
        return [10, 7, 7, 7, 7, 10, 7, 7, 7, 7, 7, 10]
    return distribute_even(target, n, min_s, max_s)


def estimate_credits(durations, tool, resolution, plan):
    if tool == "veo-lite":
        per = 5 if plan == "ultra" else 10
        return per * len(durations)
    rate = 1 if resolution == "360p" else 3
    return sum(rate * d for d in durations)


def verify_durations(durations, tool, target):
    spec = TOOL_SPECS[tool]
    errs = []
    if not durations:
        errs.append("Clip list is empty.")
    for i, d in enumerate(durations, 1):
        if not isinstance(d, int) or not (MIN_CLIP_S <= d <= MAX_CLIP_S):
            errs.append(f"Clip {i}: {d} s is outside the mandatory 6-10 s range.")
        elif d > spec["max_s"]:
            errs.append(f"Clip {i}: {d} s exceeds {spec['label']} native max ({spec['max_s']} s without Extend).")
    total = sum(durations)
    if total != target:
        errs.append(f"Sum is {total} s, must be exactly {target} s.")
    return errs


def choose_default_count(target, tool, pace):
    spec = TOOL_SPECS[tool]
    counts = valid_clip_counts(target, spec["min_s"], spec["max_s"])
    if not counts:
        raise ValueError(f"No valid clip count can reach {target} s for {tool}.")
    if pace == "fast":
        return counts[-1] if len(counts) == 1 else counts[-2]
    if pace == "cinematic":
        return counts[0] if tool == "veo-lite" else min(12, counts[-1])
    # balanced default: 12 clips (~7.75 s avg) fits both Omni Flash (3x10+9x7 or 9x8+3x7) and Veo Lite (9x8+3x7)
    return 12 if 12 in counts else counts[len(counts) // 2]


def main():
    ap = argparse.ArgumentParser(description="Auto-calculate valid 6-10 s clip schedules summing to exact 93 s/episode.")
    ap.add_argument("--tool", choices=sorted(TOOL_SPECS), default="omni-flash", help="Video generation tool")
    ap.add_argument("--resolution", choices=("360p", "720p"), help="Initial generation resolution (360p on Omni only)")
    ap.add_argument("--plan", choices=("ultra", "pro"), default="ultra", help="Google Flow plan tier (for Veo Lite quote)")
    ap.add_argument("--clips", type=int, help="Optional clip count (auto-selected if omitted)")
    ap.add_argument("--pace", choices=("cinematic", "balanced", "fast"), default="balanced", help="Pacing preset")
    ap.add_argument("--target", type=int, default=EPISODE_SECONDS, help="Target seconds per episode (default: 93)")
    ap.add_argument("--episodes", type=int, default=SERIES_EPISODES, help="Episodes in series (default: 5)")
    ap.add_argument("--verify", help="Comma-separated clip durations to validate (e.g. 10,10,10,7,7,7,7,7,7,7,7,7)")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    spec = TOOL_SPECS[args.tool]
    res = args.resolution or spec["default_resolution"]
    res_note = None
    if res == "360p" and not spec["supports_360p"]:
        res = spec["default_resolution"]
        res_note = f"360p is not offered by {spec['label']}; using native {res} then 1080p upscaled download."

    if args.verify:
        try:
            durs = [int(x.strip()) for x in args.verify.split(",") if x.strip()]
        except ValueError:
            sys.exit("--verify expects comma-separated integers, e.g. --verify 10,7,7,...")
        errs = verify_durations(durs, args.tool, args.target)
        out = {
            "ok": not errs,
            "tool": args.tool,
            "resolution": res,
            "clips": len(durs),
            "durations": durs,
            "episode_seconds": sum(durs),
            "series_episodes": args.episodes,
            "series_seconds": sum(durs) * args.episodes,
            "episode_credits_est": estimate_credits(durs, args.tool, res, args.plan),
            "errors": errs,
        }
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            print("PASS" if out["ok"] else "FAIL", f"| {len(durs)} clips = {sum(durs)} s | {durs}")
            for e in errs:
                print("ERROR:", e)
        sys.exit(0 if out["ok"] else 1)

    counts = valid_clip_counts(args.target, spec["min_s"], spec["max_s"])
    n = args.clips if args.clips is not None else choose_default_count(args.target, args.tool, args.pace)
    if n not in counts:
        sys.exit(f"Invalid --clips {n} for {args.tool} at {args.target} s. Valid counts: {counts}")

    durs = (
        distribute_dramatic(args.target, n, spec["min_s"], spec["max_s"])
        if args.pace == "cinematic"
        else distribute_even(args.target, n, spec["min_s"], spec["max_s"])
    )
    ep_cr = estimate_credits(durs, args.tool, res, args.plan)
    series_s = args.target * args.episodes
    payload = {
        "tool": args.tool,
        "tool_label": spec["label"],
        "initial_resolution": res,
        "final_resolution": "1080p",
        "resolution_note": res_note,
        "valid_clip_counts": counts,
        "selected_clip_count": n,
        "durations": durs,
        "summary": " + ".join(f"{durs.count(v)}x{v}s" for v in sorted(set(durs), reverse=True)),
        "episode_seconds": sum(durs),
        "episode_mmss": f"{sum(durs) // 60}:{sum(durs) % 60:02d}",
        "series_episodes": args.episodes,
        "series_seconds": series_s,
        "series_mmss": f"{series_s // 60}:{series_s % 60:02d}",
        "episode_credits_est": ep_cr,
        "episode_credits_with_retakes": math.ceil(ep_cr * 1.25),
        "series_credits_est": ep_cr * args.episodes,
        "series_credits_with_retakes": math.ceil(ep_cr * args.episodes * 1.25),
        "tool_notes": spec["notes"],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return

    print(f"Tool:        {payload['tool_label']}")
    print(f"Quality:     initial {payload['initial_resolution']} -> final {payload['final_resolution']}")
    if res_note:
        print(f"Note:        {res_note}")
    print(f"Structure:   {payload['series_episodes']} episodes x {payload['episode_seconds']} s ({payload['episode_mmss']}) = {payload['series_seconds']} s ({payload['series_mmss']})")
    print(f"Valid counts:{counts} -> Auto-selected: {n} clips ({payload['summary']})")
    print(f"Clip lengths:{durs}")
    print(f"Est credits: ~{payload['episode_credits_est']} cr/episode (plan ~{payload['episode_credits_with_retakes']} w/ 25% retakes) | 5-ep series ~{payload['series_credits_est']} cr")


if __name__ == "__main__":
    main()

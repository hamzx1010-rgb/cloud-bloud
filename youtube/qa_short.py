#!/usr/bin/env python3
"""Viewer-proxy QA gate for a Short. Fails loudly so nothing weak gets delivered.

Usage:
    python3 qa_short.py VIDEO.mp4 --caption-coverage 15 --hook-text 1

The script cannot literally watch the video. It measures structural signals that
correlate with whether a viewer keeps watching, then prints an honest verdict.
Human judgement is still required for imagery and story quality.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def probe(video: Path) -> dict:
    result = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(video)],
        capture_output=True, text=True,
    )
    text = result.stderr
    duration = 0.0
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", text)
    if match:
        h, m, s = match.groups()
        duration = int(h) * 3600 + int(m) * 60 + float(s)
    size = re.search(r"Video: .*? (\d{3,4})x(\d{3,4})", text)
    width, height = (int(size.group(1)), int(size.group(2))) if size else (0, 0)
    fps_match = re.search(r"(\d+(?:\.\d+)?) fps", text)
    fps = float(fps_match.group(1)) if fps_match else 0.0

    # Scene-change count as a rough cut-rate proxy.
    scene = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(video), "-vf",
         "select='gt(scene,0.25)',showinfo", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    cuts = len(re.findall(r"n:\s*\d+", scene.stderr))

    # Loudness spread as an audio-dynamics proxy.
    volume = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(video), "-af", "volumedetect",
         "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", volume.stderr)
    maxv = re.search(r"max_volume: (-?[\d.]+) dB", volume.stderr)
    spread = (float(maxv.group(1)) - float(mean.group(1))) if mean and maxv else 0.0

    return {
        "duration": round(duration, 2), "width": width, "height": height,
        "fps": fps, "cuts": cuts,
        "cuts_per_sec": round(cuts / duration, 2) if duration else 0,
        "audio_spread_db": round(spread, 1),
    }


def score(metrics: dict, caption_coverage: float, hook_text: bool) -> dict:
    checks = []

    def add(name: str, ok: bool, weight: int, detail: str) -> None:
        checks.append({"name": name, "pass": bool(ok), "weight": weight, "detail": detail})

    d = metrics["duration"]
    add("length 35-60s", 35 <= d <= 60, 10, f"{d}s")
    add("vertical 720x1280", metrics["width"] == 720 and metrics["height"] == 1280,
        10, f"{metrics['width']}x{metrics['height']}")
    add("cut rate >= 0.4/s", metrics["cuts_per_sec"] >= 0.4, 25,
        f"{metrics['cuts_per_sec']}/s")
    add("caption coverage >= 80%", caption_coverage >= 80, 25,
        f"{caption_coverage}%")
    add("hook text in first 3s", hook_text, 15, "yes" if hook_text else "no")
    add("audio dynamic spread >= 8 dB", metrics["audio_spread_db"] >= 8, 15,
        f"{metrics['audio_spread_db']} dB")

    total = sum(c["weight"] for c in checks)
    earned = sum(c["weight"] for c in checks if c["pass"])
    return {
        "score": round(100 * earned / total),
        "checks": checks,
        "verdict": "PASS" if earned / total >= 0.75 else "FAIL",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--caption-coverage", type=float, default=0.0,
                        help="percent of runtime with on-screen text")
    parser.add_argument("--hook-text", type=int, default=0)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    metrics = probe(args.video)
    result = score(metrics, args.caption_coverage, bool(args.hook_text))
    output = {"video": str(args.video), "metrics": metrics, "qa": result}
    print(json.dumps(output, indent=2))

    if args.json:
        args.json.write_text(json.dumps(output, indent=2), encoding="utf-8")

    if result["verdict"] == "FAIL":
        failed = [c["name"] for c in result["checks"] if not c["pass"]]
        print("\nVERDICT: FAIL — do not deliver. Fix: " + ", ".join(failed), file=sys.stderr)
        return 1
    print("\nVERDICT: PASS — structurally acceptable. Still needs human eyes on imagery/story.",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

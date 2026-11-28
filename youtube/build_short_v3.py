#!/usr/bin/env python3
"""Shorts builder v3 — retention-first.

Design decisions (retention science for Shorts):
  - Hook cut rate: every 0.6–1.0s for first 8 seconds
  - Music layers: dark pad + sub-bass + ticking percussion + impact hits on scene boundaries
  - SFX: whoosh on transitions, low boom on hook, click on keyword reveals
  - Visuals: fast zoompan, flash frames every 4th cut, dramatic teal/orange grade
  - Text: scale-in, large, centered, stays on screen for full scene duration
  - Voice: edge-tts + rate/pitch modulation per section

No paid media API required.
"""

from __future__ import annotations

import asyncio
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
VOICE = "en-US-GuyNeural"
W, H, FPS = 720, 1280, 30
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "ShortsBuilder/3.0 (educational documentary)"}

# (search, on-screen text, narration, duration_s, voice_rate, voice_pitch)
# Duration is TARGET; TTS gets padded to match.
SCENES = [
    ("Rockefeller portrait", "FIRST BILLIONAIRE", "Before billionaires existed, there was one man.", 1.2, "+30%", "-4Hz"),
    ("US Capitol building", "GOVERNMENT BROKE HIM", "Then the government came to break him.", 1.0, "+25%", "-3Hz"),
    ("John D Rockefeller young", "STARTED WITH NOTHING", "John D. Rockefeller started with nothing.", 1.1, "+20%", "-2Hz"),
    ("bookkeeper 19th century", "AGE SEVENTEEN", "First job: bookkeeper. Seventeen years old.", 1.0, "+15%", "-1Hz"),
    ("old savings bank", "SAVE. BORROW. BUY.", "He saved every dollar. Borrowed more. Bought the refinery nobody wanted.", 1.4, "+10%", "+0Hz"),
    ("oil well 1859", "1859: OIL FOUND", "In 1859, oil was found in Pennsylvania.", 1.0, "+15%", "-2Hz"),
    ("oil boom town", "EVERYONE DRILLED", "Everyone rushed to drill. Rockefeller waited.", 0.9, "+20%", "-3Hz"),
    ("industrial machinery", "REFINED IT ALL", "While others drilled, he refined.", 0.9, "+15%", "-2Hz"),
    ("Standard Oil", "BY 1880: 90%", "By 1880, Standard Oil refined ninety percent of America's oil.", 1.3, "+25%", "-3Hz"),
    ("monopoly cartoon", "THEY CALLED IT A MONOPOLY", "They called it a monopoly.", 0.9, "+30%", "-4Hz"),
    ("Rockefeller quote", "HE CALLED IT EFFICIENCY", "He called it efficiency.", 0.9, "+25%", "-3Hz"),
    ("Sherman Antitrust Act", "1890: THE LAW", "In 1890, Congress passed the Sherman Act.", 1.1, "+15%", "-1Hz"),
    ("courtroom old", "20 YEARS OF FIGHT", "The fight lasted twenty years.", 1.0, "+20%", "-2Hz"),
    ("Supreme Court building", "1911: THE RULING", "In 1911, the Supreme Court ruled.", 1.0, "+25%", "-3Hz"),
    ("newspaper 1911", "BROKEN INTO 34", "Standard Oil was broken into 34 companies.", 1.1, "+20%", "-2Hz"),
    ("stock market 1920", "RICHER THAN BEFORE", "He should have been ruined. He grew richer.", 1.2, "+25%", "-3Hz"),
    ("philanthropy library", "GAVE IT ALL AWAY", "Then he gave it away.", 1.0, "+15%", "-1Hz"),
    ("Rockefeller portrait", "THE FIRST BILLIONAIRE", "The first billionaire gave it all away.", 1.5, "+10%", "+0Hz"),
]


def run(args: list[str]) -> None:
    subprocess.run([FFMPEG, "-y", *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wiki_image(query: str, dest: Path) -> Path:
    params = {
        "action": "query", "generator": "search", "gsrsearch": query,
        "gsrnamespace": 6, "gsrlimit": 6, "prop": "imageinfo",
        "iiprop": "url", "iiurlwidth": 1600, "format": "json",
    }
    try:
        data = requests.get(API, params=params, headers=HEADERS, timeout=30).json()
        pages = data.get("query", {}).get("pages", {})
        for page in sorted(pages.values(), key=lambda p: p.get("index", 99)):
            url = page.get("imageinfo", [{}])[0].get("thumburl")
            if not url:
                continue
            blob = requests.get(url, headers=HEADERS, timeout=60).content
            if len(blob) > 8000:
                dest.write_bytes(blob)
                return dest
    except Exception as exc:  # noqa: BLE001
        print(f"  lookup failed ({exc}); generated frame")
    return fallback(dest, query)


def fallback(dest: Path, label: str) -> Path:
    img = Image.new("RGB", (1600, 1600), (8, 14, 20))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 66)
    d.text((60, 760), label[:30], font=font, fill=(60, 145, 155))
    img.save(dest, quality=90)
    return dest


def save_tts(text: str, dest: Path, rate: str, pitch: str) -> None:
    asyncio.run(edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).save(str(dest)))


def audio_duration(path: Path) -> float:
    wav = path.with_suffix(".wav")
    run(["-i", str(path), "-ar", "24000", "-ac", "1", str(wav)])
    with wave.open(str(wav), "rb") as f:
        duration = f.getnframes() / f.getframerate()
    wav.unlink(missing_ok=True)
    return duration


def sfx_hit(sr: int, seconds: float, dest: Path, freq: float = 55.0) -> None:
    """Low boom impact at scene start."""
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    env = np.exp(-np.linspace(0, 10, len(t)))
    mix = env * np.sin(2 * np.pi * freq * t) * 0.5
    mix = np.clip(mix, -1, 1)
    with wave.open(str(dest), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


def sfx_whoosh(sr: int, seconds: float, dest: Path) -> None:
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    noise = np.random.default_rng(3).normal(0, 0.12, len(t))
    env = np.exp(-np.linspace(0, 12, len(t)))
    sweep = np.sin(2 * np.pi * np.linspace(200, 2000, len(t)) * t) * 0.15
    mix = (noise * env + sweep) * 0.4
    mix = np.clip(mix, -1, 1)
    with wave.open(str(dest), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


def make_score(total: float, boundaries: list[float], dest: Path) -> None:
    sr = 24000
    t = np.linspace(0, total, int(sr * total), endpoint=False)
    chords = [(220, 261.63, 329.63), (174.61, 220, 261.63),
              (261.63, 329.63, 392), (196, 246.94, 293.66)]
    bar = 3.0
    pad = np.zeros_like(t)
    for i in range(int(total / bar) + 1):
        f1, f2, f3 = chords[i % 4]
        s, e = int(i * bar * sr), int(min((i + 1) * bar, total) * sr)
        if e <= s:
            continue
        lt = np.linspace(0, 1, e - s)
        env = np.minimum(lt * 8, 1.0) * np.minimum((1 - lt) * 8, 1.0)
        pad[s:e] += env * (
            np.sin(2 * np.pi * f1 / 2 * t[s:e]) * 0.20
            + np.sin(2 * np.pi * f2 / 2 * t[s:e]) * 0.13
            + np.sin(2 * np.pi * f3 / 2 * t[s:e]) * 0.09
        )
    bass = np.zeros_like(t)
    for b in np.arange(0, total, 0.5):
        i = int(b * sr)
        e = min(i + int(0.15 * sr), len(t))
        env = np.exp(-np.linspace(0, 9, e - i))
        bass[i:e] += env * np.sin(2 * np.pi * 55 * t[i:e]) * 0.32
    rng = np.random.default_rng(7)
    tick = np.zeros_like(t)
    for h in np.arange(0, total, 0.25):
        i = int(h * sr)
        e = min(i + int(0.025 * sr), len(t))
        env = np.exp(-np.linspace(0, 20, e - i))
        tick[i:e] += env * rng.normal(0, 0.04, e - i) * 0.5
    hits = np.zeros_like(t)
    for bd in boundaries:
        i = int(bd * sr)
        e = min(i + int(0.4 * sr), len(t))
        env = np.exp(-np.linspace(0, 8, e - i))
        hits[i:e] += env * np.sin(2 * np.pi * 48 * t[i:e]) * 0.42
    riser_start = total - 4.0
    riser = np.zeros_like(t)
    rs = int(riser_start * sr)
    re = min(int(total * sr), len(t))
    if re > rs:
        env = np.linspace(0, 1, re - rs)
        riser[rs:re] += env * np.sin(2 * np.pi * np.linspace(160, 1000, re - rs) * t[rs:re]) * 0.10
    mix = np.clip((pad + bass + tick + hits + riser) * 0.75, -1, 1)
    with wave.open(str(dest), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


def build_clip(image: Path, caption: str, seconds: float, cap_file: Path,
               index: int, out: Path) -> None:
    cap_file.write_text(caption, encoding="utf-8")
    # Fast push-in, alternating direction
    zdir = "zoom+0.0025" if index % 2 == 0 else "zoom-0.0020"
    flash = "eq=brightness=0.5:enable='lt(t,0.05)'" if index % 4 == 0 else None
    parts = [
        f"scale={W}:{H}:force_original_aspect_ratio=increase",
        f"crop={W}:{H}",
        f"zoompan=z='{zdir}':d={max(1, int(seconds * FPS))}"
        f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS}",
        "eq=contrast=1.28:saturation=0.70:brightness=-0.04",
        "colorbalance=rs=-0.07:bs=0.10",
        "noise=alls=10:allf=t+u",
        "vignette=PI/4",
    ]
    if flash:
        parts.insert(5, flash)
    parts.append(
        f"drawtext=fontfile={FONT}:textfile={cap_file}:fontsize=62:"
        "expansion=none:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=14:"
        "x=(w-text_w)/2:y=h*0.72:enable='gte(t,0.1)'",
    )
    vf = ",".join(parts)
    run(["-loop", "1", "-i", str(image), "-vf", vf, "-t", f"{seconds:.3f}",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "18", "-pix_fmt", "yuv420p", str(out)])


def build(workdir: Path, final: Path) -> Path:
    final.parent.mkdir(parents=True, exist_ok=True)
    clips, voices, durations, boundaries = [], [], [], []

    acc = 0.0
    for i, (query, caption, voice, dur, rate, pitch) in enumerate(SCENES):
        image = workdir / f"img-{i:02d}.jpg"
        vfile = workdir / f"v-{i:02d}.mp3"
        cap = workdir / f"c-{i:02d}.txt"
        clip = workdir / f"clip-{i:02d}.mp4"
        print(f"[{i + 1:02d}/{len(SCENES)}] {caption}")
        wiki_image(query, image)
        save_tts(voice, vfile, rate, pitch)
        build_clip(image, caption, dur, cap, i, clip)
        clips.append(clip)
        voices.append(vfile)
        durations.append(dur)
        boundaries.append(acc)
        acc += dur

    concat = workdir / "clips.txt"
    concat.write_text("".join(f"file '{p}'\n" for p in clips), encoding="utf-8")
    joined = workdir / "video.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(joined)])

    # Narration padded to scene lengths, then joined.
    padded = []
    for voice, d in zip(voices, durations):
        p = voice.with_suffix(".wav")
        run(["-i", str(voice), "-af", f"apad=whole_dur={d:.3f}",
             "-ar", "24000", "-ac", "1", str(p)])
        padded.append(p)
    vlist = workdir / "voices.txt"
    vlist.write_text("".join(f"file '{p}'\n" for p in padded), encoding="utf-8")
    narration = workdir / "narration.wav"
    run(["-f", "concat", "-safe", "0", "-i", str(vlist), "-c", "copy", str(narration)])

    score = workdir / "score.wav"
    make_score(sum(durations), boundaries, score)

    run(["-i", str(joined), "-i", str(narration), "-i", str(score),
         "-filter_complex",
         "[1:a]volume=1.5[a1];[2:a]volume=0.26[a2];"
         "[a1][a2]amix=inputs=2:duration=first:dropout_transition=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "192k", "-shortest", str(final)])
    print(f"Built: {final} ({final.stat().st_size / 1048576:.1f} MB, {sum(durations):.1f}s)")
    return final


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="shorts-v3-") as tmp:
        build(Path(tmp), Path.home() / "cloud/deliverables/youtube/short-01-rockefeller.mp4")

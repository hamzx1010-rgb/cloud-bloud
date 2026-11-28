#!/usr/bin/env python3
"""Build a 9:16 documentary Short from public-domain images, TTS narration and a generated score.

No paid media API needed. Dependencies (installed locally):
    pip install imageio-ffmpeg edge-tts Pillow numpy requests

Source code lives in this repo; finished MP4 goes to ~/cloud/deliverables/youtube/.
"""

from __future__ import annotations

import asyncio
import math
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
HEADERS = {"User-Agent": "ShortsBuilder/1.0 (educational documentary)"}

# ---------------------------------------------------------------- topic config
TITLE = "Rockefeller: The First Billionaire"
QUERY = "John D Rockefeller"

SCENES = [
    {
        "search": "John D Rockefeller portrait",
        "caption": "THE FIRST BILLIONAIRE",
        "voice": "Before billionaires existed, there was one man who became the first.",
    },
    {
        "search": "New York City 1890 street",
        "caption": "HE STARTED WITH NOTHING",
        "voice": "John D. Rockefeller began with nothing in a city that never stopped.",
    },
    {
        "search": "oil refinery 19th century",
        "caption": "THEN HE FOUND OIL",
        "voice": "Then he found the thing that changed everything. Oil.",
    },
    {
        "search": "Standard Oil",
        "caption": "ONE COMPANY. THEN A MONOPOLY.",
        "voice": "One company grew into a monopoly that controlled almost every refinery in America.",
    },
    {
        "search": "Standard Oil 1911 supreme court",
        "caption": "1911: BROKEN APART",
        "voice": "In 1911, the government broke it apart. But the fortune stayed.",
    },
    {
        "search": "Rockefeller philanthropy university",
        "caption": "BUILD WHAT OUTLIVES YOU",
        "voice": "He gave away more than he kept. His name still lives in the schools he built.",
    },
]


# ------------------------------------------------------------------- helpers
def run(args: list[str]) -> None:
    subprocess.run([FFMPEG, "-y", *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wiki_image(query: str, dest: Path) -> Path:
    """Download the first usable public-domain-ish image from Wikimedia Commons."""
    params = {
        "action": "query", "generator": "search", "gsrsearch": query,
        "gsrnamespace": 6, "gsrlimit": 8, "prop": "imageinfo",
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
    except Exception as exc:  # noqa: BLE001 - fall back to a generated frame
        print(f"  wiki lookup failed ({exc}); using generated frame")
    return fallback_frame(dest, query)


def fallback_frame(dest: Path, label: str) -> Path:
    img = Image.new("RGB", (1600, 1600), (12, 18, 24))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 70)
    d.text((80, 760), label[:32], font=font, fill=(70, 160, 170))
    img.save(dest, quality=90)
    return dest


def save_tts(text: str, dest: Path) -> None:
    asyncio.run(edge_tts.Communicate(text, VOICE).save(str(dest)))


def audio_duration(path: Path) -> float:
    wav = path.with_suffix(".wav")
    run(["-i", str(path), "-ar", "24000", "-ac", "1", str(wav)])
    with wave.open(str(wav), "rb") as f:
        duration = f.getnframes() / f.getframerate()
    wav.unlink(missing_ok=True)
    return duration


def make_score(duration: float, dest: Path) -> None:
    """Dark cinematic drone with a slow pulse and soft impacts at scene starts."""
    sr = 24000
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    drone = (
        np.sin(2 * np.pi * 55.0 * t) * 0.45
        + np.sin(2 * np.pi * 82.41 * t) * 0.25
        + np.sin(2 * np.pi * 110.0 * t) * 0.18
    )
    pulse = 0.7 + 0.3 * np.sin(2 * np.pi * 0.22 * t)
    noise = np.random.default_rng(7).normal(0, 0.018, len(t))
    hit = np.zeros_like(t)
    for second in np.arange(0, duration, 7.5):
        idx = int(second * sr)
        end = min(idx + sr, len(t))
        env = np.exp(-np.linspace(0, 6, end - idx))
        hit[idx:end] += env * np.sin(2 * np.pi * 48 * t[idx:end]) * 0.35
    mix = np.clip((drone * pulse + noise + hit) * 0.55, -1.0, 1.0)
    pcm = (mix * 32767).astype("<i2")
    with wave.open(str(dest), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(pcm.tobytes())


def build_clip(image: Path, caption: str, seconds: float, caption_file: Path,
               out: Path) -> None:
    caption_file.write_text(caption, encoding="utf-8")
    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},"
        f"zoompan=z='min(zoom+0.0007,1.22)':d={max(1, int(seconds * FPS))}"
        f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},"
        "eq=contrast=1.18:saturation=0.72:brightness=-0.03,"
        "colorbalance=rs=-0.04:bs=0.07,"
        "noise=alls=7:allf=t+u,vignette=PI/5,"
        f"drawtext=fontfile={FONT}:textfile={caption_file}:fontsize=64:"
        "fontcolor=white:shadowcolor=black@0.9:shadowx=3:shadowy=3:"
        f"x=(w-text_w)/2:y=h*0.72:enable='lt(t,3.5)'"
    )
    run(["-loop", "1", "-i", str(image), "-vf", vf, "-t", f"{seconds:.3f}",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "20", "-pix_fmt", "yuv420p", str(out)])


def build_short(workdir: Path, final: Path) -> Path:
    final.parent.mkdir(parents=True, exist_ok=True)
    clips: list[Path] = []
    voices: list[Path] = []
    durations: list[float] = []

    for i, scene in enumerate(SCENES):
        image = workdir / f"image-{i:02d}.jpg"
        voice = workdir / f"voice-{i:02d}.mp3"
        caption_txt = workdir / f"caption-{i:02d}.txt"
        clip = workdir / f"clip-{i:02d}.mp4"

        print(f"[{i + 1}/{len(SCENES)}] {scene['caption']}")
        wiki_image(scene["search"], image)
        save_tts(scene["voice"], voice)
        duration = max(audio_duration(voice) + 0.6, 4.0)
        build_clip(image, scene["caption"], duration, caption_txt, clip)

        clips.append(clip)
        voices.append(voice)
        durations.append(duration)

    # Join video clips.
    concat_list = workdir / "clips.txt"
    concat_list.write_text("".join(f"file '{p}'\n" for p in clips), encoding="utf-8")
    joined = workdir / "video.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-c", "copy", str(joined)])

    # Narration padded to each scene length, then joined.
    voice_clips = []
    for voice, duration in zip(voices, durations):
        padded = voice.with_suffix(".padded.wav")
        run(["-i", str(voice), "-af",
             f"apad=whole_dur={duration:.3f}", "-ar", "24000", "-ac", "1",
             str(padded)])
        voice_clips.append(padded)
    voice_list = workdir / "voices.txt"
    voice_list.write_text("".join(f"file '{p}'\n" for p in voice_clips), encoding="utf-8")
    narration = workdir / "narration.wav"
    run(["-f", "concat", "-safe", "0", "-i", str(voice_list),
         "-c", "copy", str(narration)])

    score = workdir / "score.wav"
    make_score(sum(durations), score)

    run(["-i", str(joined), "-i", str(narration), "-i", str(score),
         "-filter_complex",
         "[1:a]volume=1.35[a1];[2:a]volume=0.22[a2];"
         "[a1][a2]amix=inputs=2:duration=first:dropout_transition=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "192k", "-shortest", str(final)])

    print(f"Done: {final} ({final.stat().st_size / 1024 / 1024:.1f} MB)")
    return final


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="shorts-") as tmp:
        build_short(Path(tmp), Path.home() / "cloud/deliverables/youtube/short-01-rockefeller.mp4")

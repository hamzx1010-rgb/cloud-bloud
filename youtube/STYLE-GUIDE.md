# Style Guide — Shorts

**Goal:** one repeatable style combining cinematic documentary (MagnatesMedia) with true-crime / internet-mystery (Brew), adapted for vertical Shorts.

## Sources and confidence

- ✅ **Direct viewing:** not available in this environment (no `yt-dlp`/`ffmpeg` at analysis time, no connected transcript tool).
- ✅ **Verified public data:** the link `youtu.be/fNh_GyRbJDA` is **"Rockefeller: The World's First Billionaire"** from **MagnatesMedia**. **Brew** (@brew) has ~2.8–2.9M subscribers, True Crime & Mysteries, 339 videos, ~32–39 min average, and **0% Shorts**.
- ⚠️ **Inferred:** pacing, colour and sound details come from published analyses of these channels, not frame-by-frame inspection. Revisit after the first real upload.

## Identity

- **Faceless:** voiceover only + archive imagery, screenshots, documents, generated B-roll.
- **Feel:** dark, cinematic documentary; "shocking truth finally solved."
- **Audience:** 18–34, mystery/true-crime/history/internet culture, US/UK/CA first.

## Hook (first 1–3 seconds) — golden rule

1. Open with the **shocking result or number**, never an intro or logo.
2. Examples:
   - "Before billionaires existed, there was one man who became the first."
   - "After 67 years, they finally found the truth."
   - "The internet found the killer before the police did."
3. The strongest word appears on screen first, very large.
4. **Never:** "welcome back", "in this video", long musical intro.

## Structure (40–60 seconds)

| Part | Time | Job |
|---|---|---|
| Hook | 0–3s | shock / number + open question |
| Rewind | 3–12s | "it started here..." fast context |
| Clues | 12–35s | 2–3 clues, tension rising |
| Turn | 35–48s | twist / discovery |
| Payoff | 48–56s | answer |
| CTA + loop | 56–60s | "next part..." + loop back |

## Pacing and edit

- Cut every **1.5–2.5s**; in the hook every **0.8–1.2s**.
- Slow push-in (Ken Burns) on stills + a flash on each clue.
- Mostly **hard cuts**, with flash/zoom on the reveal.
- Music rises gradually, then a **hit** at the turn.

## On-screen text

- Heavy sans font (e.g. DejaVu Sans Bold / Anton), white with soft black shadow.
- **2–4 words max** per screen, lower third or centre.
- Highlight one word in the signature colour (orange/red).
- Full captions burned in at the bottom, synced to voice.

## Colour and image

- Palette: **dark + teal/orange**, low saturation, light grain, vignette.
- Low-key lighting, high contrast, "old archive" look for past scenes.

## Audio

- Calm, serious narrator; short sentences.
- Music: cinematic drone + rising tension + hit at reveal.
- Light SFX: click for a clue, whoosh for a transition, low boom for shock.
- **Licensed sources only** (royalty-free / public domain). No protected music.

## Signature elements (repeat every time)

1. Title formula: **"After [X Years]..."** or **"How [The Internet/Reddit] [Caught/Knew]..."**.
2. ████ redaction blocks over sensitive names.
3. Document close-up with a zoom onto one line.
4. Small timecode in "minute by minute" stories.
5. Loop ending: last sentence leads back to the hook's first word.

## Safety and rights (non-negotiable)

- Do not generate fake footage of real victims/perpetrators or real violent events; use abstract visuals, documents, maps, public-domain archive.
- Never present AI-generated footage as real; add an AI disclosure where required by YouTube policy.
- Avoid sensational titles naming real victims; focus on the mystery.
- Fact-check every number and date before publishing.

## Production pipeline (no paid API)

`youtube/build_short.py` assembles a Short from Wikimedia Commons images (public domain), `edge-tts` narration, a generated ambient score, and ffmpeg (zoom, colour grade, grain, vignette, captions, audio mix). Output: 720×1280, 30fps H.264/AAC MP4 into `~/cloud/deliverables/youtube/`.

---
name: bebas-render-muse
description: Make vertical 1080x1920 videos right on the agent machine (local / VM / GitHub Actions) with no external AI video service, so there are no region or datacenter IP blocks. Use when an AI video tool refuses because of region, or when you need a fast explainer video from a script.
---

# BebasRender Muse — AI Video Without Region Blocks

AI video services often reject agents because of datacenter IPs or
unsupported regions. This skill avoids the problem entirely: the video
is rendered with code on your own machine (Python + Pillow + ffmpeg),
calling no external video service at all.

## How to use

1. Write `brief.json`:

```json
{
  "channel": "Your Channel",
  "duration": 24,
  "audio": "narration.mp3",
  "character": true,
  "captions": true,
  "music": true,
  "scenes": [
    {"text": "Hook 0-2s: the anomaly", "sub": "the how-come question"},
    {"text": "The core mechanism", "sub": "short explanation"},
    {"text": "Visual payoff", "sub": "conclusion + comment prompt"}
  ]
}
```

2. Render:

```bash
pip install pillow   # once; needs ffmpeg + DejaVu font
python render.py brief.json out/video.mp4
```

3. Verify before sending: check duration and size with `ffprobe`,
   and inspect a middle frame.

## Rules

- Vertical 1080x1920, 30fps, H.264 yuv420p, CRF 19.
- Big text readable on a phone, clear of Shorts/Reels/TikTok UI:
  keep important text out of the bottom 250px.
- Hook: 0-2s anomaly, 2-5s question, then one core mechanism.
- Optional narration: a local mp3 file (e.g. from a TTS API), merged
  automatically; video length follows the brief duration.
- Never call a region-blocked AI video service from this skill. For
  richer visuals, use other local motion skills that also render
  locally.
- On GitHub Actions: a sample workflow is in the repo, the mp4 comes
  back as an artifact.

## Honest limits

This is a procedural animation renderer, not an AI video
generator: it does not unblock Meta/Veo/Kling region restrictions,
it routes around them by rendering locally, with a living
character, captions, generated music, and voice-synced mouth.

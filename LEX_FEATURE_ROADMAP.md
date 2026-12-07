# LEX feature roadmap

## Foundation (in this package)
- Android app shell and project list.
- Wikimedia Commons media discovery/download with license metadata.
- Single-video trim and MP4 export.
- Four-language on-device speech preview.
- GitHub Actions debug APK build.

## Next development milestones
1. Add a proper media-bin index for downloaded assets and import them into projects.
2. Implement a timeline model with multiple video/audio/text tracks and clip positioning.
3. Add preview playback and clip splitting.
4. Add audio mixing and volume automation.
5. Add text/caption overlays and subtitle export/burn-in.
6. Add transitions and a small set of low-memory effects.
7. Add a licensed music provider or curated public-domain/CC music catalog with per-track license metadata.
8. Add optional neural TTS provider support; download voice assets only on demand and never preload large models on low-RAM devices.
9. Add automated unit tests and physical-device testing on low-memory Android devices.

## Low-RAM design rules
- Do not load AI models at startup.
- Download media only when requested.
- Avoid retaining full-resolution bitmaps in memory.
- Keep editing/export operations sequential on low-memory devices.
- Warn before large downloads and exports.

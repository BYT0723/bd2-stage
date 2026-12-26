# Implementation Plan: Wallpaper Engine Stage HUD

Source specs: `docs/CAPABILITY-MAP.md`, `docs/specs/SPEC-audio-spectrum.md`, `docs/specs/SPEC-now-playing.md`, `docs/specs/SPEC-stage-decoration.md`

## Overview

Add three optional visual layers inspired by the reference image: a Wallpaper Engine audio spectrum, a Now Playing card with media thumbnail and local clock, and stage decoration. Existing viewer bundle, characters, spotlight backgrounds, foreground lighting, and ground shadow remain intact.

## Architecture Decisions

- Implement each capability as an isolated classic script under `custom/`; do not patch the upstream viewer bundle.
- Keep audio-reactive and media API content hidden when Wallpaper Engine APIs are unavailable; do not simulate external playback.
- Use `window.wallpaperRegisterAudioListener`, `window.wallpaperRegisterMediaPropertiesListener`, and `window.wallpaperRegisterMediaThumbnailListener` as documented by Wallpaper Engine.
- Keep decorative nodes non-interactive and scoped to the viewer; capture a downscaled reflection only on mount, character entry, or resize.
- Add all scripts to the template and hash/stamp/verification pipeline only after each module has focused tests.

## Dependency Graph

```text
audio-spectrum ─┐
now-playing ────┼── independent optional overlays
stage-decoration┘    (uses existing viewer stage layers)
```

Delivery order: audio spectrum → Now Playing → stage decoration → entry-point integration and full regression.

## Task List

### Phase 1: Audio spectrum vertical slice
- [x] Task 1: Test-first Wallpaper Engine spectrum module
  - Acceptance: callback registration, 128-band channel mapping, level clamping, malformed input safety, and missing-API fallback are covered.
  - Verify: focused `tests.test_audio_spectrum` and `python3 tools/test.py`.

### Phase 2: Now Playing vertical slice
- [x] Task 2: Test-first media card and local clock
  - Acceptance: optional metadata/thumbnail fields, safe text rendering, listener guards, no stale media display, and clock formatting are covered.
  - Verify: focused `tests.test_now_playing` and `python3 tools/test.py`.

### Phase 3: Stage decoration vertical slice
- [x] Task 3: Test-first petals, floor rings, and reflection
  - Acceptance: reduced-motion behavior, non-interactive layers, cleanup/duplicate guards, and safe reflection fallback are covered.
  - Verify: focused `tests.test_stage_decoration` and `python3 tools/test.py`.

### Phase 4: Entry-point integration and delivery
- [x] Task 4: Test-first template loading and script stamping
  - Acceptance: all three scripts are loaded from the template, stamped into local assets, and content-hash versioned in generated `index.html`.
  - Verify: focused custom-script pipeline test and `python3 tools/test.py`.
- [x] Task 5: Verification gates, documentation, and full runtime checks
  - Acceptance: verification checks all three script hashes, generated runtime scripts stay ignored, README explains host API behavior, and the upstream bundle remains untouched.
  - Verify: `python3 tools/stamp.py`, `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.

### Checkpoint: Complete
- [x] All spec success criteria pass.
- [ ] Wallpaper Engine manual check confirms live audio/media callbacks; browser smoke confirms unsupported-host fallback.
- [x] `git diff --stat` and status contain only the approved feature scope.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Media session omits title, artist, album art, or changes asynchronously | Med | Treat every field as optional; clear stale data; provide restrained fallback. |
| Non-WE hosts do not expose audio/media APIs | Med | Feature-detect and hide API-dependent components; clock and existing wallpaper remain usable. |
| Reflection snapshot causes GPU readback | Med | Cap at 960px wide and capture only on mount, character entry, or resize; never sample every frame. |
| Decorative layers obscure character interaction or settings | Med | Scope to viewer, keep `pointer-events:none`, and preserve established layer order. |
| Animation is distracting or motion-sensitive | Low | Sparse petals and `prefers-reduced-motion` support. |

## Open Questions

- None; module scope and host fallback behavior were approved.

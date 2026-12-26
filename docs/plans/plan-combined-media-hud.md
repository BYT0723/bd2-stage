# Implementation Plan: Combined Media and Spectrum HUD

Source spec: `docs/specs/SPEC-combined-media-hud.md`

## Overview

Keep the existing Wallpaper Engine audio and media APIs, but make the spectrum a child of the media card instead of a full-stage overlay. Preserve the clock and stage decoration.

## Architecture Decisions

- `bd2-now-playing.js` owns the card DOM and a `.bd2-audio-spectrum-slot` mount point.
- `bd2-audio-spectrum.js` feature-detects that mount point and registers the audio listener only when the unified media card exists.
- Load the media script before the audio script; do not add cross-script global state or patch the upstream bundle.
- Measure the slot, not the viewport, when sizing the spectrum canvas; keep a compact fallback backing size while the card is hidden.

## Dependency Graph

```text
media card DOM + spectrum slot → compact spectrum canvas → script order/stamp integration
```

## Task List

### Phase 1: Unified media card
- [x] Task 1: Test-first card layout and spectrum mount point
  - Acceptance: card has one compact spectrum slot; media content and accessibility behavior remain unchanged.
  - Verify: focused `tests.test_now_playing` and `python3 tools/test.py`.

### Phase 2: Compact spectrum
- [x] Task 2: Test-first spectrum rendering inside the card slot
  - Acceptance: canvas is attached only to the slot, stays within its width, resizes with the slot, and still handles malformed/missing API cases.
  - Verify: focused `tests.test_audio_spectrum` and `python3 tools/test.py`.

### Phase 3: Runtime integration
- [x] Task 3: Test-first script order, stamping, and visual verification
  - Acceptance: template loads media before audio, stamp output order matches, no full-stage spectrum remains, README reflects the unified widget.
  - Verify: `python3 tools/stamp.py`, `python3 tools/test.py`, `python3 tools/verify.py`, `python3 tools/smoke.py`; inspect 1280×720 and 1920×1080 screenshots.

### Phase 4: Cover and label correction
- [x] Task 4: Remove the card label and accept the web thumbnail event shape
  - Acceptance: no "Now Playing" label; `event.thumbnail` renders without `hasThumbnail`; data URI and bare Base64 are supported; invalid artwork still fails closed.
  - Verify: focused `tests.test_now_playing`, `python3 tools/test.py`, `python3 tools/verify.py`, `python3 tools/smoke.py`, and a mocked-thumbnail screenshot.

### Checkpoint: Complete
- [x] All delta-spec success criteria pass.
- [x] Browser fallback remains clean; real Wallpaper Engine callbacks remain subject to a Windows runtime check.
- [x] Only approved files changed; generated assets remain ignored.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Audio script runs before its mount point | High | Load `bd2-now-playing.js` first and assert order in the pipeline test. |
| Hidden card reports zero width during initial audio callbacks | Med | Use a card-sized fallback backing store and remeasure on callbacks/resize. |
| Metadata API is unavailable while audio API exists | Med | Hide the unified card/spectrum rather than restoring a detached full-width visualizer. |
| Narrow viewport causes title or bars to overflow | Med | Bound card width by viewport, truncate text, and derive canvas width from the slot. |

## Open Questions

- None; the user approved the compact left-side card with spectrum below its metadata.

# Implementation Plan: Ignore the Wallpaper's Own Audio

Source spec: `docs/specs/SPEC-hud-ignore-own-audio.md`

## Overview

Wrap `HTMLMediaElement.prototype.play` once to track any page audio that is playing. Expose the active state through `window.__bd2OwnAudioActive` so the spectrum can decay instead of following loopback samples. Filter out metadata events that identify the page itself (title only, no artist/album) and ignore thumbnails arriving for such events.

## Architecture Decisions

- Detection lives in `custom/bd2-now-playing.js` because it loads before the deferred app bundle can create voice `Audio` elements, and because it owns the HUD card.
- The gate only observes `play` plus media lifecycle events; it never blocks or replaces playback.
- Self media is detected conservatively: title must match the page/app title and every other metadata field must be empty. Real tracks always pass.
- While a real track is displayed, a self event is ignored so the existing card and cover stay intact.

## Task List

- [x] Task 1: Write failing regression tests for self-media filtering and own-audio gating.
- [x] Task 2: Implement own-audio lifecycle gate and self-media filtering in `bd2-now-playing.js`.
- [x] Task 3: Gate spectrum samples while own audio is active.
- [x] Task 4: Run gates, verify in Chromium, document and commit locally.

## Risks

| Risk | Mitigation |
|---|---|
| Real player sends no metadata and its title equals the page title | Extremely unlikely; requires exact page title and zero other metadata |
| Own audio ends without an event | Pause/ended/emptied/error listeners plus rejected-play cleanup; next `play` resyncs |
| Spectrum briefly freezes when a voice clip plays over external music | Expected while own audio is active; decay is smooth and resumes immediately after |

## Open Questions

None.

## Outcome

- `python3 tools/patch.py && python3 tools/verify.py` → `VERIFY OK files=1959 total=540.7MB`.
- `make check` → 37/37 tests passed; `check_fav_random.py` all PASS.
- Chromium 159 at 1920×1080 with stubbed WE APIs: self-title event kept card hidden; real track displayed; self event during real track did not overwrite title/thumbnail; a real `Audio` element set `__bd2OwnAudioActive=true` on play and `false` after ended; console logs empty.

# Implementation Plan: Media HUD Default Off

Source spec: `docs/specs/SPEC-hud-default-off.md`

## Overview

Hide the media/spectrum card and clock by default, and add a Wallpaper Engine `hud` combo to explicitly enable them.

## Architecture Decisions

- Keep the existing card/clock DOM and media listeners; change visibility only.
- Chain `wallpaperPropertyListener.applyUserProperties` so the existing FPS property handler still receives events.
- Treat missing media metadata as hidden even when the HUD is enabled; the clock can show independently.
- Default to off in all hosts; no localStorage or URL override.

## Task List

- [x] Task 1: Test-first default-hidden + property toggle
  - Acceptance: default card/clock hidden; `hud=on` shows them; `hud=off` hides; existing listener chained; missing media APIs stay hidden.
  - Verify: focused `tests.test_now_playing`, full tests, screenshots off/on.

### Checkpoint: Complete
- [x] All delta-spec success criteria pass.
- [x] No bundle or FPS behavior changes.

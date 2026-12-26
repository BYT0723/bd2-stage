# Implementation Plan: 30fps Live Reflection

Source spec: `docs/specs/SPEC-live-reflection.md`

## Overview

Replace the static reflection snapshot with a 30fps live draw loop while keeping the measured foot line, strip crop, and existing stage layers.

## Architecture Decisions

- Keep geometry capture (sample, alpha read, foot detection) on mount/entry/resize only.
- Cache `liveSource`, `liveFootNorm`, and `liveStripNorm`; live ticks use one cropped `drawImage`.
- Throttle `requestAnimationFrame` to 30fps with a drift-corrected accumulator.
- Skip drawing when the source canvas changes, the page is hidden, or reduced motion is active.
- Add a test-only rAF fake to assert live draws happen without extra alpha reads.

## Task List

### Phase 1: Live strip
- [x] Task 1: Test-first 30fps reflection loop
  - Acceptance: live draws occur, no per-frame `getImageData`, one rAF pending, reduced motion schedules none.
  - Verify: focused `tests.test_stage_decoration`, full tests, real-GPU draw-rate probe.

### Checkpoint: Complete
- [x] All delta-spec success criteria pass.
- [x] Real-GPU rate probe reports ~30 draws/s.
- [x] No unrelated bundle or stage changes.

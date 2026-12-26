# Implementation Plan: Foot-Anchored Reflection

Source spec: `docs/specs/SPEC-reflection-anchor.md`

## Overview

Replace the full-screen, 94%-origin reflection with a cropped lower-leg strip whose bottom edge sits on the measured foot line.

## Architecture Decisions

- Reuse the existing low-frequency capture loop; add one downscaled sample canvas and one alpha read per capture.
- Detect the foot row by opaque-pixel density so thin props below the feet do not move the axis.
- Draw only the lower 18% strip ending at that row, then flip about its bottom edge in CSS.
- Keep the existing wrappers and triggers; no bundle changes.
- If a character switch captures a blank canvas, retry up to 12 times at 160ms before giving up.
- Measure source geometry with layout metrics, not `getBoundingClientRect()`, because the carousel transform is active during a switch.

## Task List

### Phase 1: Foot-anchored strip
- [x] Task 1: Test-first foot-line measurement and strip geometry
  - Acceptance: waterline matches the measured foot line; a thin staff below the feet is ignored; reflection is a strip, not the full canvas; existing reduced-motion and failure behavior remains.
  - Verify: focused `tests.test_stage_decoration`, `python3 tools/test.py`, browser screenshots of the feet region.

### Checkpoint: Complete
- [x] All delta-spec success criteria pass.
- [x] No per-frame readback or bundle changes.
- [x] Generated assets remain ignored.

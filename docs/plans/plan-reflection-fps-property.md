# Implementation Plan: Reflection FPS Property

Source spec: `docs/specs/SPEC-reflection-fps-property.md`

## Overview

Replace the fixed reflection rate with a `reflectionFps` property (`15` / `30` / `60`, default `30`). Keep the foot-anchored strip, geometry capture, and reduced-motion behavior unchanged; only the live redraw cadence becomes configurable.

## Architecture Decisions

- Keep one derived `reflectionInterval` variable; rate changes only update the interval and reset the cadence anchor.
- Fold the new key into the existing decoration property handler (which already chains FPS/HUD handlers) instead of adding another wrapper layer.
- Add a 1ms tolerance to the due-time comparison so a nominal 60fps setting matches 16.7ms display frames instead of alternating to 30.
- Parse only the three advertised rates; everything else falls back to 30.

## Task List

### Phase 1: Contract
- [x] Task 1: Extend the stage-decoration harness to simulate 16.7ms frames and assert default 30fps, 15/30/60 rates, invalid fallback, and handler chaining.

### Checkpoint: Contract
- [x] Focused test fails for the right reason (default is still 15fps).

### Phase 2: Behavior
- [x] Task 2: Implement the rate variable, parser, and property key in `custom/bd2-stage-decoration.js`.
- [x] Task 3: Add the `reflectionFps` combo to `project.json` (index 24, order 124, default `30`).

### Checkpoint: Behavior
- [x] Focused test passes; geometry, reduced-motion, and petals assertions unchanged.

### Phase 3: Docs + gates
- [x] Task 4: Update README and reflection specs; mark the new delta implemented; re-stamp.
- [x] Task 5: Run `tools/test.py`, `tools/verify.py`, `tools/smoke.py`.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| 60fps collapses to 30 on 16.7ms frames | Med | 1ms due-time tolerance, asserted by the 60fps case |
| Rate change remounts/recaptures reflection | Med | Only update interval + `lastLiveAt`; geometry path untouched |
| Invalid WE value breaks the loop | Med | Parser falls back to 30 for anything outside 15/30/60 |
| Handler chain replaced | High | Chain `previous.applyUserProperties`; spy assertion |

## Open Questions

None — user approved default 30, three rates, and no refresh-follow option.

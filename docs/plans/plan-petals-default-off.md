# Implementation Plan: Petals Default Off + Property Toggle

Source spec: `docs/specs/SPEC-petals-default-off.md`

## Overview

Stop mounting the petal layer unless the user enables the new `petals` Wallpaper Engine property. The reflection, foot-line geometry, and 15fps live redraw stay untouched. Property handling follows the existing `hud` pattern: chain `applyUserProperties`, keep no local persistence.

## Architecture Decisions

- Single gate: `ensureLayers()` decides whether petals exist, so wrapper rebuilds and runtime toggles share one path.
- Default `petalsEnabled = false`; no layer is created at boot, so the full-screen `mix-blend-mode` layer costs nothing until enabled.
- `prefers-reduced-motion` stays authoritative over the property.
- Reuse the `hud` combo shape and value parsing (`off`/`on`, truthy aliases) to keep WE behavior predictable.

## Task List

### Phase 1: Contract
- [x] Task 1: Extend the stage-decoration harness with a property listener spy and failing assertions for default-off, `on`, `off`, chaining, and reduced-motion.

### Checkpoint: Contract
- [x] Focused test fails for the right reason (default petals present today).

### Phase 2: Behavior
- [x] Task 2: Read the `petals` property in `custom/bd2-stage-decoration.js` and gate petal mounting/removal in `ensureLayers()`.
- [x] Task 3: Add the `petals` combo to `project.json` (`off`/`on`, default `off`, index 23, order 123).

### Checkpoint: Behavior
- [x] Focused test passes; reflection assertions unchanged.

### Phase 3: Docs + gates
- [x] Task 4: Update `README.md`, `docs/specs/SPEC-stage-decoration.md`, and mark `docs/specs/SPEC-petals-default-off.md` implemented; re-stamp.
- [x] Task 5: Run `tools/test.py`, `tools/verify.py`, `tools/smoke.py`.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Property handler replaces FPS/HUD handler | High | Chain `previous.applyUserProperties` and assert the spy is called |
| Toggle off leaves petals layer mounted | Med | Remove the whole layer in the same `ensureLayers()` gate |
| Reduced motion still mounts petals | Med | Property path calls `ensureLayers()`, which skips petals under reduced motion |
| Reflection regresses | Med | Keep reflection mount path untouched; existing contract test stays |

## Open Questions

None — user approved browser default-off and two-state `off`/`on`.

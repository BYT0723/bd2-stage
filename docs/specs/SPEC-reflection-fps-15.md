# Spec Delta: 15fps Live Reflection

Status: implemented (frame rate superseded by `docs/specs/SPEC-reflection-fps-property.md`: 15/30/60 selectable, default 30fps)

## Objective

Cut the live reflection redraw cost in half while keeping the foot-anchored strip and the existing stage layers unchanged.

## Current Behavior

- `custom/bd2-stage-decoration.js` redraws the reflection strip at 30fps (`REFLECTION_LIVE_FPS = 30`).

## New Behavior

- Redraw the reflection strip at **15fps** (`REFLECTION_LIVE_FPS = 15`) using the existing throttled `requestAnimationFrame` loop.
- No other geometry, opacity, strip height, or stage-layer behavior changes.

## Success Criteria

1. The live loop emits about 15 draws/s instead of about 30.
2. No per-frame alpha reads; `getImageData` still runs only during geometry capture.
3. Reduced-motion mode still removes the reflection and schedules no live loop.
4. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: keep one rAF callback pending; use the cached foot line.
- Ask first: changing reflection opacity or strip height, or raising the rate above 15fps again.
- Never: read alpha every frame, modify the viewer bundle, or block character interaction.

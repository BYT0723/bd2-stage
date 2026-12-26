# Spec Delta: 30fps Live Reflection

Status: implemented (frame rate superseded by `docs/specs/SPEC-reflection-fps-property.md`: 15/30/60 selectable, default 30fps)

## Objective

The foot-anchored reflection was a still snapshot, so it visibly detached from the character's idle motion. Replace the static content with a low-cost live reflection while keeping the foot-line geometry and existing stage layers.

## Current Behavior

- `custom/bd2-stage-decoration.js` captures the lower-leg strip only on mount, character entry, resize, or source replacement.
- The snapshot content stays frozen between those events.

## New Behavior

- Redraw the reflection strip at **30fps** using a throttled `requestAnimationFrame` loop.
- Cache the measured foot line and strip height; do **not** call `getImageData` per frame.
- Use one cropped `drawImage(source → reflection canvas)` per live tick.
- Keep recalculation of geometry on mount, character entry, resize, and source replacement.
- Pause drawing while `document.visibilityState === 'hidden'`.
- Keep reduced-motion behavior: no live loop, no reflection.
- Skip live drawing when the current Spine canvas differs from the captured source, so a switch cannot paint the old character into the new reflection.

## Success Criteria

1. Live reflection emits about 30 draws/s in a real-GPU run.
2. No per-frame alpha reads; `getImageData` runs only during geometry capture.
3. Foot-line alignment and carousel-transform handling remain correct.
4. Reduced-motion mode still removes the reflection and schedules no live loop.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: cap the reflection width at 960px; use the cached foot line; keep one rAF callback pending.
- Ask first: raising the rate above 30fps or adding a second render.
- Never: read alpha every frame, modify the viewer bundle, or block character interaction.

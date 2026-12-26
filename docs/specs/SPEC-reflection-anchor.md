# Spec Delta: Foot-Anchored Reflection

Status: implemented

## Objective

The current reflection is a full-screen canvas flipped around a fixed point at 94% of the viewport height. That axis is not the character's foot line, so different characters, scales, and poses leave a visible gap or overlap. This change anchors the reflection waterline to the measured foot line and limits the reflection to a lower-leg strip.

## Current Behavior

- `custom/bd2-stage-decoration.js` creates a full-size reflection canvas.
- It copies the entire Spine canvas and flips it with `transform-origin: 50% 94%`.
- The axis is viewport-relative, not character-relative; measured feet at 95.6% leave the axis about 1.6% above the foot line.

## New Behavior

- Downscale the Spine canvas to at most 960px wide for one snapshot.
- Detect the ground-contact row from alpha, requiring a small number of opaque pixels so a thin staff or ribbon below the feet is ignored.
- Copy only the lower 18% strip ending at that foot row.
- Position the strip so its bottom edge sits on the foot line, then flip it with `transform-origin: 50% 100%`.
- Use untransformed layout metrics (`offsetWidth/Height/Left/Top`) for the source geometry, not `getBoundingClientRect()`: the carousel rotates/scales the character container while switching, and transformed rects push the reflection off-screen.
- The reflection extends downward from the foot line and is clipped by the existing viewer overflow.
- Recalculate geometry on initial mount, character entry, source replacement, and resize; redraw the strip at 15/30/60fps (default 30) without per-frame alpha sampling (see `docs/specs/SPEC-live-reflection.md` and `docs/specs/SPEC-reflection-fps-property.md`).
- If a switch captures a blank canvas before the new character draws, retry up to 12 times at 160ms instead of leaving an empty reflection.
- Keep reduced-motion and copy-failure behavior unchanged.

## Success Criteria

1. The reflection canvas is a strip, not the full viewer canvas.
2. The strip's bottom edge matches the measured foot line within 1.5px.
3. A thin staff tip below the feet does not become the reflection axis.
4. One alpha read happens per geometry capture, with bounded retries only while the canvas is blank; live redraws do not read alpha.
5. Switching characters recovers a non-empty reflection without a manual resize, including while the carousel transform is active.
6. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: use a downscaled snapshot; read alpha once per capture; keep the reflection non-interactive and below the character.
- Ask first: changing reflection opacity, strip height, or adding a rate option outside 15/30/60.
- Never: sample the WebGL canvas every frame, modify the upstream viewer bundle, or change the stage background.

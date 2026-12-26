# Spec Delta: Remove Floor Rings

Status: implemented

## Objective

Remove the bottom concentric ring decoration. The reference image used rings as a stage cue, but the current rings sit under the feet and read as an extra UI element rather than part of the floor.

## Current Behavior

- `custom/bd2-stage-decoration.js` creates `.bd2-stage-floor`, a 72%-wide layer with three radial-gradient rings.
- Rings are mounted in normal motion and expected by the decoration test.

## New Behavior

- Do not create or style `.bd2-stage-floor`.
- Keep floating petals, the foot-anchored reflection, reduced-motion behavior, and existing stage backgrounds/lights unchanged.
- Track layer initialization with an internal readiness flag instead of relying on the floor element.

## Success Criteria

1. No `.bd2-stage-floor` element or CSS is produced.
2. Petals and reflection still mount and update as before.
3. Reduced-motion mode still mounts neither petals nor reflection.
4. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass; screenshots show no bottom rings.

## Boundaries

- Always: keep the background ground/light pool; keep layers non-interactive and `aria-hidden`.
- Ask first: adding a replacement floor decoration.
- Never: alter the viewer bundle, character assets, or stage background images.

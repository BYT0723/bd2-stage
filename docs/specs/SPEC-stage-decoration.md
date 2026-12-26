# Spec: `stage-decoration` — V1

## Objective

Extend the existing spotlight stage with the reference image's subtle floating pink petals and a restrained character reflection. Reuse existing character and lighting layers; do not replace the stage or change character behavior. Petals are opt-in: the `petals` Wallpaper Engine property defaults to `off`.

## Tech Stack

- Vanilla classic JavaScript, CSS, and Canvas 2D; no dependencies.
- Existing `.bd2-bg-layer`, viewer wrapper, Spine canvas, ground shadow, and foreground-light stacking.
- Recalculate reflection geometry only at initial mount, character entry, or viewport resize; cap the reflection backing width at 960px. Redraw the live strip at 30fps by default, selectable 15/30/60 via the `reflectionFps` property; see `docs/specs/SPEC-live-reflection.md` and `docs/specs/SPEC-reflection-fps-property.md`.
- The reflection is a cropped lower-leg strip anchored to the detected foot line; see `docs/specs/SPEC-reflection-anchor.md`.
- Petals mount only when the `petals` property is `on` and motion is allowed; see `docs/specs/SPEC-petals-default-off.md`.

## Commands

```sh
python3 tools/test.py
python3 tools/verify.py
python3 tools/smoke.py
```

## Project Structure

```text
custom/bd2-stage-decoration.js → optional, non-interactive decorative layers
templates/index.html           → include the custom script
index.html                     → generated/development entry-point script include
tests/test_stage_decoration.py → layer, cleanup, and reduced-motion assertions
```

## Code Style

Use a self-contained IIFE and existing custom-script conventions. Keep DOM work scoped to the wallpaper viewer, mark decorative layers `aria-hidden`, and use `pointer-events:none`. Honor `prefers-reduced-motion`; fail closed if the canvas copy is unavailable.

## Testing Strategy

- Test layer creation/cleanup guards, non-interactive styling, reduced-motion handling, and reflection capture only on discrete events (not a timer).
- Run static verification and browser smoke.
- Manually inspect character changes, resize, and the Wallpaper Engine runtime to validate stacking and visual alignment.

## Boundaries

- Always: keep the reflection subtle and below the character; keep petals sparse; avoid blocking the character hit layer or settings panel.
- Ask first: adding new project properties or replacing current backgrounds/lights.
- Never: edit character assets, alter Spine animation, add large baked media, or make decoration required for page startup.

## Success Criteria

1. Petals are absent by default and, when `petals=on`, drift subtly with no interaction interception; reduced motion stays petal-free.
2. No bottom floor rings are rendered; the existing background ground/light pool remains visible.
3. Reflection is a subtle lower-leg strip whose waterline sits on the measured foot line; geometry updates on mount/entry/resize and content redraws at 15/30/60fps (default 30).
4. Character selection, animation, hit testing, existing lights, and ground shadow remain functional.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Out of Scope (Deferred)

- Per-character hand-authored reflection alignment.
- Full 3D floor rendering or physically accurate reflections.
- New Wallpaper Engine settings for decoration intensity.

## Open Questions

- None for V1; reflection is an approximation, consistent with the project's existing 2D scene layers.

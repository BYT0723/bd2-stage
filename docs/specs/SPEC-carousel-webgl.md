# Spec Delta: WebGL Carousel Transition

Status: implemented

## Objective

Restore the character-switch transition after the stage, reflection, and character moved into one WebGL canvas. The old DOM snapshot rotated the whole canvas (including the stage) and broke after the single-canvas merge.

## Current Behavior

- `wallpaperCarousel.ts` snapshots the WebGL canvas into a 2D overlay and animates CSS transforms on both the overlay and the Spine container. With the stage inside the canvas and `preserveDrawingBuffer: false`, this is impossible and would move/rotate the stage.

## New Behavior

- On `carousel.swap()`, the old character scene FBO is copied once in WebGL to a transition snapshot before the old player is disposed; the Pixi stage and reflection stay fixed.
- A 2D affine card shader slides the old character out to a random side (`26%` viewport width, `scale 1 → 0.88`, opacity/brightness fade, 360ms) and slides the new character in from the opposite side (`scale 0.9 → 1`, opacity/brightness fade-in, 460ms) when `carousel.enter()` fires. No perspective or rotateY is applied, so characters keep their normal proportions.
- Direction randomness, FPS boost, hit-layer lock (restored after the enter animation), 3s hold fallback, reduced-motion skip, and cleanup semantics are preserved. No DOM snapshot, 2D canvas, or WAAPI transform of the page container remains.
- Snapshot resources are released on transition end/reveal/unmount; no extra `gl.clear` is added.

## Success Criteria

1. Character switches show the old character sliding out and the new character sliding in from the opposite side at normal proportions, while the Pixi stage/reflection stay still; direction is random per switch.
2. `prefers-reduced-motion` and environments without WAAPI keep the instant swap; no console or WebGL errors.
3. The only WebGL canvas remains `canvas.spine-player-canvas`; no `.bd2-carousel-out` DOM node or 2D snapshot is created.
4. Unit/contract tests, build, verify, smoke, and FPS probe pass; `preview.png` is refreshed.

## Boundaries

- Always: keep the stage static, use the existing constants/timing, clean up snapshot resources, avoid extra clears.
- Ask first: changing carousel timing/easing/direction policy, stage visuals, or reflection behavior.
- Never: return to a second 2D snapshot overlay or CSS-transform the shared canvas.

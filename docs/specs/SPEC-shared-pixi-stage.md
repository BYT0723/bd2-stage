# Spec Delta: Shared-Context Pixi Stage

Status: implemented

## Objective

Merge the PixiJS procedural stage into the Spine WebGL context so the wallpaper renders stage, reflection, and character in one WebGL canvas and one composite pass. This implements the deferred single-context item from `SPEC-fbo-reflection.md`.

## Current Behavior

- `WallpaperPixiStage.vue` creates a second WebGL canvas (`.bd2-pixi-stage__canvas`) and a separate PIXI `Application` with its own rAF ticker at 30fps.
- The compositor samples only the Spine scene FBO and reflection FBO; the stage remains a separate DOM layer beneath the canvas.

## New Behavior

- `wallpaperSpinePlayer.ts` registers the shared Spine GL context/canvas through `wallpaperStageLayer.ts`; `WallpaperPixiStage.vue` initializes PIXI on that context (with a detached canvas for PIXI's view) and renders into a `RenderTexture` at stage size (DPR capped at 2).
- The stage component keeps its own 30fps ticker, reduced-motion/static and hidden-tab behavior, theme/element/layout watchers, and CSS fallback wrapper, but no longer mounts a canvas element. `pixiStageEnabled=false` returns no stage texture and shows the existing CSS gradient fallback.
- `WallpaperCompositor` samples the PIXI render texture (Y-flipped to match screen orientation) under the reflection below the foot and under the Spine scene, compositing premultiplied alpha in one shader. PIXI renders with `clear: false`, resets renderer/geometry state around the shared context, and releases the shared context without losing it on unmount.
- The shared context gains a stencil buffer for PIXI compatibility; no extra `gl.clear` calls are added to the Spine canvas clear count.

## Success Criteria

1. Exactly one WebGL canvas (`canvas.spine-player-canvas`); no `.bd2-pixi-stage__canvas` in the DOM or source.
2. Stage visuals match the previous two-canvas result in ink/paper themes, reflection stays below the foot over the stage, and character remains on top.
3. `pixiStageEnabled=false` leaves the canvas transparent outside character/reflection and shows the CSS fallback; reduced motion renders a static stage frame without animation; no console or WebGL errors.
4. WebKitGTK 4.1 at 2560×1440, char 003803, 30/30 idle: CPU drops from Phase 1 ~28.5% to ~20–22% with Spine fps unchanged; `tools/fps_check.py` still counts ~30 clears/s at 30fps.
5. `python3 tools/test.py`, `python3 tools/verify.py`, `tools/smoke.py`, `tools/fps_check.py`, and `pnpm type-check` pass; `preview.png` refreshed.

## Boundaries

- Always: preserve stage theme/element/layout semantics, reflection layering, reduced-motion behavior, and single-context resource cleanup; keep the shared context usable after PIXI teardown.
- Ask first: changing stage visuals, reflection FPS/defaults, or adding stage options.
- Never: add a second WebGL canvas back, leak the shared context on player/stage teardown, or add extra Spine canvas clears.

## Out of Scope (Deferred)

- Moving remaining CSS backdrop/filter effects into shaders — implemented by `SPEC-shader-glass.md`.
- Driving the PIXI ticker directly from the Spine frame scheduler (current independent 30fps ticker already meets the Phase 2 target).

# Spec Delta: WebGL FBO Reflection

Status: implemented

## Objective

Remove the per-frame WebGL → 2D `drawImage` copy used for the foot reflection. Render the Spine scene, foot geometry capture, and reflection in one WebGL context with FBOs and a composite shader, so the CPU no longer reads back the WebGL canvas every reflection tick.

## Current Behavior

- `WallpaperStageReflection.vue` mounts a separate 2D canvas (`.bd2-stage-reflection`, z-index 9) and samples `canvas.spine-player-canvas` via `ctx.drawImage` at the selected reflection FPS (15/30/60, default 30).
- The Spine canvas sets `preserveDrawingBuffer: true` so the 2D canvas can copy it after presentation.
- Theme opacity/blur/saturation and the below-foot placement come from CSS transform/filter rules on the overlay canvas.
- Feasibility measurement (WebKitGTK 4.1, 2560×1440, 30/30 idle): the 2D copy adds about 11 CPU points (~29% of WebKit process CPU).

## New Behavior

- `SpinePlayer.prototype.drawFrame` renders the skeleton into a scene FBO in the existing shared WebGL context; the frame is composited to the default framebuffer with a shader that draws the scene and the reflection strip below the foot in one pass.
- Foot geometry is found from a temporary downsampled FBO using `readPixels` once per capture (after resize/retry, max 12 attempts), not every frame.
- Reflection texture refreshes at the selected `reflectionFps` (15/30/60, default 30); the composite pass runs with normal frame rendering.
- Reflection theme parameters mirror the old CSS: ink `opacity .23`, `blur .45px`, `saturate 1`; paper `opacity .065`, `blur 2.6px`, `saturate .4`. The reflection stays below the foot and behind the character pixels; no reflection in reduced-motion mode.
- Remove the 2D reflection component, its CSS, and the extra canvas; set `preserveDrawingBuffer: false` and keep synchronous readback paths (carousel snapshot, screenshot/export) working by rendering before capture.
- Keep the reflected strip capped at 960px sample width and the composition free of extra `gl.clear` calls so the FPS probe still counts one clear per Spine frame.

## Success Criteria

1. `WallpaperStageReflection.vue`, `.bd2-stage-reflection` CSS, and the 2D `drawImage`/`getImageData` reflection path are gone; `canvas.spine-player-canvas` carries `data-bd2-reflection="webgl"`.
2. At 2560×1440, `char=003803`, 30/30 idle on WebKitGTK, process CPU drops from ~44% to ~28% (and tree CPU ~52% to ~37%) with Spine fps unchanged.
3. Visual parity: subtle reflection below the feet, correct ink/paper opacity and blur, no reflection with prefers-reduced-motion.
4. Carousel character swap takes a non-blank snapshot synchronously with `preserveDrawingBuffer: false`; character switch still completes.
5. `python3 tools/test.py`, `python3 tools/verify.py`, `tools/smoke.py`, and `tools/fps_check.py` pass.

## Boundaries

- Always: keep the reflection non-interactive, keep the 960px sample cap and cached foot line, avoid extra WebGL clears, and preserve synchronous capture paths.
- Ask first: merging the PixiJS stage into the same WebGL context, changing reflection FPS options/defaults, or changing stage themes.
- Never: alter character assets, Spine runtime behavior, or unrelated panel controls; leave the old 2D reflection canvas as a fallback.

## Out of Scope (Deferred)

- Single-context merge of the PixiJS stage (~5 CPU points in feasibility tests) — implemented by `SPEC-shared-pixi-stage.md`.
- Moving remaining CSS backdrop/filter effects into shaders — implemented by `SPEC-shader-glass.md`.

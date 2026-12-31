# Spec Delta: Shader Glass Backdrop

Status: implemented

## Objective

Move the remaining CSS `backdrop-filter` blur effects on the wallpaper panel and media HUD into the WebGL composite shader, so the browser does not run a separate CPU/Skia backdrop blur pass while the stage is rendering. Implements the deferred CSS filter item from `SPEC-fbo-reflection.md` and `SPEC-shared-pixi-stage.md`.

## Current Behavior

- `viewer/src/assets/legacy.css` uses `backdrop-filter: blur(18px) saturate(1.12)` on `.wc-panel`, `blur(14px)` on `.wc-panel__header`, and `blur(14px) saturate(1.1)` (plus `blur(10px)` light/paper variants) on `.bd2-now-playing`.
- The panel and HUD are translucent DOM overlays above `canvas.spine-player-canvas`; the browser composites their backdrop blur separately from the WebGL frame.

## New Behavior

- `viewer/src/utils/wallpaperGlass.ts` converts visible DOM element rects into canvas-local CSS-pixel rects and blur steps (`GLASS_PANEL`: radius 18px, blur 18px, saturate 1.12; `GLASS_HUD`: radius 12px, blur 14px, saturate 1.1; blur sample spread 0.75).
- `WallpaperCompositor` factors its final scene/reflection/stage composition into `composePixel` and adds a 9-tap blur + saturation pass with a rounded-rectangle mask for up to two visible glass regions (panel and HUD). Region uniforms are uploaded each frame; absent or zero-size elements disable the region.
- All `backdrop-filter` declarations are removed from `legacy.css`. The sticky panel header drops its blur because it backdrops DOM panel content rather than the WebGL canvas, and its background is already effectively opaque (`.96`).
- Rendering remains in the same single WebGL canvas and clear count; no new DOM layer or dependency is added.

## Success Criteria

1. No `backdrop-filter` remains in `viewer/src`; `wallpaperGlass.ts` and compositor glass uniforms/functions are covered by tests.
2. Panel and HUD still show a rounded glass blur over the stage/character; panel closed uploads disabled regions and adds no visible change.
3. Runtime has no console/WebGL errors, `tools/fps_check.py` still reports expected clear counts, and the existing 42-test suite plus `pnpm type-check` pass.
4. WebKitGTK 4.1 at 2560×1440, char 003803, 30/30: idle CPU stays ~19–20% and panel-open CPU remains within ~1 point of idle (19.6% idle vs 20.0% panel open in the check run).
5. `preview.png` is refreshed with the shader-glass build.

## Boundaries

- Always: keep the glass region clipped to the element's rounded rectangle, preserve the single-canvas clear model, and keep reduced-motion and disabled-stage fallbacks working.
- Ask first: changing panel/HUD opacity or theme colors, adding glass effects to other UI elements, or adding dependencies.
- Never: restore CSS `backdrop-filter`, add a second WebGL canvas, or blur DOM panel content behind the sticky header in the shader.

## Out of Scope (Deferred)

- Moving DOM text/scroll-layer composition into WebGL (not needed; header blur is effectively invisible on its opaque background).
- Explicit GPU performance assertions beyond the existing headless/WebKit checks.

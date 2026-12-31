# Implementation Plan: Phase 1 WebGL FBO Reflection

Source spec: `docs/specs/SPEC-fbo-reflection.md`

## Overview

Replace the separate 2D reflection canvas and per-frame `drawImage` copy with a WebGL compositor that renders the Spine scene to a scene FBO and composites the scene plus a shader reflection strip below the foot into the default framebuffer.

## Architecture Decisions

- Keep one shared Spine WebGL context and wrap `SpinePlayer.prototype.drawFrame`/`dispose` in `wallpaperSpinePlayer.ts` via a per-player `WallpaperCompositor` WeakMap.
- Capture foot geometry from a temporary downsampled FBO via `readPixels` once, then reuse cached `footNorm`/`stripNorm`; refresh a small reflection FBO at `reflectionFps`.
- Preserve theme/CSS semantics in `wallpaperReflection.ts` (`reflectionThemeStyle`, `reflectionGeometry`) and composite below the foot, behind the scene pixels.
- Turn off `preserveDrawingBuffer`; make carousel snapshot render synchronously before `carousel.swap`; leave composite cutscene/export paths direct.

## Task List

### Phase 1: Compositor and integration

- [x] Task 1: Add reflection geometry/theme helpers and bottom-up foot scan in `wallpaperReflection.ts`; cover with behavior tests.
- [x] Task 2: Add `wallpaperCompositor.ts` (scene/reflection/sample FBOs, strip/composite shaders, cadence, theme, reduced motion, context restore) and wrap Spine player `drawFrame`/`dispose`.
- [x] Task 3: Remove `WallpaperStageReflection.vue` and its CSS/mount; set `preserveDrawingBuffer: false`; update verify marker and stage decoration contract tests.

### Checkpoint: Core

- [x] `python3 tools/test.py` 42/42 pass; `pnpm type-check` pass; `make build` and `python3 tools/verify.py` pass.

### Phase 2: Runtime verification

- [x] Browser parity: reflection below feet, ink/paper theme, reduced motion, no console/WebGL errors.
- [x] WebKit A/B 30/30 at 2560×1440: CPU ~44% → ~28%.
- [x] Carousel swap with `preserveDrawingBuffer: false` captures a non-blank snapshot (synchronous redraw before `carousel.swap`).
- [x] `tools/fps_check.py` passes (clear count still one per rendered Spine frame).

### Phase 3: Docs and delivery

- [x] Update README stage-decoration description and capability map.
- [x] Refresh root `preview.png` (2560×1440, dark, char 003803, panel open).
- [x] Final gates and commit.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Reflection band above vs below feet | Visual regression | Match old transform result (below foot), compare screenshots |
| `preserveDrawingBuffer: false` breaks readbacks | Blank carousel/screenshot | Synchronous `drawFrame(false)` before carousel snapshot; export paths already redraw before read |
| Extra `gl.clear` inflates FPS probe | Wrong FPS reports | Reflection passes overwrite without `gl.clear` |
| WebGL1 vs WebGL2 shader syntax | Blank scene/compile errors | Shader dialect switch and real-browser check |


# Implementation Plan: Phase 2 Shared-Context Pixi Stage

Source spec: `docs/specs/SPEC-shared-pixi-stage.md`

## Architecture Decisions

- Register the shared Spine WebGL context through `wallpaperStageLayer.ts`; the stage waits for it, initializes PIXI on a detached canvas with that context, and renders to a `RenderTexture` (`clear: false`) on its existing 30fps schedule.
- Expose the PIXI texture through a provider read by `WallpaperCompositor`; composite stage below reflection below scene in one shader with Y-flipped stage sampling.
- Reset PIXI renderer/geometry state around the shared context and neutralize PIXI's `loseContext` on teardown; keep the CSS stage wrapper as fallback.

## Task List

### Phase 1: Shared context and compositor

- [x] Task 1: Add `wallpaperStageLayer.ts` context registration/frame provider and register the shared Spine context.
- [x] Task 2: Rework `WallpaperPixiStage.vue` to render into a `RenderTexture` with its own ticker and no DOM canvas; release shared resources on unmount.
- [x] Task 3: Extend `WallpaperCompositor` composite shader to sample the PIXI stage texture under reflection/scene.

### Checkpoint: Core

- [x] `python3 tools/test.py` 42/42 pass; `pnpm type-check`, `make build`, `tools/verify.py` pass.

### Phase 2: Runtime verification

- [x] Browser parity: one WebGL canvas, ink stage visuals, reflection below foot, no console/WebGL errors; toggle disabled canvas transparent; reduced motion static.
- [x] WebKit A/B 30/30 at 2560×1440: Phase 1 ~28.5% → Phase 2 ~20–22% CPU.
- [x] `tools/fps_check.py` passes with one clear per Spine frame.

### Phase 3: Docs and delivery

- [x] Delta spec, README/capability map, plan/todo updates.
- [x] Refresh root `preview.png` (2560×1440, dark, char 003803, panel open).
- [x] Final gates and commit.


# Implementation Plan: Phase 3 Shader Glass Backdrop

Source spec: `docs/specs/SPEC-shader-glass.md`

## Overview

Remove the remaining CSS `backdrop-filter` blur passes from the panel and HUD and apply the equivalent rounded glass blur in the WebGL composite shader.

## Architecture Decisions

- Add pure `wallpaperGlass.ts` geometry/step helpers and two fixed glass uniforms (panel and HUD) to the existing composite shader.
- Factor compositing into `composePixel`, then run a 9-tap blur + saturation inside a rounded-rectangle mask only for visible DOM glass regions.
- Drop the sticky header's CSS blur because it sits over DOM content on an effectively opaque background; panel/HUD backgrounds stay unchanged.

## Task List

### Phase 1: Shader glass

- [x] Task 1: Add `wallpaperGlass.ts` rect conversion helpers and unit tests.
- [x] Task 2: Extend composite shader/uniforms with rounded glass regions and DOM region collection.
- [x] Task 3: Remove `backdrop-filter` CSS rules and update stage-decoration contracts.

### Phase 2: Verification

- [x] Browser visual checks: panel glass, HUD glass over character, no console/WebGL errors.
- [x] WebKit 30/30 checks at 2560×1440: idle ~19.6% CPU, panel-open ~20.0% CPU.

### Phase 3: Documentation and delivery

- [x] Delta spec, README, plan/todo updates.
- [x] Refresh `preview.png`, run gates, commit.


# Implementation Plan: WebGL Carousel Transition

Source spec: `docs/specs/SPEC-carousel-webgl.md`

## Architecture Decisions

- Keep a module-level transition state + snapshot target in `wallpaperCarouselLayer.ts` so it survives disposal of the old compositor and creation of the new one on the shared context.
- Snapshot the old scene FBO with a full-strip copy shader before teardown; render old/new character textures as 2D affine slide/scale/fade cards over the static stage in `WallpaperCompositor` (no perspective/rotateY, so proportions stay normal).
- Remove DOM snapshot/WAAPI container transforms; carousel controller keeps random direction, hit lock, FPS boost, hold fallback, reduced-motion gate, and cleanup.

## Task List

- [x] Task 1: Add carousel transition layer and pure slide/scale/fade card timing helpers; rewrite carousel controller and tests.
- [x] Task 2: Add compositor snapshot capture, affine card shader composition, wrapper capture hook, and SpineViewer integration.
- [x] Task 3: Update contracts/docs, verify runtime/visuals, rebuild, refresh `preview.png`, commit.

### Checkpoint

- [x] `tools/test.py`, `tools/verify.py`, `tools/smoke.py`, `tools/fps_check.py`, type-check, targeted lint, browser checks, perf regression check, preview refresh, and commit.


# Implementation Plan: Stable Spine Canvas Host

- Keep the shared Spine canvas in a permanent `data-bd2-spine-host` layer; never let player disposal detach it.
- Update source contracts; verify repeated switches keep the same connected canvas and no console/WebGL errors; refresh preview.

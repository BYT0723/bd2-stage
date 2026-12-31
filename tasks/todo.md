# Todo: Phase 1 WebGL FBO Reflection

- [x] Add `reflectionThemeStyle`, `reflectionGeometry`, bottom-up `findFootRowFromAlpha` and tests
- [x] Implement `WallpaperCompositor` FBO/shader reflection
- [x] Integrate compositor in `wallpaperSpinePlayer.ts` (`drawFrame`, `dispose`)
- [x] Remove `WallpaperStageReflection.vue` and `.bd2-stage-reflection` CSS; `preserveDrawingBuffer: false`
- [x] Fix carousel snapshot with synchronous redraw before `carousel.swap`
- [x] Update `tools/verify.py`, README, `docs/CAPABILITY-MAP.md`, delta spec, plan/todo
- [x] Refresh `preview.png`
- [x] Run final gates and commit


# Todo: Phase 2 Shared-Context Pixi Stage

- [x] Add shared stage context/frame bridge and register Spine context
- [x] Render PIXI stage into `RenderTexture` without a second DOM canvas
- [x] Composite stage under reflection and character in `WallpaperCompositor`
- [x] Update stage/decoration/layer tests and verify single canvas + fallback + reduced motion
- [x] Update docs, refresh `preview.png`, run final gates and commit


# Todo: Phase 3 Shader Glass Backdrop

- [x] Add glass rect helpers and compositor rounded-rect blur shader
- [x] Remove CSS backdrop-filter rules from panel/HUD and update tests
- [x] Verify panel/HUD visuals and WebKit CPU; update docs and preview


# Todo: WebGL Carousel Transition

- [x] Add carousel transition layer + 2D slide/scale/fade card helpers/controller
- [x] Capture old scene FBO and composite affine old/new slide cards in compositor shader
- [x] Update tests/docs, verify browser transition, refresh preview, run gates and commit

# Todo: Stable Spine Canvas Host

- [x] Add permanent `[data-bd2-spine-host]` layer and adopt shared canvas into it
- [x] Update contracts/spec, verify repeated switches keep canvas connected, refresh preview and gates

# Source-Build Migration Tasks

Source spec: `docs/specs/SPEC-source-build.md`
Plan: `docs/plans/plan-source-build.md`

## Task 1: Vendor upstream legacy viewer source and build script

- [x] Vendor `Jelosus2/BD2-L2D-Viewer@b899b92` source/config/lockfile/license into `viewer/` (excluding `src/assets/spines|audios` media).
- [x] Add root build helper that runs Vite/type-check and copies hashed viewer JS/CSS into `assets/` with readable metadata for `index.html`.
- [x] Add `make viewer` target while keeping existing runtime/template unchanged until cutover.
- [x] Verify: clean `pnpm install --frozen-lockfile`, `vue-tsc --build`, `vite build`, helper sync succeeds; `git status` has no generated `node_modules`/`dist` tracked.

- Acceptance: source tree builds without local `.orig`/assets; generated viewer files land in `assets/` with recorded hashes.
- Verify: `cd viewer && pnpm install --frozen-lockfile && pnpm exec vue-tsc --build && pnpm exec vite build`, root helper test.
- Dependencies: None
- Files likely touched: `viewer/**`, `.gitignore`, `Makefile`, `tools/build_viewer.py`
- Estimated scope: L (initial vendor import)

## Task 2: Add source build integration and contract tests

- [x] Add `tests/test_source_build.py` asserting source build output exists/parses, metadata matches files, and no string-patch layer is required by the source path.
- [x] Register new case in `tools/test.py`; document build commands in README/spec references minimally.
- [x] Verify existing `make check` still passes with old runtime active.

- Acceptance: a source build contract test fails if output/metadata are missing or stale, and passes after `make viewer`; existing tests unaffected.
- Verify: `python3 tools/test.py`; `make verify`.
- Dependencies: Task 1
- Files likely touched: `tests/test_source_build.py`, `tools/test.py`, `README.md`
- Estimated scope: S

## Task 3: Port wallpaper prefs, character/name data, and property normalization

- [x] Extend viewer stores/composables for `bd2-wallpaper-prefs` fields: `wallpaperMode`, role scale/offset, volume, logo defaults (off), `nameLang`, `bgOpacity`, `panelOpacity`, theme colors, shadow/foreground fields, background/foreground image/video slots.
- [x] Fold character order/element/name-language data used by `bd2-data.js` into viewer source (or generated tracked data) with compatible names and zh/ja/en selection.
- [x] Implement Wallpaper Engine property normalization/default compatibility for existing `project.json` keys (`background`, `background_dark`, `foreground`, `audioLanguage`, fps/hud/petals/reflection keys as targeted in later tasks).
- [x] Add tests for persisted prefs round-trip, defaults, property values, and name-language lookup.

- Acceptance: legacy `bd2-wallpaper-prefs` and settings keys load/save with same meaning/defaults; 234 character names/elements resolve in all three languages; invalid/missing WE values fall back safely.
- Verify: new source/behavior tests (Node/Python), type-check, build; `python3 tools/test.py`.
- Dependencies: Task 1
- Files likely touched: `viewer/src/stores/*.ts`, `viewer/src/utils/*.ts`, `viewer/src/data/*`, `tests/`
- Estimated scope: M

## Task 4: Port viewer core layers and audio/rendering behavior

- [x] Port local-asset mode, audio element pool with `preload="none"` and reusable listeners, background/foreground image+video rendering, foreground light layer, ground shadow geometry/mask, and resize/update watchers.
- [x] Port rendering/performance behavior: WebGL canvas reuse/context preservation, MSAA/depth disable, camera resize recompute, lazy overlay canvas, offset-percent controls, floating-ball dock/hover geometry.
- [x] Keep temporary DOM hooks needed by currently loaded custom scripts (`__bd2CarouselSwap`, `__bd2CarouselEnter`, `__bd2SpineCanvas`, `.bd2-*` classes) until their migration task removes them.
- [x] Add/port tests for geometry, audio pool/no-preload, layer stack, and property-driven updates.

- Acceptance: source viewer reproduces core wallpaper layers/performance behavior with no bundle string edits; existing `custom/*.js` still works against the source build in a test page/browser.
- Verify: type-check/build, `tests/test_full.py` migrated/expanded cases, `python3 tools/test.py`, browser smoke on source preview.
- Dependencies: Task 3
- Files likely touched: `viewer/src/components/SpineViewer.vue`, `viewer/src/stores/characterStore.ts`, new composables/components, `tests/test_full.py`
- Estimated scope: L

## Task 5: Port gilded controls panel, voice language, and settings UI

- [x] Implement the gilded Wallpaper Engine controls panel/UI in Vue source: background/foreground controls, shadow/light sliders, volume, name language, opacity/theme tokens, collapsible groups, and docked floating-ball behavior.
- [x] Add voice language row (`日本語`/`한국어`) in the panel, keep SettingsModal synced through `settingsStore`, and accept WE `audioLanguage` property with JP default.
- [x] Preserve gilded default colors and responsive/compact panel behavior from `docs/specs/SPEC-gilded-stage-redesign.md` and `docs/specs/SPEC-voice-language.md`.
- [x] Add tests for panel controls/property sync, default values, localStorage persistence, and accessible labels.

- Acceptance: source panel provides all current controls, voice switch updates store/audio immediately and persists, SettingsModal and WE property stay synchronized, gilded defaults match current behavior.
- Verify: source/static tests, type-check/build, browser interaction smoke.
- Dependencies: Task 3, Task 4
- Files likely touched: `viewer/src/components/*` (controls/settings/navbar), `viewer/src/stores/settingsStore.ts`, `viewer/src/assets/main.css`, tests
- Estimated scope: L

## Task 6: Port FPS mode into source

- [x] Move `custom/bd2-fps.js` behavior into source: shared rAF scheduler preserving callbacks, active/idle target selection, 5s input activity, panel-visible boost, `fps`/`fpsIdle` property parsing/default refresh, 30/60/refresh options, idle>active protection, and `__bd2FpsBoost` equivalent used by carousel.
- [x] Add the two panel rows (活动帧率 / 静止帧率) using source UI conventions.
- [x] Port/replace `tests/test_fps_mode.py` assertions to source/build behavior; verify scheduler semantics with fake-time probe if available.

- Acceptance: `fps`/`fpsIdle` property and panel values match `docs/specs/SPEC-fps-mode.md`; default refresh/refresh preserves current behavior; no callbacks are dropped; carousel/input boosts work.
- Verify: `tests/test_fps_mode.py` updated cases, `tools/fps_check.py` where hardware available, type-check/build.
- Dependencies: Task 5
- Files likely touched: `viewer/src/composables/useFpsScheduler.ts` (or equivalent), panel component, `viewer/src/main.ts`, `tests/test_fps_mode.py`
- Estimated scope: M

## Task 7: Migrate favorites, random, timer, and character filters

- [x] Move `custom/bd2-fav-random.js` state/UI into Vue source: independent favorites list with heart toggles, `bd2-wallpaper-favs`/`bd2-wallpaper-favonly` persistence, shuffle bag, random jump/navigation, timer (`bd2-wallpaper-timer`, `bd2-wallpaper-timer-secs`, 5/15/60 min, pause while panel open), pagination PAGE=6, element filter, name-language search/list behavior, panel group persistence (`bd2-wallpaper-groups`), and i18n labels zh/ja/en.
- [x] Preserve character sidebar/list structure expected by current specs while moving behavior off direct `.wc-*` DOM manipulation.
- [x] Update tests to cover favorites/random/timer/filter state and render behavior.

- Acceptance: favorites/random/timer/filter feature parity with existing `SPEC-*` and `tests/test_fav_random.py`; localStorage keys/defaults compatible; no external script required.
- Verify: migrated `tests/test_fav_random.py`, `tools/check_fav_random.py` retirement/replacement plan, type-check/build, browser smoke.
- Dependencies: Task 3, Task 5
- Files likely touched: `viewer/src/components/CharacterSideBar.vue`, new favorite/random/timer store/composables, `viewer/src/stores/characterStore.ts`, tests
- Estimated scope: L

## Task 8: Migrate carousel transition

- [x] Port snapshot-based 3D rotate-out/in transition from `custom/bd2-carousel.js` into source viewer lifecycle/component.
- [x] Preserve random direction, reduced-motion skip, initial-load skip, timeout fallback, cleanup on rapid changes, and FPS boost call.
- [x] Remove temporary carousel DOM hooks from source and update tests to assert source transition behavior/fallback.

- Acceptance: list/random/timer/URL character changes use source transition; failed/slow loads reveal safely; reduced motion disables animation; no leaked snapshots/DOM.
- Verify: migrated `tests/test_carousel.py`, browser smoke; type-check/build.
- Dependencies: Task 4, Task 6
- Files likely touched: carousel component/composable, `viewer/src/components/SpineViewer.vue`, `viewer/src/stores/characterStore.ts`, `tests/test_carousel.py`
- Estimated scope: M

## Task 9: Migrate background theme switching

- [x] Move `custom/bd2-bg-theme.js` system light/dark default background logic into source, including manual selection preservation, video sanitization, WE `background`/`background_dark` live switch, and `prefers-color-scheme` updates.
- [x] Integrate with Task 4 background slot state so no localStorage preload hack is needed.
- [x] Update tests for automatic/manual/video cases and light/dark switching.

- Acceptance: light/dark default backgrounds follow system unless manual background chosen; WE properties override live; video values never leak into `<img>` slot; old localStorage values migrate safely.
- Verify: migrated/expanded background tests, type-check/build, browser theme check.
- Dependencies: Task 3, Task 4
- Files likely touched: background theme util/composable, `viewer/src/stores/characterStore.ts`, background layer component, tests
- Estimated scope: S/M

## Task 10: Migrate media HUD and audio spectrum

- [x] Move `custom/bd2-now-playing.js` and `custom/bd2-audio-spectrum.js` into Vue components/composables: WE media properties/thumbnail listeners, combined compact card (cover/title/artist + spectrum), safe thumbnail data-only handling, own-audio suppression, clock, light/dark paper palette, and hidden non-WE fallback.
- [x] Preserve WE API feature detection and `hud` property default off behavior from `docs/specs/SPEC-combined-media-hud.md`, `docs/specs/SPEC-now-playing.md`, `docs/specs/SPEC-audio-spectrum.md`, HUD specs.
- [x] Port tests to fake WE API/sample behavior and DOM/component assertions.

- Acceptance: combined HUD renders only with host APIs/hud enabled; spectrum stays inside card and hidden when audio API absent; own voice playback is ignored appropriately; clock/light/dark visuals preserved; no fabricated metadata.
- Verify: migrated `tests/test_now_playing.py`, `tests/test_audio_spectrum.py`, type-check/build, smoke with fake WE host if supported.
- Dependencies: Task 5
- Files likely touched: HUD/spectrum components/composables, `viewer/src/stores/settingsStore.ts`, `viewer/src/assets/main.css`, tests
- Estimated scope: M

## Task 11: Migrate stage decoration (petals and live reflection)

- [x] Move `custom/bd2-stage-decoration.js` into Vue source: opt-in petals per element (16 particles, default off, reduced-motion off), live lower-leg reflection canvas anchored to detected foot line, 15/30/60 reflectionFps property, resize/entry recalculation, light/dark treatment, and safe cleanup/fallback.
- [x] Preserve stack order and non-interactive behavior; ensure decoration does not block character hit layer or panel.
- [x] Update tests to source/build behavior for petals/reflection/reduced motion and property dispatch.

- Acceptance: petals absent by default and off with reduced motion; `petals=on` shows sparse element-matched petals; reflection strip anchored/aligned and redraws at configured fps default 30; no floor rings; existing layers/interactions unchanged.
- Verify: migrated `tests/test_stage_decoration.py`, type-check/build, browser screenshots/smoke.
- Dependencies: Task 4, Task 5
- Files likely touched: stage decoration component/composable(s), `viewer/src/App.vue`/viewer layer component, CSS, tests
- Estimated scope: M/L

## Task 12: Cut over index template and stamp/verify tooling

- [x] Update `templates/index.html` to reference source-built hashed viewer JS/CSS and remove all `custom/*.js`/`bd2-data.js` script tags.
- [x] Update `tools/build_viewer.py`/`tools/stamp.py` to emit hashed viewer artifacts and stamp `index.html`; update `Makefile` (`viewer`/`build`/`all`) and `.gitignore` for new generated files.
- [x] Update `tools/verify.py` to remove `.orig`/bundle-patch marker checks and validate source build artifacts, references, syntax, manifest, and stamped versions.
- [x] Verify old runtime still in worktree? Cutover commit switches to source build; run verify + smoke.

- Acceptance: `make build` produces final runtime from source; `index.html` has no external custom script tags; `make verify` validates new outputs; old `patch.py` not called.
- Verify: `make build && make verify`, `python3 tools/test.py`, `make smoke`.
- Dependencies: Tasks 1-11
- Files likely touched: `templates/index.html`, `tools/build_viewer.py`, `tools/stamp.py`, `tools/verify.py`, `Makefile`, `.gitignore`, `index.html`
- Estimated scope: M

## Task 13: Remove legacy patch/custom runtime and update docs/tests

- [x] Remove/retire `tools/patch.py`, `assets/index-*.js.orig` dependency, `custom/*.js` runtime files and their copied `assets/bd2-*.js` outputs once parity is confirmed; remove obsolete `bd2-data.js` if source owns data.
- [x] Replace `tools/check_fav_random.py` and legacy marker tests with source/build/browser behavior tests; update `tools/test.py` CASES and all 9 subject test files so no test is skipped/weakened.
- [x] Update README, tooling help, Makefile descriptions, and migration notes to describe source build and new commands; keep old specs/plans intact.

- Acceptance: repo has no active custom script loading/patch path; test suite still covers every migrated feature and passes; docs command examples match Makefile.
- Verify: `rg` for `patch.py|custom/|bd2-data.js|index-Dsqno3tX` shows only intentional historical docs/tests; `make check`, `make verify`, `type-check/build`.
- Dependencies: Task 12
- Files likely touched: `tools/patch.py` (delete), `custom/` (delete), `tools/verify.py`, `tools/test.py`, `tools/check_fav_random.py`, `README.md`, `tests/*`, `.gitignore`
- Estimated scope: M/L

## Task 14: Full source-build verification and regression pass

- [x] Run clean-install source build, all static checks, all tests, verify, and headless browser smoke; run targeted browser checks for core/WE mocked flows and screenshots at representative viewport sizes/light-dark modes.
- [x] Check generated `index.html` references, no console errors, no missing assets, no leftover old bundle/custom hook dependency; run `git diff --stat` and `git status`.
- [x] Fix regressions in small increments and record final verification evidence in task/commit notes.

- Acceptance: all gates pass from a clean worktree with only documented changes; no regressions in existing specs; no unrelated files.
- Verify: `make build && make verify && make check && make smoke`; browser checks; `git diff --stat`.
- Dependencies: Task 13
- Files likely touched: final verification notes / minimal fixes as needed
- Estimated scope: M

## Checkpoints

- **After Tasks 1-2:** source builds and contract test passes; old runtime untouched.
- **After Tasks 3-6:** dev-only browser integration smoke passes with source viewer; core tests and build green.
- **After Tasks 7-11:** source viewer matches migrated feature set; dev-only browser smoke passes.
- **After Tasks 12-14:** final cutover, cleanup, and full verification complete.

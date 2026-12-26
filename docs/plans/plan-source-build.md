# Implementation Plan: Source-Built Viewer Migration

Source spec: `docs/specs/SPEC-source-build.md`

## Overview

Vendor the upstream legacy viewer (`Jelosus2/BD2-L2D-Viewer@b899b92`) under
`viewer/`, build it from source with Vite, port the existing Wallpaper Engine bundle
patches and local fork preferences into source, and migrate all seven `custom/*.js`
features into Vue source. Keep the current runtime working until the source build
reaches feature parity, then cut over `index.html`, retire bundle string patching and
external runtime scripts, and move tests to behavior/source contracts.

## Architecture Decisions

- **Keep the working baseline until cutover.** Build the new source viewer in
  parallel and leave the existing patched bundle + custom scripts as the shipped
  baseline until the cutover task. Each increment must keep `make check` and
  `make smoke` green.
- **Vendor once, adapt directly.** Commit upstream `viewer/` source, lockfile,
  Vite/Vue configs, and MIT license at `b899b92`. Implement Wallpaper Engine
  behavior in TypeScript/Vue, not via build-time string replacement.
- **One runtime state owner.** Extend Pinia stores/composables for wallpaper prefs,
  audio language, background/foreground layers, shadow/light settings, fps targets,
  favorites/random/timer, panel groups, HUD/spectrum, decoration, and carousel state.
  Preserve existing localStorage keys and `project.json` property names/defaults.
- **Compatibility during migration.** Keep old DOM classes/localStorage keys where
  needed while external scripts are still loaded; remove hook-only constants once
  their feature lives in source.
- **Build outputs.** `viewer/` builds to its own `dist/`; a root build script copies
  emitted JS/CSS into `assets/` with content-hashed filenames and writes/updates
  stamped metadata for `templates/index.html`. No `.orig`, no `patch.py`, no
  external custom script tags in the final template.
- **Data ownership.** Fold character order/element/translated names currently exposed
  via `bd2-data.js` into viewer source or generated tracked data so the final runtime
  does not depend on external `custom/*.js` or `bd2-data.js`.
- **Tests follow behavior.** Existing per-subject test files remain the test homes;
  replace minified-bundle/static-script marker assertions with source/build and
  browser behavior checks while keeping every feature covered.
- **Separate plan files.** Keep existing `docs/plans/plan.md` and `docs/plans/todo.md`
  untouched (different spotlight work); this migration uses
  `docs/plans/plan-source-build.md` and `docs/plans/todo-source-build.md`.

## Task List

### Phase 1: Source Build Foundation
- [x] Task 1: Vendor upstream legacy viewer source and build script
- [x] Task 2: Add source build integration and contract tests

### Checkpoint: Source Build
- [x] `viewer/` type-checks and builds from a clean install
- [x] `make viewer` emits usable hashed JS/CSS and metadata
- [x] Existing runtime and tests remain green

### Phase 2: Core Wallpaper Parity
- [x] Task 3: Port wallpaper prefs, character/name data, and property normalization
- [x] Task 4: Port viewer core layers and audio/rendering behavior
- [x] Task 5: Port gilded controls panel, voice language, and settings UI
- [x] Task 6: Port FPS mode into source

### Checkpoint: Core Parity
- [x] Source viewer matches current core features and WE properties
- [x] Source/static tests and new browser checks pass

### Phase 3: Migrate Custom Features
- [x] Task 7: Migrate favorites, random, timer, and character filters
- [x] Task 8: Migrate carousel transition
- [x] Task 9: Migrate background theme switching
- [x] Task 10: Migrate media HUD and audio spectrum
- [x] Task 11: Migrate stage decoration (petals and live reflection)

### Checkpoint: Feature Parity
- [x] All seven custom scripts have source equivalents
- [x] LocalStorage compatibility and reduced-motion/API fallbacks covered
- [x] Full browser smoke passes with source viewer

### Phase 4: Cutover and Cleanup
- [x] Task 12: Cut over index template and stamp/verify tooling
- [x] Task 13: Remove legacy patch/custom runtime and update docs/tests
- [x] Task 14: Full source-build verification and regression pass

### Checkpoint: Complete
- [x] `make build`, `make verify`, `make check`, `make smoke` pass from clean worktree
- [x] No `.orig`, `patch.py`, or `custom/*.js` runtime dependency remains
- [x] `git diff --stat` contains only migration files/artifacts allowed by spec

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Local fork behavior in `.orig` is not in upstream source | High | Port field-by-field from patch/custom contracts and browser-compare before cutover; keep old runtime as fallback until Task 12 |
| Large Vue component (`SpineViewer.vue`) becomes harder to change | Med | Move each migrated feature into focused composable/store/component; keep changes vertical and test each slice |
| Existing tests assert minified strings | High | Replace with source/build and browser behavior assertions per subject; never delete a feature's coverage without replacement |
| Wallpaper Engine APIs unavailable in normal browser | Med | Feature-detect APIs, keep fallbacks, cover via fake-host/browser harness and smoke |
| Source build output naming breaks asset paths | Med | Centralize build/emit metadata in one script; verify every `index.html` reference exists |
| Disk/tmp pressure during pnpm installs/builds | Low/Med | Keep browser/build artifacts small, avoid copying media, clean temporary build caches |

## Open Questions

None; user approved migrating all custom scripts and allowing content-hashed local
viewer output filenames.

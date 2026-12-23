# Spec: Source-Built Viewer Migration — V1

## Objective

Stop maintaining the prebuilt minified viewer bundle with `tools/patch.py` string
replacement. Vendor the upstream legacy viewer source, build it locally from source,
and move current bundle-patch behavior into source-level code.

The wallpaper should keep all existing features and Wallpaper Engine properties after
switching to the source-built viewer. Editing viewer behavior should happen in
TypeScript/Vue source instead of minified bundle fingerprints.

Success means a clean worktree can build the viewer from tracked source and pass the
existing verification, unit, and headless smoke gates without an `.orig` bundle or
`tools/patch.py`.

## Assumptions

1. Vendor upstream `Jelosus2/BD2-L2D-Viewer` at legacy commit
   `b899b92` (`src/`, lockfile, Vite/Vue config, license) under `viewer/`.
2. The source build emits deterministic local artifacts referenced by
   `templates/index.html`; generated JS/CSS stay gitignored like the old bundle.
3. Migrate all `custom/*.js` behavior (favorites/random/timer, carousel, FPS mode,
   background theme, media HUD/audio spectrum, stage decoration) into Vue source.
   The final build must not load external custom runtime scripts.
4. Local bundle fork behavior missing from upstream `b899b92` must still work:
   `bd2-wallpaper-prefs` persistence, `wallpaperMode`, role scale/offset, volume,
   logo state, `nameLang`, background/panel opacity, and UI theme colors.
5. Existing Wallpaper Engine property names/defaults in `project.json` stay compatible.
6. Node/pnpm are available locally; build dependencies are pinned in `viewer/pnpm-lock.yaml`.

## Tech Stack

- Viewer: Vue 3.5, Pinia 3, TypeScript 5.8, Vite 8.1.2, Tailwind CSS 4.1,
  `@esotericsoftware/spine-player` 4.1.55, `mediabunny` 1.56.1, `jszip` 3.10.
- Tooling: Python 3 (asset mirror/manifest/stamp/verify/tests), Make, shell scripts.
- Runtime verification: existing headless Chromium smoke script.

## Commands

```sh
# Install pinned viewer dependencies
cd viewer && pnpm install --frozen-lockfile

# Type-check and build viewer only
cd viewer && pnpm exec vue-tsc --build && pnpm exec vite build

# Repository build: build viewer, sync generated JS/CSS into assets/, stamp index.html
make build

# Existing asset / gate commands
make verify
make check
make smoke
```

`make build` replaces bundle patching as the generation step. `make all` will run
`sync build verify check smoke`. The old `make patch` / `tools/patch.py` mechanism is
retired in this version.

## Project Structure

```text
viewer/                       Upstream viewer source vendored at b899b92 (tracked)
  src/                        Vue app, components, stores, utils, migrated features (tracked)
  src/assets/spines|audios    Not vendored into git; supplied by assets mirror bootstrap
  package.json, pnpm-lock.yaml, pnpm-workspace.yaml, vite.config.ts, tsconfig*.json
  LICENSE                     Upstream MIT license
assets/                       Generated viewer JS/CSS, mirrored Spine/audio data, bd2-data.js
templates/index.html          Stamp template for final index.html (no external custom scripts)
```

## Code Style

TypeScript, Vue SFC `<script setup lang="ts">`, explicit state types, and direct
implementation in the owning store/component. Example:

```ts
type WallpaperPrefs = {
  wallpaperMode: boolean
  roleScale: number
  roleOffsetX: number
  roleOffsetY: number
  volume: number
  nameLang: 'zh' | 'ja' | 'en'
}

export const useCharacterStore = defineStore('characterStore', {
  state: () => createInitialState(),
  actions: {
    setAudioLanguage(language: AudioLanguage) {
      this.audioLanguage = language
    },
  },
})
```

Keep feature behavior in observable state/DOM/interactions. Do not reintroduce
minified identifier edits or build-time string replacement layers.

## Testing Strategy

- TypeScript/Vue source is checked by `pnpm exec vue-tsc --build`; production build is
  checked by `pnpm exec vite build`.
- Python tests in `tests/` move from exact minified patch-marker assertions to
  source/build contracts plus observable behavior checks where practical.
- Migrated custom features keep coverage for their existing specs/tests: favorites and
  random/timer, carousel transition, FPS scheduler/properties, background theme,
  media HUD and audio spectrum, stage decoration, and collapsible panel groups.
- `tools/verify.py` checks generated viewer JS/CSS presence, syntax, stamped
  `index.html` references, manifest integrity, and required source-built features.
- Existing static tests and `make check` must pass with no skipped or deleted coverage.
- `make smoke` must load the wallpaper in headless Chromium with no uncaught errors.
- Browser/runtime checks verify current core flows: character load, audio pool,
  background/foreground video, shadow/light settings, voice language panel/property,
  favorite/random/timer UI, carousel transition, FPS controls, media HUD/spectrum,
  and stage decoration.

## Boundaries

- Always: preserve current user-visible behavior and property compatibility; keep
  upstream license/attribution; run type-check, build, `make verify`, `make check`,
  and smoke before completing an increment; commit in the isolated worktree/branch.
- Ask first: adding dependencies beyond the pinned upstream lockfile, changing
  `project.json` property names/defaults, changing `custom/*.js` delivery format, or
  including custom-script migration in V1.
- Never: edit `assets/spines`/`assets/audios` inputs or run `make sync`; commit secrets,
  `node_modules`, generated bundle/CSS, or mirrored media; delete old specs/plans;
  weaken tests or skip verification gates.

## Success Criteria

1. `viewer/` contains tracked, licensed upstream legacy source and lockfile; a clean
   worktree can type-check and build it with pnpm.
2. `make build` produces the viewer JS/CSS in `assets/`, updates `index.html` references
   and version stamps, and requires no `.orig` file or `tools/patch.py` execution.
3. Every existing bundle-patch feature is implemented in source with equivalent
   behavior, including local-asset mode, logo default off, audio element pool with
   `preload="none"`, background/foreground image+video slots, foreground light,
   ground shadow and sliders, voice panel + WE `audioLanguage` property, carousel
   hooks, WebGL canvas/context reuse, rendering performance switches, camera resize,
   lazy overlay canvas, offset percent controls, and floating-ball widths.
4. Local wallpaper prefs and UI/name language behavior from the old fork remain
   compatible under the `bd2-wallpaper-prefs` key.
5. All current custom script features are implemented in Vue source with equivalent
   behavior, and the final `index.html` loads no `custom/*.js` runtime scripts.
6. `project.json` property names/defaults remain compatible; no new visual feature is
   added as part of this migration, and `custom/*.js` files are removed once their
   behavior lives in source.
7. `make verify`, `make check`, and `make smoke` pass; no test is disabled or weakened
   to hide a regression, and no build/verify path depends on minified bundle strings.

## Out of Scope (Deferred)

- Upgrading to upstream's post-rewrite viewer or Spine 4.2: incompatible asset layout
  and unrelated visual redesign.
- New wallpaper features, property renames, asset sync changes, or visual regressions.
- New UI redesign; preserve current gilded-stage look and behavior.

## Open Questions

None; scope includes all custom script migrations and generated viewer asset names may
use content-hashed local files referenced by `index.html`.

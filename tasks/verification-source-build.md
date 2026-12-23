# Source-Build Migration Verification

Date: 2026-12-24
Worktree: `~/Workspace/Worktrees/bd2-stage-feat-source-build` (branch `feat/source-build`)

## Gates run

- `cd viewer && pnpm install --frozen-lockfile` — lockfile install clean
- `make build` — `vue-tsc --build`, Vite 8 production build, copied hashed viewer assets into `assets/`, stamped `index.html`
- `make verify` — manifest/atlas checks, viewer build metadata/hash/syntax/markers, index references and legacy-script rejection
- `make check` — 37/37 tests passed
- `make smoke` — headless Chromium (SwiftShader WebGL) loaded the built wallpaper; no uncaught exceptions; `.wallpaper-root` and `.wc-btn` mounted

## Browser regression (Playwright + Chromium)

Script used: `/tmp/opencode/verify_source.py` (temporary, not committed).
Screenshots saved to `/tmp/opencode/source-shots/`:

- `stage-1280-dark.png` / `panel-1280-dark.png`
- `stage-1280-light.png`
- `stage-1920-dark.png` / `stage-1920-dark-panel.png`

Verified at 1280×720 dark/light and 1920×1080 dark with a fake Wallpaper Engine host:

- source-built viewer loads default character, WebGL canvas and foot-anchored reflection
- WE properties update theme CSS vars, background/foreground media, shadow, FPS, reflectionFps, `petals=on` (16 element petals), `hud=on`, and `audioLanguage=KR`
- media/thumbnail listeners render title, artist/album, data-only cover and derived palette; clock shows local time; audio listener draws compact spectrum inside the media card
- gilded panel renders character picker, 7 element/favorite buttons, 6-item pagination, group toggles, voice/FPS controls; favorite toggle persists `bd2-wallpaper-favs`; random pick changes character and reports `window.__bd2fav.lastJump`; timer toggles and cycles 5/15/60 min storage
- light scheme defaults to parchment with `bd2-paper-theme`; dark defaults to starlit vault with ink theme
- no page errors or console errors in tested flows

## Notes / limits

- Real Wallpaper Engine/xwallpaper host APIs and real-GPU frame-rate probe were not available in this environment; browser verification used fake WE callbacks and Chromium SwiftShader. `make fpscheck` is GPU-dependent and intentionally skips software rendering.
- Chrome DevTools MCP was unavailable in this session; Playwright/Chromium was used as the runtime fallback.
- `assets/viewer-build.json` and hashed viewer assets are generated/ignored; run `make build` after checking out or merging into a base worktree to regenerate the runtime files referenced by tracked `index.html`.
- Legacy grep matches remain only as intentional guards/history in `tools/verify.py`, tests, old specs/plans, and `tasks/bundle-reference.js.txt` (asset mirror source map). No runtime path loads old scripts or calls `patch.py`.

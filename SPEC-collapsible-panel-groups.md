# Spec: Collapsible panel groups — V2

Status: implemented

## Objective
Keep picking a character as the fast path in the stage settings panel. The picker lists 6 characters per page and the advanced sliders below it make the panel ~1574px tall, so collapse the non-picker settings into three remembered groups.

## Scope (V2)
1. **Collapsible groups** — `舞台`, `声音与帧率`, `面板` become native toggle buttons with `aria-expanded` and `aria-controls`; collapsed by default, state persisted in `localStorage` (`bd2-wallpaper-groups`). The picker row stays above the groups.
2. **Compact small heights** — `@media(max-height:800px)` trims spacing and controls so the collapsed panel fits 768px- and 720px-tall desktops without scrolling.
3. **Pointer-first** — toggles work with a single click in Wallpaper Engine (no keyboard input required); native buttons keep keyboard support for desktop browsers.
4. **Preserve V1** — existing panel decoration, accessibility labels, contrast tokens, and tested string fingerprints remain intact.

## Out of scope (deferred)
- Character search: Wallpaper Engine web wallpapers cannot receive keyboard text input.
- Bundle-level 8–10/page pagination rewrite, avatar grid, scene presets, 44px touch targets, real Windows WE verification.

## Commands
- Build: `python3 tools/patch.py` (runs stamp)
- Verify: `python3 tools/verify.py`
- Test: `make check`

## Success criteria
- Panel opens collapsed with three labeled toggles; clicking expands/collapses each group; state survives reload.
- Picker stays visible above groups and native pagination/filtering/hearts keep working.
- No text-search input ships (WE web wallpapers have no keyboard input).
- `make check` passes; Chromium views at 1280/1366/1920 are clean with no console errors.

## Boundaries
- Never add remote requests or dependencies.
- Keep `tools/check_fav_random.py` and existing `test_gilded_panel_contract` literals intact.
- Do not run `make sync` in the worktree; don't commit asset binaries.

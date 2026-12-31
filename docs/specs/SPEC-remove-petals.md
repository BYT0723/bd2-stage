# Spec Delta: Remove Stage Petals

Status: implemented

## Objective

Remove the DOM petals overlay (`.bd2-stage-petals`) and its Wallpaper Engine `petals` property. The PixiJS programmatic stage already provides element-driven particles, so the extra full-screen `mix-blend-mode` overlay is redundant.

## Current Behavior

- `WallpaperPetals.vue` mounts 16 CSS-animated `.bd2-stage-petal` nodes when `petalsEnabled` is on.
- `petalsEnabled` is persisted in wallpaper prefs, mapped from the `petals` WE property, and exposed as property index 13 in `project.json`.
- `legacy.css` carries petal keyframes, blend/theme overrides, and reduced-motion hiding.

## New Behavior

- Do not mount or style `.bd2-stage-petals` / `.bd2-stage-petal`; remove the component, CSS, prefs field, WE property handling, and `project.json` entry.
- Keep the PixiJS stage particles (including its element palette and `petal` embroidery palette entries) and the foot-anchored reflection unchanged.
- Older saved prefs or WE property payloads containing `petals` / `petalsEnabled` are ignored without errors.

## Success Criteria

1. No `WallpaperPetals` import, component, CSS selector, prefs field, or `petals` WE property remains.
2. Existing reflection, PixiJS stage particles, reduced-motion behavior, and other properties work as before.
3. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: keep the reflection layer non-interactive and `aria-hidden`; keep legacy prefs loading tolerant of removed keys.
- Ask first: removing PixiJS stage particles or changing stage themes.
- Never: alter character assets, Spine behavior, or unrelated panel controls.

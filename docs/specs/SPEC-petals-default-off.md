# Spec Delta: Petals Default Off + Property Toggle

Status: implemented

## Objective

Petals currently mount unconditionally whenever motion is allowed. They cost a full-screen `mix-blend-mode: screen` layer plus 9 animated elements (measured ~0.09 CPU core at 2560×1440), so they should be off by default and opt-in through a Wallpaper Engine property.

## Current Behavior

- `custom/bd2-stage-decoration.js` mounts `.bd2-stage-petals` on load in every host (except reduced motion).
- No Wallpaper Engine property controls petals; `project.json` exposes `fps`, `fpsIdle`, and `hud` only.

## New Behavior

- Add a `petals` combo property to `project.json` (`off` / `on`, default `off`, index 23, order 123), matching the existing `hud` combo shape.
- Default DOM state: no `.bd2-stage-petals` layer is created; no petal animation runs.
- Chain `wallpaperPropertyListener.applyUserProperties` (the FPS and HUD handlers already chain, so previous handlers must still run) and react per event:
  - `on` → mount petals with the existing 9-petal layout, unless reduced motion is set.
  - `off` → remove the petals layer immediately.
- Reduced motion always wins: property `on` + `prefers-reduced-motion: reduce` → no petals.
- The reflection is unchanged: geometry, foot anchor, and 15fps live redraw stay as they are.
- The choice is not persisted by the custom script; Wallpaper Engine remains the source of truth.

## Success Criteria

1. Fresh load with no property event mounts zero petals (browser and Wallpaper Engine alike).
2. `{petals:{value:'on'}}` mounts the petals layer with 9 petals; `{petals:{value:'off'}}` removes it.
3. Property handling chains the previous `applyUserProperties` handlers (FPS and HUD still react).
4. Reduced-motion mode stays petal-free even when the property is `on`.
5. Reflection still mounts, keeps its foot-line geometry, and redraws at 15fps.
6. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: keep petals `pointer-events:none`; treat Wallpaper Engine APIs as optional; mount petals only after an explicit `on` property.
- Ask first: separate petal density/opacity properties, or persisting the toggle outside Wallpaper Engine.
- Never: remove or re-anchor the reflection, change character layering, block interaction, or patch the viewer bundle.

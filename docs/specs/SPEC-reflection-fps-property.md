# Spec Delta: Reflection FPS Property

Status: implemented

## Objective

Make the live reflection's redraw rate user-selectable (`15` / `30` / `60`) instead of pinned at 15, with `30` as the default so the reflection is smoother out of the box while users on weaker hardware can drop back to 15.

## Current Behavior

- `custom/bd2-stage-decoration.js` has a fixed `REFLECTION_LIVE_FPS = 15` (see `docs/specs/SPEC-reflection-fps-15.md`).
- No Wallpaper Engine property controls the reflection rate; `project.json` exposes `fps`, `fpsIdle`, `hud`, and `petals`.

## New Behavior

- Add a `reflectionFps` combo to `project.json`: options `15` / `30` / `60`, value `"30"`, index 24, order 124, label 倒影帧率 (Reflection FPS).
- Chain `wallpaperPropertyListener.applyUserProperties` (the FPS, HUD, and petals handlers already chain) and react to `reflectionFps` changes.
- Parse the property value as `15` / `30` / `60`; any other or missing value falls back to `30`.
- Derive the live interval from the selected rate and reset the cadence anchor on change, so a new rate applies on the next tick without remounting the reflection or re-measuring the foot line.
- `60` is capped by the display refresh rate. Use a ~1ms tolerance in the due-time comparison so a nominal 60 does not collapse to every-other-frame on 16.7ms displays.
- Default at boot is 30 even before any property event arrives.
- Reflection geometry, foot-line anchor, 960px backing cap, opacity, and strip height stay unchanged; the character `fps` / `fpsIdle` properties are untouched.

## Success Criteria

1. Fresh load redraws the reflection ~30 times per second (28–32 copies in a simulated second of 16.7ms frames).
2. `{reflectionFps:{value:'15'}}` → 14–16 copies/s; `{reflectionFps:{value:'60'}}` → 56–63 copies/s.
3. Invalid values (e.g. `42`, empty) fall back to 30; the previous `applyUserProperties` handler still runs.
4. Reduced-motion mode still mounts no reflection and schedules no live loop; no per-frame `getImageData`; one rAF callback pending.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: keep one rAF callback pending; reuse the cached foot line; cap the backing width at 960px; accept only the three advertised rates.
- Ask first: rates above 60, a "follow refresh rate" option, or coupling the reflection to the character FPS property.
- Never: read alpha every frame, change reflection opacity or strip height, remount the reflection on a rate change, or patch the viewer bundle.

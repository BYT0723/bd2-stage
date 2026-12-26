# Spec Delta: Media HUD Default Off

Status: implemented

## Objective

The media/spectrum card and the local clock should not appear unless the user explicitly enables them. They currently appear as soon as media metadata is available, adding unwanted overlays to the stage.

## Current Behavior

- `custom/bd2-now-playing.js` creates the media card and clock and shows them immediately.
- No Wallpaper Engine property controls their visibility.

## New Behavior

- Media card and clock are hidden by default in every host, including browsers and Wallpaper Engine.
- Add a `hud` combo property to `project.json` with `off` / `on`, default `off`.
- Listen for `wallpaperPropertyListener.applyUserProperties` and chain any existing handler (the FPS controller already installs one).
- When enabled: show the clock; show the media card only if real media metadata exists. The spectrum stays inside the card.
- When disabled: hide both card and clock immediately.
- The HUD property is not persisted by the custom script; Wallpaper Engine remains the source of truth.

## Success Criteria

1. Default DOM state has media card and clock `display:none`.
2. A `{hud:{value:'on'}}` property event shows both; `{hud:{value:'off'}}` hides both.
3. Existing FPS/property listeners still run (chained).
4. Missing media APIs still hide the card; the clock remains mounted but hidden.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Boundaries

- Always: keep the card non-interactive; use `textContent` for host strings; keep Wallpaper Engine APIs optional.
- Ask first: separate toggles for card and clock, or persisting the choice outside Wallpaper Engine.
- Never: show fabricated media; require a network request; patch the viewer bundle for this switch.

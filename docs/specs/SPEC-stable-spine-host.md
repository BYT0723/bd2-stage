# Spec Delta: Stable Spine Canvas Host

Status: implemented

## Objective

Remove intermittent full-screen flashes during character switches in the single-canvas renderer by keeping the shared Spine WebGL canvas attached for the entire page lifetime.

## Current Behavior

- Each SpinePlayer creates its canvas inside the disposable `.spine-player` DOM. Switching characters disposes the old player (detaching the shared canvas and its DOM), then the new player reattaches it. With the stage now rendered inside that canvas, any compositor frame during that detach/reattach can flash the whole wallpaper.

## New Behavior

- `SpineViewer.vue` provides a permanent `[data-bd2-spine-host]` layer above the Pixi stage and below the overlay/hit layers.
- `wallpaperSpinePlayer.ts` adopts the first canvas as `window.__bd2SpineCanvas`, moves it into that host, removes the generated per-player canvas, and reuses the hosted canvas for every player. Disposing a player removes only the player DOM; the guarded width/height shadow remains.
- Canvas dimensions, hit layer, carousel snapshot/transition, and pointer routing remain unchanged.

## Success Criteria

1. Across repeated character switches, `canvas.spine-player-canvas` is the same node, stays connected, and always has `[data-bd2-spine-host]` as its parent; no blank/low-variance frames during transitions.
2. Stage/character/carousel render and click routing still work; no console or WebGL errors.
3. Tests, build, verify, smoke, FPS probe, type-check, and targeted lint pass; `preview.png` refreshed.

## Boundaries

- Always: keep the canvas in the stable host, preserve the backing store across dispose, and avoid extra clears.
- Ask first: changing Spine layer stacking or canvas interaction behavior.
- Never: put the shared canvas back inside the disposable player DOM.

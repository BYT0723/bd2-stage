# Spec Delta: Combined Media and Spectrum HUD

Status: implemented

## Objective

Make the current-playing metadata and audio spectrum read as one compact widget. The current full-width spectrum is visually disconnected from its album art and track details; the user wants the two controls integrated.

## Current Behavior

- `custom/bd2-now-playing.js` renders a left-side card with cover, title, and artist.
- `custom/bd2-audio-spectrum.js` renders a separate canvas across the full stage width.
- Both use Wallpaper Engine callbacks, but the spectrum remains visible independently of the media card.

## New Behavior

- Render one left-side widget, at most 320px wide (bounded by viewport width), with album art and track details on the first row and a compact pink spectrum directly beneath them.
- Do not render a separate "Now Playing" label; title and artist identify the widget.
- Read album art from `event.thumbnail` on the web media thumbnail listener. The web API supplies a Base64 PNG (data URI or bare Base64); do not require `hasThumbnail`, which belongs to the SceneScript event shape.
- Place the spectrum canvas only inside a `.bd2-audio-spectrum-slot` owned by the media card. Remove the full-stage spectrum layer.
- Load the media-card script before the spectrum script so the mount point exists when the audio listener is registered.
- Keep the clock at the right side and leave stage petals and reflection unchanged.
- If the Wallpaper Engine audio API is absent, hide the spectrum row. If media metadata is absent, preserve existing fallback behavior and do not show fabricated track information.
- On non-Wallpaper Engine hosts, keep the local clock and stage decoration; hide media and spectrum widgets.

## Tech Stack

- Existing vanilla classic scripts, DOM, and Canvas 2D; no new dependencies.
- Keep Wallpaper Engine APIs unchanged:
  - https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/visualizer.md
  - https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/media.md

## Commands

```sh
python3 tools/stamp.py
python3 tools/test.py
python3 tools/verify.py
python3 tools/smoke.py
```

## Project Structure

```text
custom/bd2-now-playing.js      → owns the unified card and spectrum mount point
custom/bd2-audio-spectrum.js   → draws only inside `.bd2-audio-spectrum-slot`
templates/index.html           → loads the media card before the spectrum
tests/test_now_playing.py      → card layout and mount-point assertions
tests/test_audio_spectrum.py   → compact canvas and host-fallback assertions
```

## Code Style

Keep the existing IIFE/classic-script pattern. Treat `.bd2-audio-spectrum-slot` as the narrow internal interface: the media module creates it; the spectrum module feature-detects it and does not append a page-wide canvas.

```js
var slot = document.querySelector('.bd2-audio-spectrum-slot');
if (!slot || typeof window.wallpaperRegisterAudioListener !== 'function') return;
```

## Testing Strategy

- Update Node fake-DOM tests to assert the canvas is a child of the media card slot, not the stage wrapper.
- Cover missing APIs, absent media metadata, duplicate script evaluation, malformed samples, and responsive canvas sizing.
- Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- Inspect light/dark screenshots at 1280×720 and 1920×1080; visually confirm the frequency bars fit within the card.

## Boundaries

- Always: keep media text safe via `textContent`; keep album art data-only; keep the clock separate; preserve Wallpaper Engine API behavior and non-WE fallback.
- Ask first: changing the card's screen corner, adding user-configurable width/color/sensitivity, or changing the stage decoration.
- Never: render a spectrum canvas wider than its card, add a new dependency, patch the upstream viewer bundle, or capture desktop audio outside Wallpaper Engine.

## Success Criteria

1. The media card contains the audio spectrum row; there is no full-width spectrum layer.
2. The spectrum width follows the card mount point on resize and never extends beyond it.
3. Audio and media APIs continue to drive their existing data; missing APIs or metadata degrade without errors or fabricated content.
4. The clock, character, stage decoration, hit testing, and settings remain unchanged.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Out of Scope (Deferred)

- Playback controls, progress bars, or custom user settings.
- A spectrum outside the media card when the media metadata API is unavailable.
- Any full-width stage visualization.

## Open Questions

- None; the user approved the compact left-side card layout with the spectrum beneath its media information.

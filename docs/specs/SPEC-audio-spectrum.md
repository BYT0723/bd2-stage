# Spec: `audio-spectrum` — V1

## Objective

Add the reference image's pink, glowing lower-stage spectrum using Wallpaper Engine's audio visualization API. The existing character, background, foreground lighting, and ground shadow remain unchanged.

## Tech Stack

- Vanilla classic JavaScript and Canvas 2D; no new dependencies or bundle changes.
- Wallpaper Engine `window.wallpaperRegisterAudioListener(callback)`.
- Official docs define 128 samples: 64 left-channel frequency bands followed by 64 right-channel bands; lower indexes are bass.
- Source: https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/visualizer.md

## Commands

```sh
python3 tools/test.py
python3 tools/verify.py
python3 tools/smoke.py
```

## Project Structure

```text
custom/bd2-audio-spectrum.js → optional WE listener and pink spectrum canvas
templates/index.html        → include the custom script
index.html                  → generated/development entry-point script include
tests/test_audio_spectrum.py → contract and fallback assertions
```

## Code Style

Use a self-contained IIFE, defensive host API checks, `var` to match existing custom scripts, and small pure functions for sample validation/level mapping. The callback accepts untrusted host data and must ignore malformed arrays rather than throw.

```js
function levelAt(samples, band) {
  var left = Number(samples[band]) || 0;
  var right = Number(samples[band + 64]) || 0;
  return Math.max(0, Math.min(1, Math.max(left, right)));
}
```

## Testing Strategy

- Unit-test band mapping, clamping, malformed input, and absent API behavior.
- Assert that the listener is registered once when the API exists and no fake audio is drawn when it does not.
- Run static verification and browser smoke; manually inspect a Wallpaper Engine runtime with audio playback.

## Boundaries

- Always: place the spectrum along the lower stage baseline; use pink styling; keep it non-interactive; feature-detect the API; keep work on its own layer.
- Ask first: adding user-facing enable/color/sensitivity properties or changing default FPS behavior.
- Never: capture system audio independently, start audio playback, alter the upstream viewer bundle, or make API absence fatal.

## Success Criteria

1. A valid 128-value callback drives 64 rendered bands from both channels.
2. Values are clamped to `[0, 1]`; malformed input cannot crash the page.
3. No listener means no fabricated reactive data and no uncaught error.
4. Existing character controls, background, and voice playback continue to work.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Out of Scope (Deferred)

- Reading desktop audio outside Wallpaper Engine's supported callback.
- Music playback controls, track metadata, and album art (owned by `now-playing`).
- User-configurable spectrum settings.

## Open Questions

- None for V1; exact bar count and pink treatment follow the reference image and will be visually tuned.

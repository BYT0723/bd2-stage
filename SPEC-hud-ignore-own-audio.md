# Spec: Ignore the Wallpaper's Own Audio in Media HUD & Spectrum

Status: implemented

## Objective

The wallpaper voice clips were counted as media: the HUD showed a card titled with the page title (`Brown Dust 2 L2D Viewer`), and the spectrum reacted to voice playback. On Windows, CEF exposes the page's own `<audio>` playback as a media session, and Wallpaper Engine's audio listener is a system loopback that includes the wallpaper itself.

Success criteria:

- While any page media element is playing, `window.__bd2OwnAudioActive` is `true`; it returns to `false` after pause/ended/error.
- Self-generated media events (title equals `document.title` or known app titles, with no artist/album/subtitle/genre) never show, overwrite, or attach thumbnails to the media card. Real external metadata keeps working.
- Spectrum samples received while `window.__bd2OwnAudioActive` is `true` are ignored and existing levels decay instead of rising.
- Existing HUD, clock, palette, and no-API behavior remain unchanged; no remote requests are introduced.

## Commands

- Build/stamp: `python3 tools/patch.py`
- Verify: `python3 tools/verify.py`
- Tests: `make check`

## Files

- `custom/bd2-now-playing.js` — own-audio gate and self-media filter
- `custom/bd2-audio-spectrum.js` — gate loopback samples while own audio plays
- `tests/test_now_playing.py`, `tests/test_audio_spectrum.py` — regression contracts
- `README.md` — behavior note

## Out of Scope

- Excluding wallpaper audio from Wallpaper Engine's loopback itself (not exposed by the Web API)
- Grid pagination, stage kits/presets, real Windows Wallpaper Engine CEF verification

## Boundaries

- Never do: fetch external audio/metadata, fake spectrum data, or change the media API support checks.
- Always: keep media validation and `role="status"` semantics.

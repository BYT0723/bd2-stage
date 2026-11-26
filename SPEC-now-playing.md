# Spec: `now-playing` — V1

## Objective

Show the currently playing media's album art, title, artist, and a live local clock in the positions suggested by the reference image. Track data and artwork come only from Wallpaper Engine's media listeners; the clock uses the local browser time.

## Tech Stack

- Vanilla classic JavaScript and DOM/CSS; no new dependencies or bundle changes.
- Wallpaper Engine `wallpaperRegisterMediaPropertiesListener` and `wallpaperRegisterMediaThumbnailListener`.
- Title, artist, and `event.thumbnail` are optional host data; absent fields must be handled safely.
- Source: https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/media.md

## Commands

```sh
python3 tools/test.py
python3 tools/verify.py
python3 tools/smoke.py
```

## Project Structure

```text
custom/bd2-now-playing.js → optional WE media listeners, information card, and clock
templates/index.html      → include the custom script
index.html                → generated/development entry-point script include
tests/test_now_playing.py → listener, missing-data, and safe-render assertions
```

## Code Style

Use a self-contained IIFE and existing classic-script conventions. Treat host events as optional external input, render text with `textContent`, and only set an image source when a thumbnail is supplied.

```js
function textOr(value, fallback) {
  return typeof value === 'string' && value.trim() ? value.trim() : fallback;
}
```

## Testing Strategy

- Test registration guards, optional metadata/thumbnail fields, text fallback, and clock formatting.
- Ensure unsupported hosts do not throw and do not display stale/fabricated track data.
- Run static verification and browser smoke; manually confirm artwork and metadata in Wallpaper Engine.

## Boundaries

- Always: show a compact left-side media card and right-side local clock; allow missing title, artist, album art, or media API; keep the layer non-interactive.
- Ask first: adding media controls, persistence, custom fonts/dependencies, or settings properties.
- Never: scrape other applications, fetch third-party album artwork, use media strings as HTML, or make Wallpaper Engine API absence fatal.

## Success Criteria

1. Metadata and thumbnail listeners are each registered at most once when available.
2. Available title, artist, and cover art render; missing values have a restrained fallback.
3. Malformed or absent host events do not crash the page or leave unrelated stale data.
4. The clock updates once per second using local time; non-WE browser mode still shows it.
5. `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py` pass.

## Out of Scope (Deferred)

- Controlling playback or showing progress/duration.
- Guaranteeing optional media fields that the active Windows media session does not provide.
- Querying media metadata outside Wallpaper Engine.

## Open Questions

- None for V1; metadata availability varies by media application and will be reflected gracefully.

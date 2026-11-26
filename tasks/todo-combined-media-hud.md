## Task 1: Unified media card and slot

**Description:** Add tests first, then restructure the media card as a compact two-row widget with a spectrum mount slot.

**Acceptance criteria:**
- [x] Card width is bounded at 320px and by the viewport.
- [x] Cover/title/artist remain in the top row; one `.bd2-audio-spectrum-slot` is directly inside the card below it.
- [x] Existing media fallbacks, safe text rendering, accessibility roles, and clock behavior remain intact.

**Verification:**
- [x] Run `python3 -c "import tests.test_now_playing as t; t.test_now_playing_contract()"`.
- [x] Run `python3 tools/test.py`.

**Dependencies:** None

**Files likely touched:**
- `tests/test_now_playing.py`
- `custom/bd2-now-playing.js`

**Estimated scope:** S

## Task 2: Spectrum canvas inside the card

**Description:** Add tests first, then mount and draw the audio spectrum only inside the media card's slot.

**Acceptance criteria:**
- [x] Canvas parent is `.bd2-audio-spectrum-slot`; no page-wide/stage-wide canvas is created.
- [x] Canvas backing dimensions follow the slot and never exceed its visible width after layout.
- [x] Audio API validation, duplicate registration guard, and missing/malformed input behavior remain covered.

**Verification:**
- [x] Run `python3 -c "import tests.test_audio_spectrum as t; t.test_audio_spectrum_contract()"`.
- [x] Run `python3 tools/test.py`.

**Dependencies:** Task 1

**Files likely touched:**
- `tests/test_audio_spectrum.py`
- `custom/bd2-audio-spectrum.js`

**Estimated scope:** S

## Task 3: Script order and final integration

**Description:** Test first that the template loads the card before the spectrum, then update order/stamping, README wording, and verify responsive screenshots.

**Acceptance criteria:**
- [x] Pipeline asserts `bd2-now-playing.js` loads before `bd2-audio-spectrum.js`.
- [x] Stamped `index.html` hashes match the source scripts.
- [x] README describes the compact integrated media/spectrum card; stage-wide audio spectrum wording is removed.

**Verification:**
- [x] Run `python3 tools/stamp.py`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect light/dark 1280×720 and 1920×1080 browser screenshots.

**Dependencies:** Tasks 1–2

**Files likely touched:**
- `tests/test_custom_script_pipeline.py`
- `templates/index.html`
- `tools/stamp.py`
- `index.html`
- `README.md`

**Estimated scope:** M

## Task 4: Remove label and use web thumbnail field

**Description:** Fix the card after real Wallpaper Engine testing: remove the "Now Playing" label and render `event.thumbnail` without requiring the SceneScript-only `hasThumbnail` flag.

**Acceptance criteria:**
- [x] Card contains no `.bd2-now-playing-label` or "Now Playing" text.
- [x] `event.thumbnail` data URI renders with no `hasThumbnail` field.
- [x] Bare Base64 PNG is normalized into a data URI; remote URLs and empty thumbnails clear the cover.
- [x] Existing title, artist, spectrum, clock, and accessibility behavior remain intact.

**Verification:**
- [x] Run `python3 -c "import tests.test_now_playing as t; t.test_now_playing_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect a mocked-thumbnail screenshot: cover replaces the music-note fallback; no label.

**Dependencies:** Tasks 1–3

**Files likely touched:**
- `custom/bd2-now-playing.js`
- `tests/test_now_playing.py`
- `README.md`

**Estimated scope:** S

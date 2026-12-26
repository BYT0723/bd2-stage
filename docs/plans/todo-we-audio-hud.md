## Task 1: Audio spectrum vertical slice

**Description:** Add tests first, then a standalone module that consumes Wallpaper Engine's 128 audio values and draws the pink lower-stage spectrum.

**Acceptance criteria:**
- [x] Register exactly one audio listener when the host API exists.
- [x] Map 64 bands from left/right channel data; clamp invalid/out-of-range values and ignore malformed callbacks safely.
- [x] Do not show fabricated audio response when the host API is absent.

**Verification:**
- [x] Run `python3 -c "import tests.test_audio_spectrum as t; t.test_audio_spectrum_contract()"`.
- [x] Run `python3 tools/test.py`.

**Dependencies:** None

**Files likely touched:**
- `tests/test_audio_spectrum.py`
- `tools/test.py`
- `custom/bd2-audio-spectrum.js`

**Estimated scope:** M

## Task 2: Now Playing vertical slice

**Description:** Add tests first, then a standalone media metadata/thumbnail card and local clock.

**Acceptance criteria:**
- [x] Register media property and thumbnail listeners at most once when available.
- [x] Render optional strings with `textContent`; handle missing artwork and fields without errors or stale values.
- [x] Update the local clock once per second, including outside Wallpaper Engine.

**Verification:**
- [x] Run `python3 -c "import tests.test_now_playing as t; t.test_now_playing_contract()"`.
- [x] Run `python3 tools/test.py`.

**Dependencies:** Task 1 (delivery order only)

**Files likely touched:**
- `tests/test_now_playing.py`
- `tools/test.py`
- `custom/bd2-now-playing.js`

**Estimated scope:** M

## Task 3: Stage decoration vertical slice

**Description:** Add tests first, then non-interactive petals, ground rings, and an optional downscaled snapshot reflection.

**Acceptance criteria:**
- [x] Petal motion respects `prefers-reduced-motion`; all decorative layers are `aria-hidden` and `pointer-events:none`.
- [x] Rings align to the stage floor; reflection refreshes only on mount, character entry, and resize.
- [x] Duplicate insertion and viewer recreation do not leave stacked decoration layers.

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py` and inspect in a browser at multiple viewport sizes.

**Dependencies:** Tasks 1–2 (delivery order only)

**Files likely touched:**
- `tests/test_stage_decoration.py`
- `tools/test.py`
- `custom/bd2-stage-decoration.js`

**Estimated scope:** M

## Task 4: Template loading and script stamping

**Description:** Add a pipeline test first, then load and stamp the three scripts so they become active in the wallpaper.

**Acceptance criteria:**
- [x] `templates/index.html` includes all three modules at body end.
- [x] `tools/stamp.py` copies the source scripts and stamps content hashes in `index.html`.
- [x] Generated asset files and script order match the template.

**Verification:**
- [x] Run `python3 tools/stamp.py`.
- [x] Run focused pipeline test and `python3 tools/test.py`.

**Dependencies:** Tasks 1–3

**Files likely touched:**
- `tests/test_custom_script_pipeline.py`
- `tools/test.py`
- `templates/index.html`
- `tools/stamp.py`
- `index.html`

**Estimated scope:** M

## Task 5: Verification gates and documentation

**Description:** Add all new scripts to the verification gate, document their host behavior, and run the final regression/runtime checks.

**Acceptance criteria:**
- [x] `tools/verify.py` checks all three script versions against their stamped assets.
- [x] `.gitignore` excludes the three generated `assets/bd2-*.js` runtime copies.
- [x] README explains that audio/media data requires Wallpaper Engine APIs and that non-WE mode keeps the local clock only.
- [x] The upstream viewer bundle remains unchanged.

**Verification:**
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect generated hashes, browser output, and `git diff --stat`.

**Dependencies:** Task 4

**Files likely touched:**
- `tools/verify.py`
- `README.md`
- `tests/test_custom_script_pipeline.py`

**Estimated scope:** S

## Checkpoint: Feature complete

- [x] All module tests and verification gates pass.
- [ ] Manual Wallpaper Engine runtime confirms audio, metadata, and thumbnail callbacks.
- [x] Browser fallback is clean; no unrelated files or bundle edits.

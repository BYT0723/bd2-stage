## Task 1: Media HUD default off

**Description:** Hide the media/spectrum card and clock by default; add a `hud` property to explicitly enable them and chain the existing WE property listener.

**Acceptance criteria:**
- [x] Card and clock start with `display:none`.
- [x] `hud=on` shows the clock and, when media exists, the card.
- [x] `hud=off` hides both immediately.
- [x] Existing FPS property handler still runs.
- [x] No media API or metadata leaves the card hidden; the clock is mounted but hidden.

**Verification:**
- [x] Run `python3 -c "import tests.test_now_playing as t; t.test_now_playing_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect default-off and enabled screenshots.

**Dependencies:** Media card and clock

**Files likely touched:**
- `custom/bd2-now-playing.js`
- `project.json`
- `tests/test_now_playing.py`
- `README.md`

**Estimated scope:** S

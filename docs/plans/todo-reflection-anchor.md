## Task 1: Foot-anchored reflection strip

**Description:** Measure the character's foot line from a downscaled alpha snapshot, copy only the lower-leg strip, and flip it around its bottom edge at that line.

**Acceptance criteria:**
- [x] Reflection backing canvas is a strip (lower 18%), not the full viewer height.
- [x] Strip bottom edge matches the measured foot line within 1.5px.
- [x] Thin staff/ribbon pixels below the feet are ignored by using an opaque-row density threshold.
- [x] Update triggers remain mount, character entry, source replacement, and resize only.
- [x] A blank frame during a switch schedules bounded retries instead of leaving the reflection empty.
- [x] Reflection geometry uses untransformed layout metrics; the carousel rotate/scale cannot push it off-screen.
- [x] Reduced-motion mode and canvas-copy failure still remove the reflection.

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect 1280×720 feet crop: reflection begins at the foot contact line.

**Dependencies:** None

**Files likely touched:**
- `custom/bd2-stage-decoration.js`
- `tests/test_stage_decoration.py`

**Estimated scope:** S

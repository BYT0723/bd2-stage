## Task 1: 30fps live reflection

**Description:** Add a throttled live redraw loop for the foot-anchored reflection, using cached geometry and one cropped `drawImage` per tick.

**Acceptance criteria:**
- [x] Reflection content redraws at about 30fps.
- [x] `getImageData` runs only during geometry capture, not per live tick.
- [x] One rAF callback remains pending; hidden pages skip drawing.
- [x] Reduced-motion mode schedules no live loop.
- [x] Foot-line and carousel-transform tests still pass.

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Real-GPU probe reports ~29.9 reflection draws/s.

**Dependencies:** Foot-anchored reflection

**Files likely touched:**
- `custom/bd2-stage-decoration.js`
- `tests/test_stage_decoration.py`

**Estimated scope:** S

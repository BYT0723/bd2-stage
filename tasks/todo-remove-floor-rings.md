## Task 1: Remove bottom floor rings

**Description:** Delete the `.bd2-stage-floor` layer and its gradient CSS, and replace the floor-based readiness check with an internal layers flag.

**Acceptance criteria:**
- [x] No `.bd2-stage-floor` element or CSS is produced.
- [x] Petals and foot-anchored reflection still mount and refresh.
- [x] Reduced-motion mode still disables moving decoration.
- [x] No unrelated viewer/bundle changes.

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.
- [x] Inspect 1920×1080 screenshot: no bottom rings; reflection remains.

**Dependencies:** None

**Files likely touched:**
- `custom/bd2-stage-decoration.js`
- `tests/test_stage_decoration.py`

**Estimated scope:** S

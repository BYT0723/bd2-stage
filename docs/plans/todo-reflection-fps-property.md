## Task 1: Reflection FPS property

**Description:** Make the live reflection rate selectable through a `reflectionFps` Wallpaper Engine property with `15` / `30` / `60` options, defaulting to `30`.

**Acceptance criteria:**
- [x] Fresh load redraws the reflection about 30 times per second.
- [x] `reflectionFps=15` → ~15/s; `=30` → ~30/s; `=60` → ~60/s.
- [x] Invalid or empty values fall back to 30.
- [x] The previous `applyUserProperties` handler still runs.
- [x] Reflection geometry, reduced-motion, and petals behavior are unchanged.

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.

**Dependencies:** Stage decoration live reflection

**Files likely touched:**
- `custom/bd2-stage-decoration.js`
- `tests/test_stage_decoration.py`
- `project.json`
- `docs/specs/SPEC-reflection-fps-property.md`
- `docs/specs/SPEC-stage-decoration.md`
- `docs/specs/SPEC-reflection-anchor.md`
- `README.md`

## Task 1: Petals default off + property toggle

**Description:** Stop mounting petals by default; add a `petals` Wallpaper Engine property (`off`/`on`) that mounts or removes the layer at runtime while chaining existing property handlers.

**Acceptance criteria:**
- [x] Fresh load mounts zero petals in every host, including reduced-motion mode.
- [x] `{petals:{value:'on'}}` mounts the layer with 9 petals.
- [x] `{petals:{value:'off'}}` removes the layer immediately.
- [x] The previous `applyUserProperties` handler still runs (FPS/HUD unaffected).

**Verification:**
- [x] Run `python3 -c "import tests.test_stage_decoration as t; t.test_stage_decoration_contract()"`.
- [x] Run `python3 tools/test.py`, `python3 tools/verify.py`, and `python3 tools/smoke.py`.

**Dependencies:** Stage decoration layer

**Files likely touched:**
- `custom/bd2-stage-decoration.js`
- `tests/test_stage_decoration.py`
- `project.json`
- `docs/specs/SPEC-petals-default-off.md`
- `docs/specs/SPEC-stage-decoration.md`
- `README.md`

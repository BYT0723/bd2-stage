# Task List: Ignore the Wallpaper's Own Audio

- [x] Task 1: Add RED tests for self-media events, own-audio play/pause/ended state, and gated spectrum samples.
  - Acceptance: fail before implementation.
  - Verify: `python3 tools/test.py` shows the two contract tests failing.
  - Files: `tests/test_now_playing.py`, `tests/test_audio_spectrum.py`.
- [x] Task 2: Implement own-audio gate and self-media filter.
  - Acceptance: self-title events never show/overwrite the card or thumbnail; real media works; active flag follows playback.
  - Verify: `python3 tools/test.py`.
  - Files: `custom/bd2-now-playing.js`.
- [x] Task 3: Ignore loopback samples while own audio is active.
  - Acceptance: spectrum decays instead of accepting samples; resumes when inactive.
  - Verify: `python3 tools/test.py`.
  - Files: `custom/bd2-audio-spectrum.js`.
- [x] Task 4: Full verification, docs and local commit.
  - Acceptance: patch/verify/check pass; browser scenario passes with clean console.
  - Verify: `python3 tools/patch.py && python3 tools/verify.py`, `make check`, Chromium 1920×1080 check.

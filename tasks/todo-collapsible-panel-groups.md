# Todo: Collapsible panel groups

- [x] Contract tests for toggle controls, aria-expanded/controls, persistence key, group membership, default collapsed
- [x] Test guarding against keyboard-search module registration in template/stamp/verify/ignore
- [x] Implement collapsible `舞台` / `声音与帧率` / `面板` in `custom/bd2-fav-random.js`
- [x] Remove character search module and pipeline hooks (WE web wallpapers receive no keyboard input)
- [x] Browser check panel height/toggles/persistence/console; run `make check` and `verify`
- [x] Commit locally

## Checkpoint
- [x] `make check` and `python3 tools/verify.py` green
- [x] No console errors; collapsed panel fits 720p without scrolling

## Verification notes (2026-12-23)
- `python3 tools/stamp.py && python3 tools/verify.py && make check` → VERIFY OK files=1959 total=540.7MB; check_fav_random all PASS; 37/37 tests passed.
- Chromium Playwright at 1920×1080 dark, 1366×768 light, 1280×720 dark with WE defaults: 3 collapsed toggles (`舞台` / `声音与帧率` / `面板`), 0 group members visible, panel 713.5px (1920) / 608.5px (compact) with no scroll, stage opens on click, state saved in `bd2-wallpaper-groups` and restored after reload, paging works, no search DOM/API, zero console errors, no horizontal overflow.
- Deferred: full 8–10/page native list rewrite, global `region` landmark structure, 44px touch targets, real Windows WE CEF verification.

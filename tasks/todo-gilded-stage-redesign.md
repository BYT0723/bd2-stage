# Todo: Gilded Stage Redesign V1

- [x] Task 1: 对齐 `project.json` WE 默认配色；修偏移显示/输入；扩大悬浮球停靠可见宽度
  - Acceptance: 默认 UI token 为 `#d9b26a/#1c1710/#12100b/#f2ead8`；输入 5 显示 5%；自动缩进停靠可见约 24px。
  - Verify: 新增测试断言 + Chromium WE payload。
  - Files: `project.json`, `tools/patch.py`, `tests/test_full.py`
- [x] Task 2: 补视图结构/可访问性/图标契约测试
  - Acceptance: 测试覆盖角色行前置、分组标题、滚动条、图标名称、焦点样式、提示不换行。
  - Verify: `make check`（先红后绿）。
  - Files: `tests/test_fav_random.py`, `tests/test_now_playing.py`, `tests/test_audio_spectrum.py`, `tests/test_stage_decoration.py`
- [x] Task 3: 面板首屏、标题/分组、滚动条、焦点态、点击目标与标签
  - Acceptance: header 后紧跟角色选择行；角色行标签作为首节标题；滑块/声音/面板分组清晰；箭头条隐藏、细滚动条可见；关闭/分段/翻页 >= 34px；图标按钮有 aria-label/title。
  - Verify: Web 截图 1920/1600/1366 明暗 + 键盘 Tab。
  - Files: `custom/bd2-fav-random.js`
- [x] Task 4: 提示换行与工具控件文案/图标
  - Acceptance: `匹配 234 个角色（每页 6 个）` 不出现孤立 `个）`；随机/定时按钮有清晰可读标签，保留 I18N 指纹。
  - Verify: 截图 + `python3 tools/check_fav_random.py`。
  - Files: `custom/bd2-fav-random.js`
- [x] Task 5: HUD、时钟、频谱墨金/玫瑰铜与浅色纸签
  - Acceptance: 深色卡片为墨底金边，浅色为纸签；`.bd2-clock-rule` 可见细线；时钟数字用衬线/等宽数字；频谱深浅可读且保留 64 bars；保留测试要求的 `max-width:min(320px` 与 light media substring。
  - Verify: 模拟 WE 媒体/音频/属性截图；`tests/test_now_playing.py`、`test_audio_spectrum.py`。
  - Files: `custom/bd2-now-playing.js`, `custom/bd2-audio-spectrum.js`
- [x] Task 6: 花瓣/倒影深浅材质
  - Acceptance: 深色花瓣为低调香槟金/玫瑰铜，浅色为正常混合的暖棕金且可见；浅色倒影减淡模糊为墨影；9 花瓣和 1 倒影 DOM 数量不变。
  - Verify: 深浅截图 + `tests/test_stage_decoration.py`。
  - Files: `custom/bd2-stage-decoration.js`
- [x] Final: `python3 tools/patch.py`, `python3 tools/verify.py`, `make check`, 浏览器回归、无障碍复核、提交

## Verification Results

- `python3 tools/patch.py` + `python3 tools/verify.py`: VERIFY OK, 1959 files / 540.7MB.
- `make check`: 35/35 tests passed (including 62 `check_fav_random` checks).
- Chromium + Playwright, 1920×1080 / 1366×768 / 1280×720, light/dark + WE defaults payload:
  - WE defaults now show gilded tokens; offsets read `5` / `-5`, scale `80`, volume `35`.
  - Panel rect at 1366: `[986, 12, 304, 744]`, no horizontal overflow; hint stays single line 15.39px; sticky header stays at viewport top while scrolling.
  - Console logs empty on final runs; petals/reflection counts and 64-bar spectrum preserved.
  - Paper HUD background applies correctly in light non-WE mode; light OS + WE dark background keeps ink HUD; clock hidden while panel open and restored after close.
  - Ball resting visible width 24px (was 8px), hover 34px.
- Accessibility: axe-core 4.13.0 injected via Playwright found zero critical/serious violations (after adding labels, html lang, h1/main landmark); remaining moderate is `region` for decorative fixed overlays. Manual worst-case contrast check on panel/HUD text returns no text below 4.6:1. Keyboard Tab order reaches close button, language buttons, element filters, random/timer, list items, prev/next; focus ring `2px solid rgb(217, 178, 106)` visible on all.

## Not Verified / Follow-ups

- Real Windows Wallpaper Engine CEF, native audio/media events, 4K and ultrawide displays, other 233 characters.
- `make smoke` fails in this headless environment on both `main` and this branch with `TypeError: Cannot read properties of null (reading 'VERTEX_SHADER')` because `tools/smoke.py` launches Chromium with `--disable-gpu` (no WebGL context); unrelated to these changes.
- Deferred: search/grid pagination, collapsible advanced groups, per-element particles, cover-driven HUD accent, stage presets, full 44px desktop targets, keyboard-operable nested heart controls.

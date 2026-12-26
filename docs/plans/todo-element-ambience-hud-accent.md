# Task List: Element Ambience & Cover-Driven HUD Accent

- [x] Task 1: 更新测试契约
  - Acceptance: stage 测试校验 `data-bd2-element` 初值/切换与 6 属性 CSS；now-playing 测试校验像素调色板、灰阶回退、异步取色调用与 CSS 变量；spectrum 测试校验封面调色板与回退。
  - Verify: 对应三条 `python3 tools/test.py` 失败于新增断言（RED）。
  - Files: `tests/test_stage_decoration.py`, `tests/test_now_playing.py`, `tests/test_audio_spectrum.py`
- [x] Task 2: 实现属性粒子（`custom/bd2-stage-decoration.js`）
  - Acceptance: wrapper/petals 写入 `data-bd2-element`，切换 store 后同步；6 套颜色/动画、单一克制地面光晕、浅色 normal blend；16 个小尺寸粒子柔和辉光、缓速漂移；水粒从顶部整屏下落；倒影/减少动效行为不变。
  - Verify: stage 测试 GREEN；浏览器 petals on 截图检查。
- [x] Task 3: 实现封面取色 HUD + 频谱消费
  - Acceptance: `paletteFromPixels` 纯函数可用；HUD 卡片写入深/纸 CSS 变量并清理；频谱优先使用 `__bd2HudPalette.spectrum` 否则回退。
  - Verify: HUD/频谱测试 GREEN。
- [x] Task 4: 全量验证与提交
  - Acceptance: `python3 tools/patch.py`、`python3 tools/verify.py`、`make check` 全过；Chromium 1920/1366 明暗、WE 默认属性、封面取色模拟 console 干净；文档勾选完成；本地 commit。
  - Verify: `VERIFY OK`、全部测试通过、截图人工检查。

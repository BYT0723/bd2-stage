# Spec: Gilded Stage Redesign — V1

## Objective

把已有的「墨底描金」视觉从浏览器默认态扩展到 Wallpaper Engine 的真实默认态，并收敛面板、媒体 HUD、时钟与舞台装饰的视觉语言。用户打开壁纸或设置面板时，应看到同一套镀金舞台系统，而不是浅色/紫色混搭、拥挤的长表单和零散的粉色挂件。

成功标准：

- WE 默认属性与页面默认主题一致：墨黑面板、古金强调色、奶油文字；WE 首次打开面板不再出现浅底低对比和紫色控件。
- 水平/垂直位置滑块的 WE 默认值正确显示为 `5% / -5%`，数值输入不再出现 `500%` 这类百分号错位。
- 自动隐藏的悬浮球在停靠状态至少保留约 24px 可见月牙，悬停展开，打开面板后完整显示。
- 设置面板首屏先看到角色选择；有清晰分组、细滚动条、正确换行和可用焦点样式；图标按钮有可读标签。
- 媒体卡片、时钟、频谱统一到墨金 + 玫瑰铜色；浅色模式下为纸签变体；时钟细线可见。
- 花瓣在深浅主题均可见且克制；浅色羊皮纸上的镜面倒影减淡成墨影。
- 保留现有收藏、随机、定时、语音、帧率、花瓣、倒影、HUD 行为；现有测试与浏览器验证通过。

## Tech Stack

原生静态壁纸：`index.html` + 本地 bundle + `custom/*.js` 外挂脚本。`custom/` 是源文件，`tools/stamp.py` 同步到 `assets/`；bundle 由 `tools/patch.py` 幂等修复，`tools/verify.py` 校验。

## Commands

- Patch bundle + stamp asset hashes: `python3 tools/patch.py`
- Verify manifest/hash/patch/syntax: `python3 tools/verify.py`
- Tests: `make check` = `python3 tools/check_fav_random.py && python3 tools/test.py`
- Browser check: Chromium + Playwright against `python3 -m http.server 8766 --bind 127.0.0.1`

## Project Structure

- `custom/bd2-fav-random.js`: gilded panel overrides, favorites, random/timer controls
- `custom/bd2-now-playing.js`: media HUD card, clock, light/dark styles
- `custom/bd2-audio-spectrum.js`: 64-band canvas spectrum
- `custom/bd2-stage-decoration.js`: petals + reflection layer
- `project.json`: WE properties and defaults
- `tools/patch.py`: bundle patches (offset UI, ball geometry)
- `tests/`: Node/Python contract tests; each subject keeps its own test file

## Code Style

外挂脚本继续用 IIFE + `var` + 字符串 CSS；不碰 Vue store 结构，不新增依赖，不加载远端资源。选择器使用现有 `.wc-*` / `.bd2-*` 前缀；CSS 颜色优先 `var(--wc-accent, #d9b26a)` 等 token。

## Testing Strategy

每条行为变更先在对应测试文件补断言，再实现。Node VM harness 验证脚本契约；Python 断言 bundle/project 补丁；Chromium 在 1920×1080、1600×900、1366×768 的明暗主题及 WE 默认属性下发下截图、检查 DOM 与 console。

## Boundaries

- Always: 保留现有测试断言与 check_fav_random 的指纹；每次改动后跑 `python3 tools/patch.py`、`python3 tools/verify.py`、`make check`。
- Ask first: 新增依赖、改动分页 PAGE=6 或角色网格结构、删除既有功能。
- Never: 在 worktree 运行 `make sync`、改主仓库、加载远程字体/图片、提交 `assets/spines`/`assets/audios`。

## Out of Scope (Deferred)

- 三套完整舞台套件与场景预设（需要重构舞台配置和 bundle 逻辑）。
- 8–10 人网格 / 重写分页（依赖 bundle 列表渲染；文字搜索不适合 WE web 壁纸，因为无法接收键盘输入）。
- 封面取色驱动 HUD、按角色属性生成不同粒子（V1 先统一材质与配色，V2 再做）。
- 真实 Windows Wallpaper Engine CEF 与 4K/超宽屏实机验证（本轮仅 Chromium 模拟）。

## Open Questions

无阻塞问题；按上述 V1 范围推进。

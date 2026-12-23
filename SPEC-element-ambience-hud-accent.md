# Spec: Element Ambience & Cover-Driven HUD Accent

Status: implemented

## Objective

让已经统一的镀金舞台进一步响应角色与音乐内容，而不是所有角色共用同一套金色花瓣、所有封面共用同一套金色 HUD。

- 舞台粒子按当前选中角色的属性变化：火=上升余烬、水=蓝白水滴、风=横向飘叶、光=金色光尘、暗=紫灰烟雾、无属性=香槟花瓣；每种属性带一层地面与角色周围的色调光晕（`::before` 径向光），不新增 DOM 层；24 个粒子分布在整屏、大小错落并带明显辉光，默认关闭、减少动效关闭、倒影逻辑不变。
- 媒体 HUD 在封面到达后从封面提取主色（本地 data URI → canvas 采样，不发起网络请求），用于卡片描边、封面描边、顶部色晕与频谱条/基线/辉光；深色舞台使用较亮 accent，素纸舞台使用加深 accent。没有封面、封面为灰阶或采样失败时回退到现有墨金/青铜配色；清空封面时清空取色。时钟保持金/纸色不变。
- 保留现有 37 个测试的契约（除明确更新的调色板断言外），不新增依赖、不加载远端资源、不引入键盘输入（WE web 壁纸不能可靠接收键盘输入）。

## 成功标准

- `custom/bd2-stage-decoration.js` 在 wrapper 与粒子层上写入 `data-bd2-element`，切换选中角色后更新；6 种属性都有独立配色/动画。
- 深浅主题与 WE 默认属性下粒子与光晕清晰可见且不破坏角色中心；浅色模式使用 normal blend、轻微提饱和并压暗到纸面可见，仍保持纸面感。
- `custom/bd2-now-playing.js` 提供 `paletteFromPixels`，合法封面会产出 dark/paper 两组颜色并写入 `window.__bd2HudPalette` 与卡片 CSS 变量；无封面/灰阶/异常/过期缩略图不会留下错误颜色。
- `custom/bd2-audio-spectrum.js` 优先使用 `window.__bd2HudPalette.spectrum`，没有时回退现有深/浅配色。
- `python3 tools/verify.py`、`make check` 通过；Chromium 在 1920×1080 与 1366×768 明暗主题、WE 默认属性、模拟封面色下截图和 console 干净。

## Commands

- `python3 tools/patch.py && python3 tools/verify.py`
- `make check`（`tools/check_fav_random.py` + `tools/test.py`）
- 浏览器检查：`python3 -m http.server 8768 --bind 127.0.0.1` + Playwright + `/usr/bin/chromium`

## Project Structure

- `custom/bd2-stage-decoration.js` — 粒子层、元素识别、倒影
- `custom/bd2-now-playing.js` — 媒体卡片、封面取色、纸/墨主题
- `custom/bd2-audio-spectrum.js` — 64 段频谱
- `tests/test_stage_decoration.py` / `tests/test_now_playing.py` / `tests/test_audio_spectrum.py`

## Code Style

保持现有 IIFE + `var` + 字符串 CSS 外挂风格；颜色优先 CSS 变量与 token；`getContext('2d', { willReadFrequently: true })` 用于读像素；对 WE API、缺失 DOM 与异常都做 guarded fallback。

## Testing Strategy

先改测试为 RED：

- 舞台：初始角色 `fire` → wrapper 属性 `fire`；开启花瓣后粒子层带 `fire`；切换 store 为 `water` 并触发 observer → wrapper 与粒子层均更新为 `water`；CSS 含 6 种属性变量、元素动画名、地面光层与浅色 normal blend。
- HUD：像素采样纯函数对纯色封面返回 dark/paper 调色板与 spectrum 字段，对灰阶/空像素返回 `null`；样式含 `var(--bd2-hud-accent...)` 与调用/清空取色的代码路径。
- 频谱：没有封面时保留现有深/浅回退色；存在 `window.__bd2HudPalette` 时使用其深/浅 bar/baseline/shadow。

## Boundaries

- Always：保持现有公开测试契约与 `check_fav_random.py` 指纹；运行 `python3 tools/patch.py`、`python3 tools/verify.py`、`make check`。
- Ask first：新增依赖、改动 bundle 补丁、改变 WE 属性结构。
- Never：提交 `assets/spines` / `assets/audios`；运行 `make sync`；加载远程字体/图片；发起网络请求。

## Out of Scope (Deferred)

- 8–10 人/页网格分页（依赖 bundle 列表逻辑）。
- 搜索框（WE web 壁纸无法使用键盘输入）。
- 三套完整舞台套件与场景预设。
- 真实 Windows Wallpaper Engine / CEF、真实音频与媒体事件、4K/超宽屏实机验证。

## Open Questions

无阻塞问题。

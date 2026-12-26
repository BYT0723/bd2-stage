# Spec: PixiJS 程序化舞台 — V1

## Objective

用 PixiJS 接管壁纸舞台的视觉层，彻底删除静态/视频背景、前景光和所有背景/前景配置项。

- 角色继续由现有 `@esotericsoftware/spine-player` 渲染，不迁移角色。
- PixiJS 只渲染舞台：中性深色渐变底、贴合角色脚底的地面光池与投影、缓慢呼吸的环境光、少量漂浮尘埃。
- 光影/粒子锚定现有 `roleScale`、`roleOffsetX`、`roleOffsetY`，不新增用户可调舞台选项。
- 用户开启「减少动效」时只渲染静态舞台（不跑动画）。
- 保留现有脚底倒影、属性粒子、角色交互、语音和角色换人动画。

成功标准：页面只保留一个程序化舞台；所有背景/前景图片、视频、属性、控件和生成脚本不再存在；无 WebGL 时页面仍能显示静态深色底且不报错。

## Tech Stack

- Vue 3.5 + TypeScript 5.8 + Vite 8 + Pinia 3
- `pixi.js@8.24.0`（新增依赖；WebGL renderer，失败时 CSS 回退）
- `@esotericsoftware/spine-player@4.1.55`（保留角色渲染）
- 现有 `useReducedMotion`、`useFpsScheduler`

参考文档（实现时以官方 v8 文档为准）：

- Application init / destroy / resize / preference / ticker：<https://github.com/pixijs/pixijs/blob/dev/src/app/__docs__/app.md>
- Graphics v8 API 与 `FillGradient`：<https://github.com/pixijs/pixijs/blob/dev/src/__docs__/migrations/v8.md>、<https://github.com/pixijs/pixijs/blob/dev/src/scene/__docs__/graphics/graphics-fill.md>

## Commands

```sh
cd viewer && pnpm add pixi.js@8.24.0
make viewer                 # 构建 viewer 并复制产物到 assets/
make build                  # viewer 构建 + stamp index.html
make check                  # 静态检查 + 全部测试
make verify                 # manifest / 产物 / index.html 校验
make smoke                  # 无头 Chromium 冒烟
```

## Project Structure

```
viewer/src/components/WallpaperPixiStage.vue  → 新增：Pixi 舞台组件
viewer/src/components/SpineViewer.vue         → 移除背景/前景 DOM、状态与方法，挂载 Pixi 舞台
viewer/src/utils/wallpaperStage.ts            → 新增：舞台布局/锚点纯函数（可单测）
viewer/src/utils/wallpaperLayers.ts           → 只保留 normalizeAudioVolume 等仍需函数
viewer/src/utils/wallpaperPrefs.ts            → 删除背景/前景/阴影/背景透明存储字段与探测辅助
viewer/src/utils/wallpaperProperties.ts       → 删除背景/前景/bgColor/bgOpacity 属性映射
viewer/src/utils/wallpaperTheme.ts            → 删除（HUD 固定深色主题）
viewer/src/components/WallpaperControls.vue   → 删除「背景不透明度」控件
viewer/src/components/WallpaperMediaHud.vue   → 固定深色主题
viewer/src/main.ts                            → 移除背景主题安装
project.json / templates/project.json         → 删除背景/前景/阴影/背景颜色属性
backgrounds/                                  → 全部删除
tools/gen_background.py / gen_light_overlay.py / gen_spotlight_loop.py → 删除
Makefile / README.md                          → 删除 `bg` 目标与背景章节，补充 Pixi 舞台说明
tests/                                        → 更新旧断言，新增舞台与清理契约测试
```

## Code Style

保持现有 Vue `<script setup lang="ts">` 与工具函数风格；纯函数放 `viewer/src/utils/` 以便 Node 测试。框架 API 使用处附官方文档链接注释。

```ts
// Source: https://github.com/pixijs/pixijs/blob/dev/src/app/__docs__/app.md
const app = new Application()
await app.init({
  canvas,
  preference: ['webgl'],
  resizeTo: host,
  antialias: true,
  autoDensity: true,
  resolution: Math.min(window.devicePixelRatio || 1, 2),
  backgroundAlpha: 0,
})
```

约定：

- 舞台 canvas `absolute inset-0`、`pointer-events: none`，位于 Spine 角色层之下。
- 组件卸载时 `app.destroy({ removeView: true }, { children: true, texture: true, textureSource: true })`；异步初始化完成前已卸载则不挂载。
- WebGL 初始化失败时捕获异常，保留 CSS 深色渐变底，不抛出未处理错误。
- 减少动效或 `document.hidden` 时停止/跳过动画更新，保留静态构图。

## Testing Strategy

沿用 `tools/test.py` 的 Node + Vite SSR 测试和源码契约测试：

- 新增/更新 `tests/test_wallpaper_stage.py`：舞台锚点纯函数、组件契约（`pixi.js` 依赖、`Application` 初始化/unmount 销毁、`prefers-reduced-motion` 静态分支、WebGL 失败回退、挂载在 Spine 层之下）。
- 更新 `tests/test_wallpaper_layers.py`：保留 `normalizeAudioVolume`；断言旧背景/前景类名、DOM 标记、媒体探测和视频同步代码已删除；断言 Pixi 舞台组件被使用。
- 更新 `tests/test_wallpaper_prefs.py`、`test_wallpaper_controls.py`、`test_panel_groups.py`、`test_full.py`、`test_source_build.py`：删除旧字段/属性/资产断言，保留倒影、属性粒子、媒体 HUD、帧率等回归断言。
- 删除 `tests/test_wallpaper_theme.py` 及 `tools/test.py` 中对应注册；`tools/verify.py` 同步更新 marker（如果主题相关 marker 被移除）。
- 构建后运行 `make check`、`make verify`、`make smoke`。

## Boundaries

- Always: 先写失败测试再改实现；保持角色 Spine 行为不变；卸载时释放 Pixi 资源；无 WebGL 时优雅回退；更新 README 与项目属性说明。
- Ask first: 除 `pixi.js` 外新增依赖；改变角色渲染/交互行为；保留任何旧背景或前景兼容层。
- Never: 提交 `node_modules`、构建产物或密钥；删除倒影/属性粒子/媒体 HUD；在 worktree 运行 `make sync`。

## Success Criteria

1. `viewer/package.json` 与 lockfile 含 `pixi.js` 8.24.0；无 `pixi.js` 之外的未批准依赖。
2. 壁纸模式只渲染 Pixi 程序化舞台 + Spine 角色 + 现有倒影/属性粒子/交互层；默认无任何背景/前景图片、视频或 CSS 光斑层。
3. `SpineViewer.vue`、预置设置、Wallpaper Engine 属性、控件面板中不存在 `background` / `background_dark` / `foreground` / `bgImage` / `backgroundColor`(WE 属性) / `bgOpacity` / `foregroundOpacity` / `customBackground*` / `customForeground*` / `shadow*` 旧配置与状态（仅保留上游导出所需的内部背景色如仍被调用）。
4. `project.json` 与 `templates/project.json` 不再包含背景/前景/阴影/背景颜色属性；`WallpaperControls` 不再有「背景不透明度」。
5. `backgrounds/` 和三个背景生成脚本已删除；Makefile 无 `bg` 目标；README 无旧背景章节，改为描述 Pixi 舞台与移除配置。
6. 减少动效时舞台静止；无 WebGL 时显示 CSS 深色回退且 smoke 无未捕获异常。
7. `make build`、`make check`、`make verify`、`make smoke` 全部通过。

## Out of Scope (Deferred)

- 角色 Spine 渲染迁移到 PixiJS：用户确认角色留在 spine-player。
- 新的可配置舞台颜色/强度/粒子选项：本次只提供固定程序化舞台。
- 背景/前景旧配置的兼容迁移与导入：用户确认彻底删除。
- 倒影、属性粒子、媒体 HUD、角色切换动画的视觉重做。
- 物理/复杂后处理（反射、景深、滤镜链）：保持轻量，后续需要再单独立项。

## Open Questions

1. 角色脚底投影原先由 `shadowOffsetX/Y/shadowScale` 控制；本版将其固定为 Pixi 舞台内的柔和投影并删除这三个属性/偏好。是否同意？
2. HUD/面板的浅色纸感主题依赖旧背景主题；本版固定为深色墨金主题，删除系统浅色/深色切换逻辑。是否同意？

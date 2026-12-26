# Implementation Plan: PixiJS 程序化舞台

Source spec: `docs/specs/SPEC-pixi-stage.md`

## Overview

用 `pixi.js@8.24.0` 替换壁纸的静态/视频背景与前景光层，渲染固定中性深色程序化舞台（光池、投影、呼吸光和尘埃），并按 spec 删除全部旧背景/前景配置、素材、生成脚本与主题切换。角色继续由现用 `spine-player` 渲染；保留脚底倒影、属性粒子、媒体 HUD 与角色交互。

## Architecture Decisions

- 舞台是独立组件 `WallpaperPixiStage.vue`，在 `SpineViewer.vue` 中位于 Spine 容器下方；canvas `pointer-events: none`，不拦截角色点击。
- 只使用 PixiJS WebGL renderer（`preference: ['webgl']`）；初始化失败保留 CSS 深色渐变 fallback，不抛出未捕获异常。官方文档：<https://github.com/pixijs/pixijs/blob/dev/src/app/__docs__/app.md>
- 舞台几何锚点抽成纯函数 `wallpaperStage.ts`，复用旧脚底锚点比例但固定投影/光池参数；删除可调 shadow 属性。
- 组件卸载时销毁 Pixi（`removeView` + children/texture/textureSource）；异步初始化竞态用 disposed 标记兜底。
- 减少动效时只渲染静态构图，不启动动画更新；`document.hidden` 时暂停更新。
- HUD/面板固定深色墨金主题；删除 `wallpaperTheme.ts` 与背景主题安装。

## Task List

### Phase 1: 舞台基础
- [x] Task 1: 添加 `pixi.js@8.24.0` 依赖，新增 `wallpaperStage.ts` 纯函数 + 测试（坐标锚点、光池/投影布局、reduced-motion 静态标志）
- [x] Task 2: 新增 `WallpaperPixiStage.vue`（init、resize、渲染、reduced-motion、隐藏暂停、销毁、WebGL 回退）+ 契约测试

### Checkpoint: 舞台组件
- [x] 新舞台相关测试通过，viewer type-check 通过

### Phase 2: 接线与清理
- [x] Task 3: `SpineViewer.vue` 挂载 Pixi 舞台并彻底移除背景/前景 DOM、状态、媒体同步与编辑逻辑
- [x] Task 4: 清理 prefs/properties/theme/controls/HUD/urlSync 旧字段与旧属性；删除 `wallpaperTheme.ts` 及旧测试，更新相关测试
- [x] Task 5: 清理 `project.json`、`templates/project.json`、`backgrounds/`、生成脚本、Makefile `bg` 目标与 README；更新契约测试与 `verify.py`

### Checkpoint: 清理完成
- [x] `make check`、`make verify` 通过

### Phase 3: 构建与浏览器验证
- [x] Task 6: `make build` 后构建产物校验 + 无头 smoke；用 Firefox/Chromium MCP 检查 Console、DOM、截图、reduced-motion、WebGL 回退
- [x] Task 7: 运行 a11y 自动审计并手工检查改动影响的可访问性结构（canvas 装饰、控件移除后标签/键盘路径无回归）；整理最终报告

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| `SpineViewer.vue` 3.6k 行，删除背景逻辑误伤角色交互/导出 | High | 按依赖逐个 grep 调用点；保留 `isBackgroundSlot`；用类型检查 + 测试 + 浏览器验证 |
| Pixi 初始化异步与 Vue unmount 竞态 | Med | disposed 标记；init resolve 后检查再挂载；destroy 只调用一次 |
| 无 WebGL/headless SwiftShader 下 Pixi 初始化失败 | Med | catch 后启用 CSS 深色 fallback，smoke 仍无未处理异常 |
| 旧 WE 属性/偏好测试覆盖广泛 | Med | 先更新测试到新契约再改实现，逐项跑 `make check` |
| 删除默认背景后 HUD 主题类丢失 | Low | HUD 固定 `bd2-paper-theme` 或统一深色类，按现有 legacy.css 选最稳的类名，测试保留关键 marker |

## Open Questions

无（Q1 固定投影、Q2 固定深色主题已确认）。

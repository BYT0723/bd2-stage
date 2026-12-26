# Implementation Plan: Gilded Stage Redesign V1

Source spec: `docs/specs/SPEC-gilded-stage-redesign.md`

## Overview

先补齐默认主题与几何 bug，再用 CSS/小段 DOM 编排让面板首屏以角色选择为主，最后统一媒体 HUD、时钟、频谱与舞台装饰并做浏览器回归。

## Architecture Decisions

- 面板结构仍由 bundle Vue 渲染；外挂在 `ensure()` 里通过 CSS class 与顺序调整（把角色选择行移到 header 后）组织首屏，不重写列表/分页。
- 颜色统一走 `--wc-*` token + 固定墨金/玫瑰铜调色板；默认值由 `project.json` 提供。
- 水平/垂直偏移保留 raw percent 存储（几何已有 `/100`），只修数字显示和输入换算，避免推动几何逻辑。
- 悬浮球只改 bundle 可见宽度常量（`Ky` / hover `i`），保留拖拽、贴边、自动隐藏机制。
- 浅色舞台通过 `prefers-color-scheme: light` 降级倒影、切换花瓣材质，不改变 DOM 数量与测试结构。

## Task List

### Phase 1: Foundation
- [x] Task 1: 对齐 `project.json` WE 默认配色 + 修复偏移输入/显示 + 球停靠可见宽度
- [x] Task 2: 补齐测试（theme 默认、偏移格式化、球可见宽度、面板样式契约）

### Checkpoint: Foundation
- [x] `python3 tools/patch.py`、`python3 tools/verify.py`、`make check` 通过
- [x] WE 默认 payload 在 Chromium 下为金/墨主题，偏移显示 5% / -5%

### Phase 2: Panel & Controls
- [x] Task 3: 面板首屏与样式（角色行前置、标题/分组、细滚动条、sticky header、焦点态、点击目标、标签/aria）
- [x] Task 4: 提示换行、emoji 图标替换/标签完善

### Checkpoint: Panel
- [x] 1920/1600/1366 下无内容遮挡，首屏见角色行，长提示不孤立换行
- [x] Tab 焦点可见，图标按钮有可读名称

### Phase 3: HUD & Stage
- [x] Task 5: 媒体卡片/时钟/频谱统一墨金玫瑰铜，补纸签浅色态与时钟细线
- [x] Task 6: 花瓣与倒影深浅材质适配

### Checkpoint: Complete
- [x] 明/暗/WE 默认浏览器截图与 console 检查通过
- [x] `python3 tools/verify.py` + `make check` 通过
- [x] 设计系统 skill + accessibility-engineering 复核

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| 移动 Vue 渲染的 DOM 节点破坏后续更新 | 高 | 只移动整个静态 `.wc-row` 块；每次 ensure 幂等检查，MutationObserver 兜底；浏览器点击翻页/选属性验证 |
| Bundle 补丁指纹不匹配 | 中 | 用唯一片段并在测试中断言产物；verify.py 校验 |
| 宽面板在小视口溢出 | 中 | `clamp()` + `max-width: calc(100vw - 108px)` + 1366/1600 实测 |
| 浅色主题对比度不足 | 中 | 实测计算颜色并截图；HUD 使用纸签底色与深墨文字 |

## Open Questions

无。

## Outcome

All V1 tasks completed. Automated tests 35/35, `verify.py` OK, axe-core zero critical/serious. Deferred items are recorded in the spec and todo verification notes; real Windows WE CEF and 4K/ultrawide verification remain for the next pass.

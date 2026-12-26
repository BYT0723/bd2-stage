# Task List: PixiJS 程序化舞台

## Task 1: Pixi 依赖与纯函数舞台布局
**Description:** 添加 `pixi.js@8.24.0`，新增 `viewer/src/utils/wallpaperStage.ts` 计算舞台锚点、投影和光池几何。
**Acceptance criteria:**
- [x] `pixi.js` 8.24.0 在 package.json + lockfile
- [x] 纯函数输出确定、锚点随 roleScale/offset 变化、固定投影尺寸不依赖旧 shadow 属性
- [x] reduced-motion 标志返回静态模式
**Verification:**
- [x] `python3 tools/test.py` 中舞台用例由红转绿
**Dependencies:** 无
**Files:** `viewer/package.json`, `viewer/pnpm-lock.yaml`, `viewer/src/utils/wallpaperStage.ts`, `tests/test_wallpaper_stage.py`, `tools/test.py`

## Task 2: Pixi 舞台组件
**Description:** 新增 `WallpaperPixiStage.vue`，初始化 WebGL Application，绘制深色渐变、光池、投影、呼吸光、尘埃；reduced-motion 静态；无 WebGL 回退 CSS。
**Acceptance criteria:**
- [x] 组件挂载 canvas 且不接收指针事件
- [x] `prefers-reduced-motion` 时不推进动画
- [x] unmount 销毁 Pixi（含竞态保护）
- [x] init 失败时 console 不报未捕获错误，显示 CSS fallback
**Verification:**
- [x] 舞台测试通过；`vue-tsc --build` 通过
**Dependencies:** Task 1
**Files:** `viewer/src/components/WallpaperPixiStage.vue`, `tests/test_wallpaper_stage.py`

## Task 3: SpineViewer 接线与旧层删除
**Description:** 在 `SpineViewer.vue` 挂载 Pixi 舞台，删除 `.bd2-bg-layer`、`.bd2-fg-shadow`、`.bd2-fg-light`、背景编辑 overlay、相关脚本状态和 watcher。
**Acceptance criteria:**
- [x] Spine 容器在 Pixi 舞台之上，`pointer-events` 行为不变
- [x] 背景/前景 DOM、媒体探测、同步与编辑代码不存在
- [x] 角色交互、倒影、粒子保留
**Verification:**
- [x] `test_wallpaper_layers.py` 更新后通过
**Dependencies:** Task 2
**Files:** `viewer/src/components/SpineViewer.vue`, `viewer/src/utils/wallpaperLayers.ts`, `tests/test_wallpaper_layers.py`

## Task 4: prefs/properties/theme/controls 清理
**Description:** 删除背景/前景/阴影/背景色/背景透明度偏好与 WE 映射；删除 `wallpaperTheme.ts`；HUD 固定深色主题；删除面板「背景不透明度」。
**Acceptance criteria:**
- [x] 旧字段不再出现在 prefs/properties/controls/HUD
- [x] `wallpaperTheme.ts` 删除且 main.ts 不再调用
- [x] 旧 `test_wallpaper_theme.py` 移除，相关测试更新
**Verification:**
- [x] 相关测试通过
**Dependencies:** Task 3
**Files:** `viewer/src/utils/wallpaperPrefs.ts`, `wallpaperProperties.ts`, `urlSync.ts`, `viewer/src/main.ts`, `viewer/src/components/WallpaperControls.vue`, `WallpaperMediaHud.vue`, `tests/test_wallpaper_prefs.py`, `test_wallpaper_controls.py`, `test_panel_groups.py`, `tools/test.py`

## Task 5: 资产、配置与文档清理
**Description:** 删除 `backgrounds/`、三个背景生成脚本、Makefile `bg` 目标；清理 project.json/templates 旧属性；更新 README 与 verify markers。
**Acceptance criteria:**
- [x] `backgrounds/` 与生成脚本不存在
- [x] project.json/templates 无背景/前景/阴影/背景颜色属性
- [x] README 描述 Pixi 舞台，不再描述背景属性/`make bg`
- [x] `tools/verify.py` 匹配新产物 marker
**Verification:**
- [x] `make check`、`make verify` 通过
**Dependencies:** Task 4
**Files:** `backgrounds/`, `tools/gen_*.py`, `Makefile`, `project.json`, `templates/project.json`, `README.md`, `tools/verify.py`, `tests/test_full.py`, `tests/test_source_build.py`

## Task 6: 构建与浏览器验证
**Description:** 构建 viewer，更新 stamp，跑 smoke；使用 Firefox/Chromium MCP 检查页面加载、Console、DOM、截图、reduced-motion 和 WebGL 回退。
**Acceptance criteria:**
- [x] `make build`、`make verify`、`make smoke` 通过
- [x] 浏览器 Console 无 error；舞台 canvas 与角色 canvas 可见
- [x] reduced-motion 下动画停止；WebGL 失败显示 CSS fallback
**Verification:**
- [x] 浏览器 MCP 检查记录 + 截图
**Dependencies:** Task 5
**Files:** 构建产物（gitignored）、`index.html`

## Task 7: 可访问性与收尾
**Description:** 运行 axe/pa11y 审计，手工检查键盘/对比度/减少动效；检查 diff 与 git status，提交本地 commit。
**Acceptance criteria:**
- [x] 无 Critical/Serious a11y 回归；装饰 canvas 正确 aria-hidden
- [x] 无无关改动或调试残留
- [x] 本地原子提交完成
**Verification:**
- [x] 审计结果 + `git diff --stat` + `git status`
**Dependencies:** Task 6
**Files:** 无/可能修正样式

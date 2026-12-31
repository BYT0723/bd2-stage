"""Wallpaper controls panel, groups, and gilded shell contracts (Task 5)."""
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"

NODE_SCRIPT = r"""
import assert from 'node:assert/strict'
import { createServer } from 'vite'

const server = await createServer({
  root: process.cwd(),
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'silent',
})
try {
  const groups = await server.ssrLoadModule('/src/utils/wallpaperGroups.ts')
  const memory = new Map()
  const storage = {
    getItem: key => memory.has(key) ? memory.get(key) : null,
    setItem: (key, value) => memory.set(key, String(value)),
  }
  const defaults = groups.loadWallpaperGroups(storage)
  assert.deepEqual(defaults, { stage: false, sound: false, panel: false })
  defaults.stage = true
  groups.saveWallpaperGroups(defaults, storage)
  const loaded = groups.loadWallpaperGroups(storage)
  assert.deepEqual(loaded, { stage: true, sound: false, panel: false })
  assert.equal(JSON.parse(memory.get(groups.WALLPAPER_GROUPS_KEY)).stage, true)

  memory.set(groups.WALLPAPER_GROUPS_KEY, '{broken')
  assert.deepEqual(groups.loadWallpaperGroups(storage), { stage: false, sound: false, panel: false })

  const controls = await server.ssrLoadModule('/src/utils/wallpaperControls.ts')
  // Ball docked at the right edge: panel opens to its left, vertically centered on the ball.
  let pos = controls.positionPanelNearBall(1440 - 24, 400, 360, 420, 1440, 900, false)
  assert.equal(pos.left, 1440 - 24 - 12 - 360)
  assert.equal(pos.top, 400 + controls.BALL_SIZE / 2 - 420 / 2)
  // Ball at viewport center: panel center matches ball center.
  pos = controls.positionPanelNearBall(1440 - 24, (900 - controls.BALL_SIZE) / 2, 360, 420, 1440, 900, false)
  assert.equal(pos.top + 420 / 2, 900 / 2)
  // Ball docked at the left edge: panel opens to its right.
  pos = controls.positionPanelNearBall(-34, 400, 360, 420, 1440, 900, true)
  assert.equal(pos.left, -34 + controls.BALL_SIZE + 12)
  // Ball near the bottom: panel vertical position clamps inside the viewport.
  pos = controls.positionPanelNearBall(1440 - 24, 860, 360, 420, 1440, 900, false)
  assert.equal(pos.top, 900 - 420 - 12)
  // Ball near the top: panel does not overlap the top viewport margin.
  pos = controls.positionPanelNearBall(1440 - 24, 2, 360, 420, 1440, 900, false)
  assert.equal(pos.top, 12)
  // Narrow viewport where neither side fits: panel stays inside margins.
  pos = controls.positionPanelNearBall(100, 200, 360, 420, 500, 600, true)
  assert.equal(pos.left, 500 - 360 - 12)
  console.log('wallpaper controls PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_controls_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper controls PASS" in result.stdout


def test_wallpaper_controls_contracts():
    app = (VIEWER / "src" / "App.vue").read_text()
    panel = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    picker = (VIEWER / "src" / "components" / "WallpaperCharacterPicker.vue").read_text()
    spine = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    main = (VIEWER / "src" / "main.ts").read_text()
    legacy = (VIEWER / "src" / "assets" / "legacy.css").read_text()

    # Wallpaper shell and legacy gilded styles.
    assert 'class="wallpaper-root fixed inset-0 overflow-hidden pointer-events-none"' in app
    assert "<WallpaperControls" in app
    assert 'data-bd2-element' not in app
    assert 'useResolvedStageTheme' in app
    assert 'data-stage-theme' in app
    assert ":data-compact-panel=" in app and "store.compactPanelEnabled ? 'on' : 'off'" in app
    assert "import './assets/legacy.css'" in main
    assert ".wc-root" in legacy and ".wc-panel" in legacy and ".wc-btn" in legacy

    # Panel shell, floating ball, dock/hover widths, voice language, groups.
    assert 'class="wc-root"' in panel
    assert 'class="wc-btn"' in panel
    assert 'class="wc-panel"' in panel
    assert "--wc-panel-bg" in panel
    assert "hexToRgba(store.uiPanelBg, store.panelOpacity)" in panel
    assert 'ref="panelRef"' in panel
    assert "positionPanelNearBall(" in panel
    assert "ballRect" in panel
    # Panel enters by fade + scale from the ball-facing edge, not a vertical slide.
    assert "wc-panel--enter" in panel
    assert "transformOrigin" in panel
    assert "scale(0.96)" in panel
    assert "prefers-reduced-motion: reduce" in panel
    assert "panelPlaced" in panel
    assert "onOutsidePointerDown" in panel
    assert "addEventListener('pointerdown', onOutsidePointerDown)" in panel
    assert "left:auto!important" not in legacy
    assert "right:76px!important" not in legacy
    assert "BALL_DOCK_VISIBLE_WIDTH" in panel
    assert "BALL_HOVER_WIDTH" in panel
    assert "dragStart = { pointerX: event.clientX, pointerY: event.clientY, x: rect.x, y: rect.y }" in panel, (
        "拖拽必须从当前渲染位置（ballRect）开始，否则贴边后会跳回上次松手位置"
    )
    assert "store.controlsPanelOpen" in panel
    assert "setAudioLanguage(option.value)" in panel
    assert "日本語" in panel and "한국어" in panel
    assert 'class="wc-seg" role="group"' in picker
    assert "translate(store.nameLang, 'langGroup')" in picker or 'aria-label="角色名语言"' in panel
    assert "{ value: 'zh' as const, label: '中文', compactLabel: '中' }" in picker
    assert "{ value: 'ja' as const, label: '日本語', compactLabel: '日' }" in picker
    assert "{ value: 'en' as const, label: 'English', compactLabel: 'EN' }" in picker
    assert "store.compactPanelEnabled ? option.compactLabel : option.label" in picker
    assert ':aria-label="option.label"' in picker
    assert '.wc-row.bd2-pick-row>.wc-seg{width:96px!important;margin:0!important;flex:none}' in legacy
    assert 'data-bd2-group-toggle="stage"' in panel
    assert 'data-bd2-group-toggle="sound"' in panel
    assert 'data-bd2-group-toggle="panel"' in panel
    assert "重置悬浮按钮位置" in panel
    reset_line = next(line for line in panel.splitlines() if 'id="bd2-group-panel-6"' in line)
    assert 'data-bd2-group-member="panel"' in reset_line, "重置按钮必须随面板组折叠"
    assert "悬浮按钮自动缩进" in panel
    assert "PixiJS 舞台效果" in panel and "store.pixiStageEnabled" in panel
    assert 'aria-label="PixiJS 舞台效果"' in panel
    assert "Jelosus2/BD2-L2D-Viewer" in panel
    assert "bd2-group-stage-3" in panel
    assert "舞台主题" in panel
    assert "store.stageTheme" in panel
    assert "跟随系统" in panel and "深色墨金" in panel and "浅色纸签" in panel
    assert "store.compactPanelEnabled ? option.compactLabel : option.label" in panel
    assert ':aria-pressed="store.stageTheme === option.value"' in panel
    # Local-only project: drop the redundant local-assets badge.
    assert "本地素材" not in picker
    assert ".bd2-pick-row>.wc-row__label>em" not in legacy

    # Stage/panel controls and raw-percent offset handling.
    assert "角色缩放" in panel and "水平位置" in panel and "垂直位置" in panel
    assert "formatOffsetPercent(store.roleOffsetX)" in panel
    assert "parseOffsetPercent" in panel
    assert "语音音量" in panel
    assert "背景不透明度" not in panel and "面板不透明度" in panel
    assert "formatFractionPercent(store.roleScale)" in panel

    # Compact panel density is opt-in through the WE compactPanel property.
    compact_block = legacy[legacy.index('/* compact control panel density */'):]
    for line in compact_block.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith('/*'):
            assert line.startswith('.wallpaper-root[data-compact-panel="on"] '), (
                f"compact rule must be scoped to enabled state: {line}"
            )
    # Compact mode also tightens non-picker rows: inline sliders, inline segments, switches.
    for class_name in ("wc-row--slider", "wc-row--seg"):
        assert class_name in panel
    for selector in (
        '.wallpaper-root[data-compact-panel="on"] .wc-panel .wc-row.wc-row--slider{',
        '.wallpaper-root[data-compact-panel="on"] .wc-panel .wc-row.wc-row--seg{',
        '.wallpaper-root[data-compact-panel="on"] .wc-panel .wc-row.wc-row--inline{',
    ):
        assert selector in compact_block
    assert "display:contents" in compact_block
    assert "store.compactPanelEnabled" in panel
    assert "Math.min(380" in panel and "Math.min(340" in panel

    # Wallpaper mode hides the upstream viewer toolbar.
    assert 'v-show="!store.wallpaperMode"' in spine

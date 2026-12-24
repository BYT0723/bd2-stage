"""帧率属性：静态/契约测试（真实帧率由 tools/fps_check.py 在真实 GPU 上验证）。"""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"
PROPS = json.loads((ROOT / "project.json").read_text())["general"]["properties"]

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
  const mod = await server.ssrLoadModule('/src/composables/useFpsScheduler.ts')
  assert.equal(mod.normalizeFpsTarget(0), 0)
  assert.equal(mod.normalizeFpsTarget('30'), 30)
  assert.equal(mod.normalizeFpsTarget('60'), 60)
  assert.equal(mod.normalizeFpsTarget('refresh'), 0)
  assert.equal(mod.normalizeFpsTarget('跟随'), 0)
  assert.equal(mod.normalizeFpsTarget('bogus', 60), 60)
  assert.equal(mod.effectiveIdleTarget(30, 60), 30)
  assert.equal(mod.effectiveIdleTarget(60, 30), 30)
  assert.equal(mod.effectiveIdleTarget(0, 30), 30)
  assert.equal(mod.effectiveIdleTarget(30, 0), 0)

  let nextId = 1
  const pending = new Map()
  const fakeWindow = {
    requestAnimationFrame(cb) {
      const id = nextId++
      pending.set(id, cb)
      return id
    },
    cancelAnimationFrame(id) { pending.delete(id) },
    setTimeout,
  }
  let panelVisible = false
  const fakeDoc = {
    hidden: false,
    addEventListener() {},
    querySelector(selector) {
      if (selector !== '.wc-panel' || !panelVisible) return null
      return { getClientRects: () => [{ width: 1 }] }
    },
  }
  let now = 0
  const scheduler = mod.createFpsScheduler(fakeWindow, fakeDoc, () => now)
  assert.equal(scheduler.installed(), false)
  scheduler.set(0, 0)
  assert.equal(scheduler.installed(), false)

  scheduler.set(30, 0)
  assert.equal(scheduler.installed(), true)
  assert.equal(scheduler.get().fps, 30)
  // Without input/panel, idle target 0 applies immediately.
  assert.equal(scheduler.target(), 0)
  scheduler.boost()
  assert.equal(scheduler.target(), 30)
  now = 6000
  assert.equal(scheduler.target(), 0)

  // Idle above active clamps down to active.
  scheduler.set(30, 60)
  now = 7000
  assert.equal(scheduler.target(), 30)

  // Panel open uses the active target; query result is throttled.
  panelVisible = true
  scheduler.set(0, 30)
  now = 8000
  assert.equal(scheduler.target(), 0)
  now = 8400
  assert.equal(scheduler.target(), 0)

  // Queue preserves pending callbacks until the next pacing slot.
  scheduler.set(30, 0)
  now = 10000
  scheduler.boost()
  let calls = 0
  fakeWindow.requestAnimationFrame(() => { calls += 1 })
  let tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10000)
  assert.equal(calls, 1)
  let secondDone = false
  fakeWindow.requestAnimationFrame(() => { secondDone = true })
  tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10016)
  assert.equal(secondDone, false, 'callback should stay queued before next pacing slot')
  tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10034)
  assert.equal(secondDone, true, 'queued callback should run on the pacing slot')
  assert.equal(typeof scheduler.boost, 'function')

  // Back to refresh/refresh: wrapper stays installed with isolated wrapped IDs.
  scheduler.set(0, 0)
  let afterReset = 0
  const wrappedId = fakeWindow.requestAnimationFrame(() => { afterReset += 1 })
  assert.ok(wrappedId < 0, 'wrapped rAF IDs must stay out of the native ID space')
  assert.equal(afterReset, 0)
  tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10050)
  assert.equal(afterReset, 1)

  let canceled = false
  const cancelId = fakeWindow.requestAnimationFrame(() => { canceled = true })
  assert.ok(cancelId < 0)
  fakeWindow.cancelAnimationFrame(cancelId)
  tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10066)
  assert.equal(canceled, false)

  // A native ID from before install cannot cancel a wrapped node.
  let survives = false
  const survivorId = fakeWindow.requestAnimationFrame(() => { survives = true })
  assert.ok(survivorId < 0)
  fakeWindow.cancelAnimationFrame(1)
  tick = Array.from(pending.values())[0]
  pending.clear()
  tick(10082)
  assert.equal(survives, true)

  console.log('fps scheduler PASS')
} finally {
  await server.close()
}
"""


def test_properties_shape():
    assert "fps" in PROPS, "缺活动帧率属性 fps"
    assert "fpsIdle" in PROPS, "缺静止帧率属性 fpsIdle"
    assert PROPS["fps"]["value"] == "refresh", "fps 默认保持跟随显示器（不限制高刷）"
    assert PROPS["fpsIdle"]["value"] == "30", "fpsIdle 默认必须是 30 以启用空闲降帧"
    for name in ("fps", "fpsIdle"):
        p = PROPS[name]
        assert p["type"] == "combo", f"{name} 必须是 combo"
        assert [o["value"] for o in p["options"]] == ["30", "60", "refresh"], \
            f"{name} 选项必须是 30/60/refresh"
    assert "FPS" in PROPS["fps"]["text"], "活动帧率文案缺 FPS"
    assert "Idle" in PROPS["fpsIdle"]["text"], "静止帧率文案缺 Idle FPS"
    idx = [PROPS["fps"]["index"], PROPS["fpsIdle"]["index"]]
    assert len(set(idx)) == 2, "两个属性 index 不得重复"
    orders = [p.get("order") for p in PROPS.values()]
    assert len(orders) == len(set(orders)), "order 不得重复"
    s = (VIEWER / "src" / "composables" / "useFpsScheduler.ts").read_text()
    props = (VIEWER / "src" / "utils" / "wallpaperProperties.ts").read_text()
    main = (VIEWER / "src" / "main.ts").read_text()
    assert "wallpaperPropertyListener" in props, "必须监听 WE 属性下发"
    assert "fpsIdle" in props and "fpsIdle" in main, "属性接线必须读取 fpsIdle"


def test_scheduler_contract():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "fps scheduler PASS" in result.stdout

    s = (VIEWER / "src" / "composables" / "useFpsScheduler.ts").read_text()
    for key in [
        "__bd2Fps", "__bd2FpsBoost", "FPS_IDLE_MS = 5000", "normalizeFpsTarget",
        "cancelAnimationFrame", "queue", "canceled", "nextAt", "refresh",
        "console.warn('[bd2-fps] rAF callback error'", "installed",
        "getClientRects", "visibilitychange", "pointerdown", "wheel", "keydown",
    ]:
        assert key in s, f"缺 {key}"
    assert "fetch(" not in s, "不得联网"
    m = s.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in m and "https://" not in m, "不得有远程请求"


def test_panel_rows():
    panel = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    assert "活动帧率 (FPS)" in panel, "面板缺活动帧率行"
    assert "静止帧率 (Idle FPS)" in panel, "面板缺静止帧率行"
    assert 'data-bd2-fps="active"' in panel and 'data-bd2-fps="idle"' in panel
    assert "bd2-fps-seg" in panel and "bd2-fps-row" in panel
    assert "wc-seg__btn--active" in panel
    assert "跟随" in panel and "store.fps" in panel and "store.fpsIdle" in panel
    main = (VIEWER / "src" / "main.ts").read_text()
    assert "installWallpaperFps" in main and "syncFps" in main


def test_integration():
    main = (VIEWER / "src" / "main.ts").read_text()
    panel = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    assert "installWallpaperFps" in main, "入口必须安装帧率调度器"
    assert "store.fps" in panel and "store.fpsIdle" in panel, "面板必须写入 fps 属性"
    carousel = (VIEWER / "src" / "utils" / "wallpaperCarousel.ts").read_text()
    assert "boostWallpaperFps()" in carousel, "换人 swap 必须调用帧率提速"
    makefile = (ROOT / "Makefile").read_text()
    assert "fpscheck" in makefile, "Makefile 缺 fpscheck 目标"
    probe = ROOT / "tools" / "fps_check.py"
    assert probe.exists(), "缺运行时探针 tools/fps_check.py"
    text = probe.read_text()
    assert "SwiftShader" in text, "探针必须识别软件渲染并 SKIP"
    assert "draws" in text, "探针必须统计真实 WebGL draw 次数"
    assert "bd2-fps.js" not in text and "viewer-build.json" in text, "探针不能依赖已删除的旧脚本"
    assert "帧率" in (ROOT / "README.md").read_text(), "README 功能列表缺帧率说明"

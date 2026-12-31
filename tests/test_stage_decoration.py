"""Stage decoration: foot-anchored reflection and live FPS contracts."""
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
  const reflection = await server.ssrLoadModule('/src/utils/wallpaperReflection.ts')
  const glass = await server.ssrLoadModule('/src/utils/wallpaperGlass.ts')
  assert.deepEqual(reflection.reflectionSampleSize(1920, 1080), { width: 960, height: 540 })
  assert.deepEqual(reflection.reflectionSampleSize(800, 600), { width: 800, height: 600 })
  assert.deepEqual(reflection.reflectionSampleSize(3840, 2160), { width: 960, height: 540 })

  const width = 10
  const height = 10
  const data = new Uint8ClampedArray(width * height * 4)
  for (let y = 0; y <= 6; y++) {
    for (let x = 0; x < width; x++) data[(y * width + x) * 4 + 3] = 255
  }
  // One opaque staff pixel below the feet must not move the anchor.
  data[(7 * width + 4) * 4 + 3] = 255
  assert.equal(reflection.findFootRowFromAlpha(data, width, height), 7)
  assert.equal(reflection.findFootRowFromAlpha(new Uint8ClampedArray(width * height * 4), width, height), 0)
  assert.equal(reflection.findFootRowFromAlpha(new Uint8ClampedArray(0), 0, 0), 0)

  const bottomUp = new Uint8ClampedArray(width * height * 4)
  for (let y = 0; y < height; y++) {
    const src = height - 1 - y
    for (let x = 0; x < width; x++) {
      bottomUp[(y * width + x) * 4 + 3] = data[(src * width + x) * 4 + 3]
    }
  }
  assert.equal(reflection.findFootRowFromAlpha(bottomUp, width, height, true), 7)
  assert.equal(reflection.findFootRowFromAlpha(new Uint8ClampedArray(width * height * 4), width, height, true), 0)

  const geom = reflection.reflectionGeometry(45, 100)
  assert.deepEqual(geom, { footNorm: 0.45, stripNorm: 0.18, stripHeight: 18 })
  assert.deepEqual(reflection.reflectionGeometry(5, 100), { footNorm: 0.05, stripNorm: 0.05, stripHeight: 5 })
  assert.equal(reflection.reflectionGeometry(0, 100), null)
  assert.equal(reflection.reflectionGeometry(50, 0), null)

  assert.deepEqual(reflection.reflectionThemeStyle('ink'), { opacity: 0.23, blurPx: 0.45, saturate: 1 })
  assert.deepEqual(reflection.reflectionThemeStyle('paper'), { opacity: 0.065, blurPx: 2.6, saturate: 0.4 })

  const cadence = (fps, steps) => {
    const interval = 1000 / fps
    let last = 0
    let copies = 0
    let t = 0
    for (const step of steps) {
      t += step
      if (!last || t - last > 1000) last = t
      const result = reflection.reflectionLiveCadence({ elapsed: t - last, interval, tolerance: 1 })
      if (result.due) {
        last += result.advance
        copies++
      }
    }
    return copies
  }
  const frames = Array.from({ length: 60 }, (_, i) => [16.6, 16.5, 16.8, 16.4, 16.9, 16.7][i % 6])
  assert.ok(cadence(30, frames) >= 29 && cadence(30, frames) <= 31)
  assert.ok(cadence(15, frames) >= 14 && cadence(15, frames) <= 16)
  assert.ok(cadence(60, frames) >= 56 && cadence(60, frames) <= 63)
  assert.equal(reflection.REFLECTION_STRIP, 0.18)
  assert.equal(reflection.REFLECTION_RETRIES, 12)
  assert.equal(reflection.REFLECTION_DEFAULT_FPS, 30)
  assert.equal(glass.GLASS_PANEL.radiusPx, 18)
  assert.equal(glass.GLASS_HUD.blurPx, 14)
  const canvasRect = { left: 0, top: 0, right: 1280, bottom: 720 }
  const panel = glass.glassRegionFromRect(
    { left: 900, top: 100, right: 1260, bottom: 700 }, canvasRect, 1280, 720, glass.GLASS_PANEL,
  )
  assert.ok(panel)
  assert.equal(panel.left, 900)
  assert.equal(panel.right, 1260)
  assert.equal(panel.top, 100)
  assert.equal(panel.bottom, 700)
  assert.equal(panel.radiusPx, 18)
  assert.ok(Math.abs(panel.stepX - 18 * glass.GLASS_BLUR_SPREAD / 1280) < 1e-12)
  assert.ok(Math.abs(panel.saturate - 1.12) < 1e-12)
  assert.equal(glass.glassRegionFromRect({ left: 0, top: 0, right: 0, bottom: 20 }, canvasRect, 1280, 720, glass.GLASS_PANEL), null)
  assert.equal(glass.glassRegionFromRect({ left: 0, top: 0, right: 20, bottom: 20 }, canvasRect, 0, 720, glass.GLASS_PANEL), null)
  const shifted = glass.glassRegionFromRect(
    { left: 20, top: 30, right: 220, bottom: 130 }, { left: 10, top: 10, right: 650, bottom: 730 },
    1280, 1440, glass.GLASS_HUD,
  )
  assert.ok(shifted)
  assert.ok(Math.abs(shifted.left - 10 * 1280 / 640) < 1e-9)
  assert.ok(Math.abs(shifted.stepY - 14 * glass.GLASS_BLUR_SPREAD / 1440) < 1e-12)
  console.log('wallpaper decoration PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_decoration_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper decoration PASS" in result.stdout


def test_wallpaper_decoration_contracts():
    util = (VIEWER / "src" / "utils" / "wallpaperReflection.ts").read_text()
    compositor = (VIEWER / "src" / "utils" / "wallpaperCompositor.ts").read_text()
    player = (VIEWER / "src" / "utils" / "wallpaperSpinePlayer.ts").read_text()
    spine = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    store = (VIEWER / "src" / "stores" / "characterStore.ts").read_text()
    css = (VIEWER / "src" / "assets" / "legacy.css").read_text()

    glass = (VIEWER / "src" / "utils" / "wallpaperGlass.ts").read_text()
    assert "backdrop-filter" not in css
    for token in ["GLASS_PANEL", "GLASS_HUD", "glassRegionFromRect", "GLASS_BLUR_SPREAD"]:
        assert token in glass, f"missing glass token: {token}"
    for token in ["uGlass0Rect", "uGlass1Rect", "uGlass0Step", "uGlass0Params", "applyGlass", "blurComposite", "composePixel", "roundedRectMask", "GLASS_PANEL", "GLASS_HUD"]:
        assert token in compositor, f"missing glass compositor token: {token}"

    assert not (VIEWER / "src" / "components" / "WallpaperPetals.vue").exists()
    assert not (VIEWER / "src" / "components" / "WallpaperStageReflection.vue").exists()
    assert "WallpaperPetals" not in spine and "bd2-stage-petals" not in css and "bd2-stage-petal" not in css
    assert "WallpaperStageReflection" not in spine and "bd2-stage-reflection" not in css
    assert "WallpaperStageReflection" not in util

    for token in [
        'REFLECTION_STRIP', 'REFLECTION_RETRIES', 'REFLECTION_RETRY_DELAY',
        'REFLECTION_FPS_TOLERANCE', 'reflectionSampleSize', 'findFootRowFromAlpha',
        'reflectionLiveCadence', 'reflectionGeometry', 'reflectionThemeStyle',
        'REFLECTION_MAX_WIDTH', 'REFLECTION_DELAY', 'REFLECTION_DEFAULT_FPS',
    ]:
        assert token in util, f"missing reflection token: {token}"

    for token in [
        'WallpaperCompositor', 'createFramebuffer', 'createTexture', 'readPixels',
        'data-bd2-reflection', 'reflectionFps', 'reflectionLiveCadence',
        'reflectionThemeStyle', 'reflectionGeometry', 'findFootRowFromAlpha',
        'FRAMEBUFFER', 'webglcontextrestored', 'uReflectionEnabled', 'uOpacity',
        'uSaturate', 'uBlurUv', 'gl.disable(gl.BLEND)', 'uStage', 'uStageEnabled',
        'getStageFrame', 'vec2(uv.x, 1.0 - uv.y)',
    ]:
        assert token in compositor, f"missing compositor token: {token}"
    assert 'drawImage' not in compositor and 'getImageData' not in compositor
    assert 'gl.clear(' not in compositor
    assert 'yTop >= uFootNorm' in compositor and 'yTop <= uFootNorm + uStripNorm' in compositor
    assert 'if (store.controlsPanelOpen)' in compositor and 'if (store.hudVisible)' in compositor, \
        "glass DOM queries must be skipped while panel and HUD are closed"
    assert 'let carouselActive = isCarouselTransitionActive()' in compositor, \
        "carousel transition state must be checked without allocating when idle"
    assert 'endCarouselTransition()\n        carouselActive = false' in compositor, \
        "expired carousel transition must deactivate composite in the same frame"

    for token in [
        'WallpaperCompositor', 'beginFrame', 'endFrame', 'abortFrame',
        'new WallpaperCompositor', 'preserveDrawingBuffer: config.preserveDrawingBuffer',
        'registerSharedStageContext', 'stencil: true', 'wallpaperStageLayer',
    ]:
        assert token in player, f"missing player token: {token}"
    assert "import WallpaperStageReflection" not in spine and "<WallpaperStageReflection" not in spine
    assert "store.stageEntryToken++" in spine
    assert "preserveDrawingBuffer: false" in spine
    assert "if (player) (player as unknown as SpinePlayerInternal).drawFrame(false)\n  carousel.swap" in spine
    assert "stageEntryToken: 0" in store
    assert "installWallpaperSpinePlayer" in spine

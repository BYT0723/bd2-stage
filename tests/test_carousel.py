"""Source carousel transition contracts (WebGL projective card)."""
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
  const carousel = await server.ssrLoadModule('/src/utils/wallpaperCarousel.ts')
  const layer = await server.ssrLoadModule('/src/utils/wallpaperCarouselLayer.ts')
  assert.equal(carousel.CAROUSEL_OUT_MS, 360)
  assert.equal(carousel.CAROUSEL_IN_MS, 460)
  assert.equal(carousel.CAROUSEL_HOLD_MS, 3000)
  assert.equal(carousel.CAROUSEL_ORIGIN, '52% 58%')
  assert.equal(carousel.CAROUSEL_SLIDE, 0.26)
  assert.equal(carousel.CAROUSEL_OUT_SCALE, 0.88)
  assert.equal(carousel.CAROUSEL_IN_SCALE, 0.9)
  assert.equal(carousel.CAROUSEL_BRIGHTNESS, 0.7)
  assert.equal(carousel.CAROUSEL_ORIGIN_X, 0.52)
  assert.equal(carousel.CAROUSEL_ORIGIN_Y, 0.58)
  const close = (actual, expected, eps = 1e-6) => {
    assert.ok(Math.abs(actual - expected) < eps, `${actual} vs ${expected}`)
  }

  const outStart = carousel.carouselOutCard(1, 0)
  assert.ok(outStart)
  close(outStart.offsetX, 0)
  close(outStart.scale, 1)
  close(outStart.opacity, 1)
  close(outStart.brightness, 1)
  const outMid = carousel.carouselOutCard(1, 180)
  assert.ok(outMid)
  assert.ok(outMid.offsetX > 0 && outMid.offsetX <= 0.26)
  assert.ok(outMid.scale < 1 && outMid.scale >= 0.88)
  assert.ok(outMid.opacity >= 0 && outMid.opacity <= 1)
  assert.ok(outMid.brightness >= 0.7 && outMid.brightness <= 1)
  const outMirror = carousel.carouselOutCard(-1, 180)
  assert.ok(outMirror)
  close(outMirror.offsetX, -outMid.offsetX)
  assert.equal(carousel.carouselOutCard(1, 360), null)
  assert.equal(carousel.carouselOutCard(1, -1), null)

  const inStart = carousel.carouselInCard(1, 0)
  assert.ok(inStart)
  close(inStart.offsetX, -0.26)
  close(inStart.scale, 0.9)
  close(inStart.opacity, 0)
  close(inStart.brightness, 0.7)
  const inMid = carousel.carouselInCard(1, 230)
  assert.ok(inMid)
  assert.ok(inMid.offsetX > -0.26 && inMid.offsetX < 0)
  assert.ok(inMid.scale > 0.9 && inMid.scale <= 1)
  assert.ok(inMid.opacity > 0 && inMid.opacity <= 1)
  assert.ok(inMid.brightness > 0.7 && inMid.brightness <= 1)
  assert.equal(carousel.carouselInCard(1, 460), null)

  assert.equal(layer.isCarouselTransitionActive(), false)
  layer.beginCarouselTransition(1, 100)
  assert.equal(layer.isCarouselTransitionActive(), true)
  assert.equal(layer.getCarouselTransition().outStart, 100)
  layer.beginCarouselEnter(320)
  assert.equal(layer.getCarouselTransition().inStart, 320)
  layer.beginCarouselEnter(500)
  assert.equal(layer.getCarouselTransition().inStart, 320)

  globalThis.window = { matchMedia: () => ({ matches: false }) }
  globalThis.Element = { prototype: { animate() {} } }
  const controller = carousel.createWallpaperCarousel()
  const wrapper = { querySelector: () => null }
  controller.swap(wrapper)
  assert.equal(controller.pending, true)
  assert.equal(layer.isCarouselTransitionActive(), true)
  const activeDir = controller.direction
  assert.ok(activeDir === -1 || activeDir === 1)
  controller.enter()
  assert.equal(controller.pending, false)
  assert.notEqual(layer.getCarouselTransition().inStart, null)
  controller.reveal()
  assert.equal(layer.isCarouselTransitionActive(), false)
  controller.swap(null)
  assert.equal(controller.pending, false)
  controller.swap(wrapper)
  controller.reset()
  assert.equal(controller.pending, false)
  assert.equal(layer.isCarouselTransitionActive(), false)
  controller.swap(wrapper)
  controller.destroy()
  assert.equal(controller.pending, false)
  assert.equal(layer.isCarouselTransitionActive(), false)
  console.log('wallpaper carousel PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_carousel_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper carousel PASS" in result.stdout


def test_wallpaper_carousel_contracts():
    carousel = (VIEWER / "src" / "utils" / "wallpaperCarousel.ts").read_text()
    layer = (VIEWER / "src" / "utils" / "wallpaperCarouselLayer.ts").read_text()
    compositor = (VIEWER / "src" / "utils" / "wallpaperCompositor.ts").read_text()
    player = (VIEWER / "src" / "utils" / "wallpaperSpinePlayer.ts").read_text()
    viewer = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()

    for token in [
        'boostWallpaperFps()', 'prefers-reduced-motion', 'CAROUSEL_HOLD_MS',
        'CAROUSEL_OUT_MS', 'CAROUSEL_IN_MS', 'CAROUSEL_ORIGIN', 'CAROUSEL_ORIGIN_X',
        'CAROUSEL_ORIGIN_Y', 'CAROUSEL_SLIDE', 'CAROUSEL_OUT_SCALE', 'CAROUSEL_IN_SCALE',
        'CAROUSEL_BRIGHTNESS', 'cubicBezier',
        'Element.prototype.animate', 'Math.random() < 0.5 ? -1 : 1',
        'setTimeout', 'clearTimeout', 'restoreHit', 'lockHit',
        '.character-hit-layer', 'offsetX', 'carouselOutCard',
        'carouselInCard', 'beginCarouselTransition', 'beginCarouselEnter',
        'endCarouselTransition', 'state.pending = false', 'hitTimer', 'CAROUSEL_IN_MS',
    ]:
        assert token in carousel, f"missing carousel token: {token}"
    for token in [
        'beginCarouselTransition', 'beginCarouselEnter', 'endCarouselTransition',
        'isCarouselTransitionActive', 'getCarouselTransition', 'setCarouselSnapshot',
        'getCarouselSnapshot', 'releaseCarouselSnapshot', 'deleteFramebuffer', 'deleteTexture',
    ]:
        assert token in layer, f"missing carousel layer token: {token}"
    for token in [
        'uCarouselActive', 'uCarouselOldTransform', 'uCarouselNewTransform',
        'uCarouselOldParams', 'uCarouselNewParams', 'uCarousel', 'carouselCard', 'overCard',
        'transform.xy', 'transform.z', 'carouselOutCard', 'carouselInCard',
        'captureCarouselScene', 'setCarouselSnapshot', 'endCarouselTransition',
    ]:
        assert token in compositor, f"missing compositor token: {token}"
    assert 'getCarouselSnapshot' in compositor and 'CAROUSEL_IN_MS' in compositor
    assert 'captureWallpaperCarouselScene' in player
    assert "Object.defineProperty(canvas, 'width'" in player
    assert "delete (canvas as unknown as Record<string, unknown>).width" in player
    assert 'isCarouselTransitionActive()' in player
    assert 'captureCarouselScene()' in player

    assert 'rotateY' not in carousel and 'perspective(' not in carousel
    assert 'carouselCardMatrix' not in carousel and 'invert3' not in carousel
    assert 'uCarouselOldInv' not in compositor and 'mat3' not in compositor
    assert '__bd2Carousel' not in carousel
    assert 'bd2-carousel-out' not in carousel
    assert 'drawImage' not in carousel
    assert 'window.__bd2Carousel' not in viewer and '__bd2CarouselSwap' not in viewer and '__bd2CarouselEnter' not in viewer
    assert 'import { createWallpaperCarousel }' in viewer
    assert 'import { captureWallpaperCarouselScene' in viewer
    assert 'const carousel = createWallpaperCarousel()' in viewer
    assert 'carousel.swap(viewerWrapper.value)' in viewer
    assert 'if (player) captureWallpaperCarouselScene(player)' in viewer
    assert '\n  resetComposite()\n  store.animationCategory = \'character\'' in viewer
    assert 'carousel.enter()' in viewer
    assert 'carousel.destroy()' in viewer

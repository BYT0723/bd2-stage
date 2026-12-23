"""Source carousel transition contracts (Task 8)."""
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
  assert.equal(carousel.CAROUSEL_OUT_MS, 420)
  assert.equal(carousel.CAROUSEL_IN_MS, 560)
  assert.equal(carousel.CAROUSEL_HOLD_MS, 3000)
  assert.equal(carousel.CAROUSEL_ORIGIN, '52% 58%')
  assert.match(carousel.carouselPose(1, 0), /perspective\(1600px\)/)
  assert.match(carousel.carouselPose(1, 0), /rotateY\(0deg\)/)
  assert.match(carousel.carouselPose(-1, 1), /translateX\(-26%\)/)
  assert.match(carousel.carouselPose(-1, 1), /rotateY\(62deg\)/)
  assert.match(carousel.carouselPose(1, 1), /scale\(0\.82\)/)

  const out = carousel.carouselOutFrames(1)
  assert.equal(out[0].opacity, 1)
  assert.equal(out[3 - 1].opacity, 0)
  assert.match(out[2].transform, /rotateY\(62deg\)/)
  const inn = carousel.carouselInFrames(1)
  assert.equal(inn[0].opacity, 0.6)
  assert.match(inn[0].transform, /translateX\(26%\)/)
  assert.match(inn[2].transform, /rotateY\(0deg\)/)

  const controller = carousel.createWallpaperCarousel()
  controller.swap(null)
  assert.equal(controller.pending, false)
  controller.enter()
  controller.reveal()
  controller.reset()
  controller.destroy()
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
    viewer = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()

    for token in [
        'boostWallpaperFps()', 'prefers-reduced-motion', 'CAROUSEL_HOLD_MS',
        'CAROUSEL_OUT_MS', 'CAROUSEL_IN_MS', 'CAROUSEL_ORIGIN', 'cubic-bezier',
        'Element.prototype.animate', 'Math.random() < 0.5 ? -1 : 1',
        'setTimeout', 'clearTimeout', 'requestAnimationFrame', 'cancelAnimationFrame' if False else 'cancelAnimation',
        'releaseSnapshot', 'removeOverlay', 'restoreContainer', 'restoreHit',
        'lockHit', '.character-hit-layer', 'canvas.spine-player-canvas',
        'bd2-carousel-out', 'width = 0', 'height = 0', 'focus' if False else 'drawImage',
        'aria-hidden', 'backfaceVisibility', 'willChange', 'state.pending = false',
    ]:
        assert token in carousel, f"missing carousel token: {token}"
    assert '__bd2Carousel' not in carousel
    assert 'window.__bd2Carousel' not in viewer and '__bd2CarouselSwap' not in viewer and '__bd2CarouselEnter' not in viewer
    assert 'import { createWallpaperCarousel }' in viewer
    assert 'const carousel = createWallpaperCarousel()' in viewer
    assert 'carousel.swap(viewerWrapper.value)' in viewer
    assert '\n  resetComposite()\n  store.animationCategory = \'character\'' in viewer
    assert 'carousel.enter()' in viewer
    assert 'carousel.destroy()' in viewer

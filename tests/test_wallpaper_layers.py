"""Wallpaper core layers, audio, and rendering contracts (Task 4)."""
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
  const layers = await server.ssrLoadModule('/src/utils/wallpaperLayers.ts')
  const controls = await server.ssrLoadModule('/src/utils/wallpaperControls.ts')
  assert.equal(controls.BALL_DOCK_VISIBLE_WIDTH, 24)
  assert.equal(controls.BALL_HOVER_WIDTH, 34)
  assert.equal(controls.BALL_EXPANDED_WIDTH, 70)
  assert.deepEqual(controls.defaultBallPosition(1440, 900, false), { x: 1382, y: 421, side: 'right' })
  assert.deepEqual(controls.defaultBallPosition(1440, 900, true), { x: 1416, y: 421, side: 'right' })
  assert.deepEqual(controls.clampBallPosition(2000, 999, 1440, 900, false), { x: 1382, y: 838 })
  assert.deepEqual(controls.clampBallPosition(-2000, -10, 1440, 900, true), { x: -34, y: 4 })
  assert.deepEqual(controls.clampBallPosition(-5, 100, 40, 40, false), { x: 0, y: 4 })
  assert.equal(controls.formatOffsetPercent(5), '5')
  assert.equal(controls.formatOffsetPercent(-2.5), '-2.5')
  assert.equal(controls.parseOffsetPercent('5%'), 5)
  assert.equal(controls.parseOffsetPercent(99), 50)
  assert.equal(controls.parseOffsetPercent('oops'), null)
  const base = {
    customBackgroundImage: './backgrounds/bd2-starlit-vault-2560x1440.jpg',
    customBackgroundVideo: '',
    customForegroundImage: './backgrounds/fg.png',
    customForegroundVideo: '',
    backgroundColor: '#ffffff',
    bgOpacity: 1,
    roleScale: 1,
    roleOffsetX: 0,
    roleOffsetY: 0,
    shadowOffsetX: 0,
    shadowOffsetY: 0,
    shadowScale: 100,
    foregroundOpacity: 0.45,
  }
  assert.equal(layers.backgroundImageSource(base), base.customBackgroundImage)
  assert.equal(layers.backgroundVideoSource(base), '')
  assert.equal(layers.foregroundImageSource(base), base.customForegroundImage)
  assert.equal(layers.foregroundVideoSource(base), '')

  const videoInImageSlot = {
    ...base,
    customBackgroundImage: './clip.WEBM?x=1',
    customForegroundImage: './clip.mp4',
  }
  assert.equal(layers.backgroundImageSource(videoInImageSlot), null)
  assert.equal(layers.backgroundVideoSource(videoInImageSlot), './clip.WEBM?x=1')
  assert.equal(layers.foregroundImageSource(videoInImageSlot), null)
  assert.equal(layers.foregroundVideoSource(videoInImageSlot), './clip.mp4')

  const explicitVideo = {
    ...base,
    customBackgroundImage: './stale.jpg',
    customBackgroundVideo: './bg.webm',
    customForegroundImage: './stale.png',
    customForegroundVideo: './fg.mp4',
  }
  assert.equal(layers.backgroundVideoSource(explicitVideo), './bg.webm')
  assert.equal(layers.foregroundVideoSource(explicitVideo), './fg.mp4')

  const geom = layers.computeShadowGeometry({
    roleScale: 0.8,
    roleOffsetX: 5,
    roleOffsetY: -5,
    shadowOffsetX: -1,
    shadowOffsetY: -4,
    shadowScale: 100,
  })
  assert.ok(Math.abs(geom.cx - 45.6) < 1e-9)
  assert.ok(Math.abs(geom.cy - 90.5) < 1e-9)
  assert.ok(Math.abs(geom.width - 18.8) < 1e-9)
  assert.ok(Math.abs(geom.height - 4.96) < 1e-9)
  const big = layers.computeShadowGeometry({
    roleScale: 1,
    roleOffsetX: 0,
    roleOffsetY: 0,
    shadowOffsetX: 0,
    shadowOffsetY: 0,
    shadowScale: 999,
  })
  assert.equal(big.width, 47)
  assert.equal(big.height, 12.4)

  const bgStyle = layers.createBackgroundLayerStyle({ ...base, backgroundColor: '#abc', bgOpacity: 0.5 })
  assert.equal(bgStyle.backgroundColor, 'rgba(170, 187, 204, 0.5)')
  const badColor = layers.createBackgroundLayerStyle({ ...base, backgroundColor: 'bad' })
  assert.equal(badColor.backgroundColor, 'rgba(255, 255, 255, 1)')

  const shadow = layers.createShadowStyle(base)
  assert.equal(shadow.zIndex, 5)
  assert.equal(shadow.pointerEvents, 'none')
  assert.match(String(shadow.background), /radial-gradient\(closest-side,rgba\(0,0,0,\.75\)/)

  const light = layers.createForegroundLightStyle({ ...base, foregroundOpacity: 0.8 }, './fg.png')
  assert.equal(light.zIndex, 20)
  assert.equal(light.mixBlendMode, 'screen')
  assert.equal(light.opacity, '0.80')
  assert.equal(light.backgroundImage, 'url("./fg.png")')
  assert.match(String(light.maskImage), /radial-gradient\(ellipse 23\.5% 6\.2% at 52% 94\.5%/)
  assert.equal(light.webkitMaskImage, light.maskImage)
  assert.equal(layers.createForegroundLightStyle(base, null).backgroundImage, 'none')

  assert.equal(layers.normalizeAudioVolume(0.35), 0.35)
  assert.equal(layers.normalizeAudioVolume(2), 1)
  assert.equal(layers.normalizeAudioVolume(Number.NaN), 0)

  console.log('wallpaper layers PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_layers_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper layers PASS" in result.stdout


def test_wallpaper_viewer_core_contracts():
    viewer = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    player = (VIEWER / "src" / "utils" / "wallpaperSpinePlayer.ts").read_text()

    # Background/foreground layers and media.
    assert 'class="absolute inset-0 overflow-hidden bd2-bg-layer"' in viewer
    assert 'class="bd2-bg-video"' in viewer
    assert 'class="bd2-fg-shadow"' in viewer
    assert 'class="bd2-fg-light"' in viewer
    assert 'class="bd2-fg-video"' in viewer
    assert 'class="character-hit-layer' in viewer

    # Shadow + light geometry, stack order, mask and video fallback.
    assert "createShadowStyle" in viewer
    assert "createForegroundLightStyle" in viewer
    assert "onBackgroundVideoError" in viewer
    assert "onForegroundVideoError" in viewer
    # Extensionless HTTP media (xwallpaperd alias URLs) must be probed before
    # rendering as an image; WebKit OOMs when <img> receives video bytes.
    assert "needsMediaTypeProbe" in viewer and "probeMediaKind" in viewer
    assert "syncBackgroundSource" in viewer and "syncForegroundSource" in viewer
    assert "watch(requestedBackgroundVideo" in viewer
    assert "watch(requestedForegroundVideo" in viewer
    assert "probedBackgroundVideo" in viewer and "probedForegroundVideo" in viewer
    assert "probeMediaKind(src)" in viewer
    prefs_ts = (VIEWER / "src" / "utils" / "wallpaperPrefs.ts").read_text()
    assert "method: 'HEAD'" in prefs_ts
    assert "mediaKindCache" in prefs_ts

    # Audio pool reuses three elements, preload none, property listeners.
    assert "characterAudioPoolCache" in viewer
    assert "audio.preload = 'none'" in viewer
    assert "audio.onended =" in viewer
    assert "audio.onerror =" in viewer
    assert "audio.load()" not in viewer
    assert "normalizeAudioVolume(store.volume)" in viewer
    assert "watch(() => store.volume" in viewer

    # WebGL canvas/context reuse and perf settings.
    assert "__bd2SpineCanvas" in player
    assert "antialias: false" in player
    assert "depth: false" in player
    assert "preserveDrawingBuffer: config.preserveDrawingBuffer" in player
    assert "installWallpaperSpinePlayer()" in viewer

    # Lazy overlay canvas, camera role transform/resize, pointer events, hooks.
    assert "if (!store.selectedLayerName || !store.layerSelectionEnabled)" in viewer
    assert "hidden.width = 0" in viewer
    assert "function applyRoleTransform" in viewer
    assert "manualCamera.screenToWorld(new Vector3(0, 0, 0)" in viewer
    assert "store.roleScale" in viewer and "store.roleOffsetX" in viewer
    assert "window.addEventListener('resize', handleWindowResize)" in viewer
    assert "window.removeEventListener('resize', handleWindowResize)" in viewer
    selected_watcher = viewer[
        viewer.index('watch(() => store.selectedCharacterId'):
        viewer.index('watch(() => store.animationCategory')
    ]
    assert 'stopCharacterAudio()' in selected_watcher
    assert selected_watcher.index('stopCharacterAudio()') < selected_watcher.index('void load()')
    assert "store.wallpaperMode" in viewer
    assert "updateCanvasPointerEvents()" in viewer
    assert "createWallpaperCarousel" in viewer
    assert "carousel.swap(" in viewer and "carousel.enter()" in viewer
    assert "__bd2CarouselSwap" not in viewer and "__bd2CarouselEnter" not in viewer
    assert 'v-show="!showingMobileOverlay && !store.wallpaperMode"' in viewer, \
        "wallpaper mode must hide the upstream timeline seek bar"
    assert ".bd2-bg-video" in viewer and ".bd2-fg-video" in viewer

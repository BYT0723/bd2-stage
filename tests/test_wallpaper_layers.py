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

  assert.equal(layers.normalizeAudioVolume(0.35), 0.35)
  assert.equal(layers.normalizeAudioVolume(2), 1)
  assert.equal(layers.normalizeAudioVolume(Number.NaN), 0)
  assert.equal(layers.backgroundImageSource, undefined)
  assert.equal(layers.createShadowStyle, undefined)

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
    prefs_ts = (VIEWER / "src" / "utils" / "wallpaperPrefs.ts").read_text()
    layers_ts = (VIEWER / "src" / "utils" / "wallpaperLayers.ts").read_text()
    sidebar = (VIEWER / "src" / "components" / "AnimationSideBar.vue").read_text()

    # Procedural stage mount and removal of old background/foreground layers.
    assert "<WallpaperPixiStage" in viewer
    assert 'class="character-hit-layer' in viewer
    for token in [
        "bd2-bg-layer", "bd2-bg-video", "bd2-fg-shadow", "bd2-fg-light", "bd2-fg-video",
        "bg-editable", "backgroundOverlayRef", "backgroundImageWrapperRef", "BgEditIcon",
        "editingBackground", "toggleBackgroundEditing", "syncBackgroundSource", "syncForegroundSource",
        "needsMediaTypeProbe", "probeMediaKind", "onBackgroundVideoError", "onForegroundVideoError",
        "probedBackgroundVideo", "probedForegroundVideo", "drawBackgroundOntoContext",
    ]:
        assert token not in viewer, f"legacy background token still in SpineViewer: {token}"
    for token in ["BG Color", "onColorChange", "colorInput", "store.backgroundColor"]:
        assert token not in sidebar, f"legacy background control still in AnimationSideBar: {token}"
    for token in [
        "createShadowStyle", "createForegroundLightStyle", "computeShadowGeometry",
        "createBackgroundLayerStyle", "backgroundImageSource", "foregroundImageSource",
    ]:
        assert token not in layers_ts, f"legacy layer helper still present: {token}"
    for token in [
        "method: 'HEAD'", "mediaKindCache", "DEFAULT_BACKGROUND_LIGHT", "DEFAULT_BACKGROUND_DARK",
        "customBackgroundImage", "customForegroundImage", "bgOpacity", "foregroundOpacity", "shadowScale",
    ]:
        assert token not in prefs_ts, f"legacy pref token still present: {token}"

    # Audio pool reuses three elements, preload none, property listeners.
    assert "characterAudioPoolCache" in viewer
    assert "audio.preload = 'none'" in viewer
    assert "audio.onended =" in viewer
    assert "audio.onerror =" in viewer
    assert "audio.load()" not in viewer
    assert "normalizeAudioVolume(store.volume)" in viewer
    assert "watch(() => store.volume" in viewer
    assert "character.audioFiles" in viewer
    assert "audioName}_${index}.webm" not in viewer
    assert "scale: char.parseScale" not in viewer

    # Audio playback guards rapid clicks and retries transient play rejections.
    play_audio = viewer[
        viewer.index("function playNextCharacterAudio"):
        viewer.index("function canTriggerCharacterMotion")
    ]
    assert "CHARACTER_AUDIO_PLAY_RETRIES" in viewer
    assert "characterAudioPlaySequence" in viewer
    assert "clearTimeout" in viewer
    assert "setTimeout" in play_audio
    assert "audio.play()" in play_audio
    assert ".catch(" in play_audio
    assert "console.warn" in play_audio
    assert "语音播放失败" in play_audio
    assert "error.name" in play_audio and "error.message" in play_audio
    assert "sequence !== characterAudioPlaySequence" in play_audio
    assert "if (sequence !== characterAudioPlaySequence) return" in play_audio
    assert "if (sequence !== characterAudioPlaySequence || activeCharacterAudio !== audio) return" in play_audio
    assert "attempt < CHARACTER_AUDIO_PLAY_RETRIES" in play_audio
    assert "activeCharacterAudio !== audio" in play_audio
    assert "CHARACTER_AUDIO_PLAY_TIMEOUT_MS" in play_audio
    assert "播放超时" in play_audio
    assert "reloadCharacterAudioElement" in play_audio
    assert "removeAttribute('src')" in play_audio
    assert "characterAudioPlayTimeout === timer" in play_audio
    stop_audio = viewer[
        viewer.index("function stopCharacterAudio"):
        viewer.index("function clearCharacterAudioPool")
    ]
    assert "cancelCharacterAudioPlay()" in stop_audio

    # WebGL canvas/context reuse and perf settings.
    assert "__bd2SpineCanvas" in player
    assert "antialias: false" in player
    assert "depth: false" in player
    assert "stencil: true" in player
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
    assert "if (!store.wallpaperMode) progress.value = value" in viewer, \
        "hidden seek progress must not trigger Vue updates in wallpaper mode"
    assert "if (hasHiddenLayers) applyLayerVisibility(player?.skeleton ?? null)" in viewer, \
        "per-frame layer visibility scan must skip when no base layers are hidden"

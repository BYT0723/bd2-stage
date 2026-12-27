"""Stage decoration: petals, foot-anchored reflection, and live FPS contracts (Task 11)."""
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
    petals = (VIEWER / "src" / "components" / "WallpaperPetals.vue").read_text()
    reflection = (VIEWER / "src" / "components" / "WallpaperStageReflection.vue").read_text()
    util = (VIEWER / "src" / "utils" / "wallpaperReflection.ts").read_text()
    spine = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    store = (VIEWER / "src" / "stores" / "characterStore.ts").read_text()
    reduced = (VIEWER / "src" / "composables" / "useReducedMotion.ts").read_text()
    css = (VIEWER / "src" / "assets" / "legacy.css").read_text()

    for token in [
        'PETAL_COUNT = 16', 'fire', 'water', 'wind', 'light', 'dark', 'none',
        'store.petalsEnabled', 'useReducedMotion', 'data-bd2-element',
        'class="bd2-stage-petals"', 'class="bd2-stage-petal"',
        '--bd2-duration', '--bd2-delay', '--bd2-drift', '--bd2-drift-half',
        'aria-hidden="true"',
    ]:
        assert token in petals, f"missing petal token: {token}"

    for token in [
        'class="bd2-stage-reflection"', 'aria-hidden="true"',
        'REFLECTION_STRIP', 'REFLECTION_RETRIES', 'REFLECTION_RETRY_DELAY',
        'REFLECTION_FPS_TOLERANCE', 'reflectionSampleSize', 'findFootRowFromAlpha',
        'reflectionLiveCadence', 'MAX_WIDTH', 'offsetWidth', 'offsetHeight',
        'offsetLeft', 'offsetTop', 'getBoundingClientRect', 'getImageData',
        'drawImage', 'off\\.18' if False else 'REFLECTION_STRIP',
        'MutationObserver', 'requestAnimationFrame', 'cancelAnimationFrame',
        'document.visibilityState', 'stageEntryToken', 'store.reflectionFps',
        'reflectionInterval', 'prefers-reduced-motion' if False else 'useReducedMotion',
        'hideReflection', 'scheduleReflection', 'retryReflection',
    ]:
        assert token in reflection or token in util, f"missing reflection token: {token}"
    assert reflection.count('getImageData') == 1
    assert 'getImageData' not in reflection[reflection.index('function drawLiveReflection'):reflection.index('function liveTick')]
    for token in ['function liveAllowed', 'function releaseSample', "document.addEventListener('visibilitychange'", 'sample.width = 0', 'sample.height = 0']:
        assert token in reflection, f"missing reflection loop token: {token}"
    assert 'if (!liveAllowed())' in reflection
    assert 'useReducedMotion' in reduced and "prefers-reduced-motion: reduce" in reduced
    assert "import WallpaperPetals" in spine and "<WallpaperPetals" in spine
    assert "import WallpaperStageReflection" in spine and "<WallpaperStageReflection" in spine
    assert "store.stageEntryToken++" in spine
    assert "stageEntryToken: 0" in store
    assert ".bd2-stage-petals" in css and ".bd2-stage-reflection" in css
    assert "data-bd2-element" in css and "prefers-reduced-motion" in css
    scoped = '.wallpaper-root[data-stage-theme="paper"]'
    assert f'{scoped} .bd2-stage-reflection{{opacity:.065;filter:blur(2.6px) saturate(.4)}}' in css
    assert f'{scoped} .bd2-stage-petals{{' in css
    assert f'{scoped} .bd2-stage-petals[data-bd2-element="fire"]{{' in css
    assert f'{scoped} .bd2-stage-petals[data-bd2-element="dark"]{{' in css
    assert f'{scoped} .bd2-stage-petals .bd2-stage-petal{{box-shadow:0 1px 3px rgba(90,60,30,.18)}}' in css
    assert "mix-blend-mode:normal" in css[css.index(scoped):]

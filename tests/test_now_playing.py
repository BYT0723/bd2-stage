"""Source media HUD, clock, and audio spectrum contracts (Task 10)."""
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
  const hud = await server.ssrLoadModule('/src/utils/mediaHud.ts')

  assert.equal(hud.safeMediaText('  Dreaming  '), 'Dreaming')
  assert.equal(hud.safeMediaText(123), '')
  assert.equal(hud.safeMediaText('x'.repeat(200)).length, 160)

  assert.equal(hud.safeThumbnail('data:image/png;base64,AAAA'), 'data:image/png;base64,AAAA')
  assert.equal(hud.safeThumbnail('data:image/png;base64,AA AA'), 'data:image/png;base64,AAAA')
  assert.equal(hud.safeThumbnail('A'.repeat(240)), 'data:image/png;base64,' + 'A'.repeat(240))
  assert.equal(hud.safeThumbnail('https://example.invalid/cover.jpg'), '')
  assert.equal(hud.safeThumbnail('javascript:alert(1)'), '')
  assert.equal(hud.safeThumbnail('data:text/html;base64,AAAA'), '')
  assert.equal(hud.safeThumbnail('A'.repeat(4 * 1024 * 1024 + 1)), '')

  assert.equal(hud.parseHudToggle({ value: 'on' }), true)
  assert.equal(hud.parseHudToggle('show'), true)
  assert.equal(hud.parseHudToggle({ value: 'off' }), false)
  assert.equal(hud.parseHudToggle(undefined), false)

  assert.equal(hud.isOwnMediaEvent({ title: 'Dreaming in Pink' }), false)
  assert.equal(hud.isOwnMediaEvent({ title: 'Brown Dust 2 L2D Viewer' }), true)
  assert.equal(hud.isOwnMediaEvent({ title: 'Brown Dust 2 · Gilded Stage' }), true)
  assert.equal(hud.isOwnMediaEvent({ title: 'Brown Dust 2 L2D Viewer', artist: 'Someone' }), false)
  assert.equal(hud.isOwnMediaEvent({ title: 'Brown Dust 2 L2D Viewer', artist: 'Someone' }, { ownAudioActive: true }), true)
  assert.equal(hud.isOwnMediaEvent({ title: 'Anything' }, { ownAudioActive: true }), false)

  assert.deepEqual(hud.parseMediaEvent({ title: 'Dreaming in Pink', artist: 'Synthwave', albumTitle: 'After Hours' }), {
    hasMedia: true, title: 'Dreaming in Pink', details: 'Synthwave · After Hours',
  })
  assert.deepEqual(hud.parseMediaEvent({ artist: 'Only Artist' }), {
    hasMedia: true, title: 'Untitled', details: 'Only Artist',
  })
  assert.deepEqual(hud.parseMediaEvent({ title: '', artist: '' }), {
    hasMedia: false, title: '', details: '',
  })

  const fixed = new Date(2025, 10, 26, 22, 37, 8)
  assert.deepEqual(hud.formatClock(fixed), { time: '22:37', date: '2025.11.26 Wed' })

  function solid(r, g, b) {
    const data = new Uint8ClampedArray(4 * 4 * 4)
    for (let i = 0; i < data.length; i += 4) {
      data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255
    }
    return data
  }
  const red = hud.paletteFromPixels(solid(220, 40, 50), 4, 4)
  assert.ok(red)
  assert.match(red.dark, /^#[0-9a-f]{6}$/)
  assert.match(red.paper, /^#[0-9a-f]{6}$/)
  assert.equal(red.spectrum.darkBar, red.dark)
  assert.equal(red.spectrum.paperBar, red.paper)
  assert.ok(red.spectrum.darkBaseline.startsWith('rgba('))
  assert.equal(hud.paletteFromPixels(solid(128, 128, 128), 4, 4), null)
  assert.equal(hud.paletteFromPixels(new Uint8ClampedArray(0), 0, 0), null)
  const vars = hud.paletteCssVariables(red)
  assert.equal(vars['--bd2-hud-accent'], red.dark)
  assert.equal(vars['--bd2-hud-accent-paper'], red.paper)
  assert.equal(hud.paletteCssVariables(null)['--bd2-hud-accent'], '')
  console.log('wallpaper hud PASS')
} finally {
  await server.close()
}
"""


def test_now_playing_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper hud PASS" in result.stdout


def test_now_playing_contracts():
    hud = (VIEWER / "src" / "utils" / "mediaHud.ts").read_text()
    component = (VIEWER / "src" / "components" / "WallpaperMediaHud.vue").read_text()
    app = (VIEWER / "src" / "App.vue").read_text()
    gate = (VIEWER / "src" / "composables" / "useOwnAudioGate.ts").read_text()

    for token in [
        'safeMediaText', 'safeThumbnail', 'isOwnMediaEvent', 'parseMediaEvent',
        'paletteFromPixels', 'HUD_PALETTE_VARS', '4 * 1024 * 1024',
        "album || subTitle || genre", 'rgba(', 'paletteCssVariables',
    ]:
        assert token in hud, f"missing hud utility token: {token}"

    for token in [
        'class="bd2-now-playing"', 'class="bd2-now-playing-cover"',
        'class="bd2-now-playing-art"', 'class="bd2-now-playing-fallback"',
        'class="bd2-now-playing-title"', 'class="bd2-now-playing-details"',
        'role="status"', 'aria-live="polite"', 'class="bd2-clock"',
        'role="timer"', 'aria-label="Local clock"', 'class="bd2-clock-rule"',
        'class="bd2-clock-time"', 'class="bd2-clock-date"',
        'WallpaperAudioSpectrum', 'wallpaperRegisterMediaPropertiesListener',
        'wallpaperRegisterMediaThumbnailListener', 'installOwnAudioGate()',
        'window.__bd2HudPaletteFromPixels' if False else '__bd2HudPaletteFromPixels', '__bd2PaperTheme',
        'setInterval', 'clearInterval', 'safeThumbnail', 'paletteCssVariables',
        'hasMediaApi', 'hudVisible.value && hasMedia.value', 'document.title',
    ]:
        assert token in component, f"missing media HUD token: {token}"
    assert 'v-html' not in component and 'innerHTML' not in component

    assert 'HTMLMediaElement' in gate and '__bd2OwnAudioActive' in gate
    assert 'installOwnAudioGate' in gate and "addEventListener(name" in gate
    assert '<WallpaperMediaHud' in app
    assert 'WallpaperMediaHud' in app

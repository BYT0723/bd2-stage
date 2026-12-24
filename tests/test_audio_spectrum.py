"""Source audio spectrum behavior and component contracts."""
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
  const spectrum = await server.ssrLoadModule('/src/utils/audioSpectrum.ts')
  assert.equal(spectrum.SPECTRUM_BAND_COUNT, 64)
  assert.equal(spectrum.SPECTRUM_DECAY, 0.82)
  assert.equal(spectrum.SPECTRUM_MAX_WIDTH, 320)
  assert.equal(spectrum.isValidAudioSamples([0.5]), false)
  assert.equal(spectrum.isValidAudioSamples(new Array(128).fill(0)), true)
  assert.equal(spectrum.isValidAudioSamples(null), false)

  const levels = new Array(64).fill(0)
  const samples = new Array(128).fill(0)
  samples[0] = 0.8
  samples[64] = 0.3
  spectrum.updateSpectrumLevels(levels, samples, false)
  assert.ok(Math.abs(levels[0] - 0.8) < 1e-9)
  assert.equal(levels[1], 0)
  // Malformed samples are ignored rather than throwing.
  spectrum.updateSpectrumLevels(levels, [0.5], false)
  assert.ok(Math.abs(levels[0] - 0.8) < 1e-9)
  // Own voice audio still allows decay but does not take new samples.
  spectrum.updateSpectrumLevels(levels, sampleLoud(), true)
  assert.ok(Math.abs(levels[0] - 0.8 * 0.82) < 1e-9)
  spectrum.updateSpectrumLevels(levels, sampleLoud(), false)
  assert.ok(Math.abs(levels[0] - 1) < 1e-9)
  assert.ok(Math.abs(levels[64 - 1] - 0) < 1e-9)

  function sampleLoud() {
    const loud = new Array(128).fill(0)
    loud[0] = 1
    loud[64] = 1
    return loud
  }
  const dark = spectrum.spectrumColors(false, null)
  assert.equal(dark.bars, '#e7bf8f')
  assert.match(dark.line, /rgba\(217, 178, 106/)
  const light = spectrum.spectrumColors(true, null)
  assert.equal(light.bars, '#9c6b4f')
  assert.match(light.line, /rgba\(132, 96, 46/)
  const palette = {
    darkBar: '#33ccff', darkBaseline: 'rgba(51, 204, 255, 0.4)', darkShadow: 'rgba(51, 204, 255, 0.5)',
    paperBar: '#225588', paperBaseline: 'rgba(34, 85, 136, 0.4)', paperShadow: 'rgba(34, 85, 136, 0.2)',
  }
  assert.equal(spectrum.spectrumColors(false, palette).bars, '#33ccff')
  assert.equal(spectrum.spectrumColors(true, palette).bars, '#225588')
  console.log('audio spectrum PASS')
} finally {
  await server.close()
}
"""


def test_audio_spectrum_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "audio spectrum PASS" in result.stdout


def test_audio_spectrum_contract():
    component = (VIEWER / "src" / "components" / "WallpaperAudioSpectrum.vue").read_text()
    util = (VIEWER / "src" / "utils" / "audioSpectrum.ts").read_text()
    gate = (VIEWER / "src" / "composables" / "useOwnAudioGate.ts").read_text()
    for token in [
        'SPECTRUM_BAND_COUNT', 'SPECTRUM_DECAY', 'SPECTRUM_MAX_WIDTH', 'SPECTRUM_DEFAULT_HEIGHT',
        'updateSpectrumLevels', 'isValidAudioSamples', 'spectrumColors',
    ]:
        assert token in util, f"missing spectrum utility token: {token}"
    for token in [
        'class="bd2-audio-spectrum-slot"', 'class="bd2-audio-spectrum"',
        'aria-hidden="true"', 'wallpaperRegisterAudioListener', 'isOwnAudioActive()',
        'updateSpectrumLevels', 'spectrumColors', 'getBoundingClientRect',
        'roundRect', 'globalAlpha', 'ResizeObserver', 'paperTheme', 'destroyed = true',
        'props.visible', 'if (!props.visible', 'removeEventListener(\'resize\'',
    ]:
        assert token in component, f"missing spectrum component token: {token}"
    assert 'shadowBlur' not in component, "per-bar shadowBlur must stay removed"
    assert 'fillBars(0.22, glow, 2)' in component and 'fillBars(1, bars, 0)' in component, \
        "glow pass must use the glow color and a larger bar, then draw crisp bars"
    hud = (VIEWER / "src" / "components" / "WallpaperMediaHud.vue").read_text()
    assert ':visible="hudVisible && hasMedia"' in hud, "spectrum must be gated by HUD visibility and media"
    assert 'https://' not in component and 'http://' not in component and 'fetch(' not in component
    assert 'HTMLMediaElement' in gate and '__bd2OwnAudioActive' in gate
    assert 'installOwnAudioGate' in gate and 'addEventListener(name' in gate

"""Wallpaper preference, character data, and WE property contracts (Task 3)."""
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
  const prefs = await server.ssrLoadModule('/src/utils/wallpaperPrefs.ts')
  const props = await server.ssrLoadModule('/src/utils/wallpaperProperties.ts')
  const storeModule = await server.ssrLoadModule('/src/stores/characterStore.ts')
  const urlModule = await server.ssrLoadModule('/src/utils/urlSync.ts')
  const { createPinia, setActivePinia } = await import('pinia')

  const memory = new Map()
  const storage = {
    getItem: key => memory.has(key) ? memory.get(key) : null,
    setItem: (key, value) => memory.set(key, String(value)),
  }

  // Defaults and prefs round-trip.
  const defaults = prefs.loadWallpaperPrefs(['004302'], storage)
  assert.equal(defaults.wallpaperMode, true)
  assert.equal(defaults.roleScale, 1)
  assert.equal(defaults.logoVisible, false)
  assert.equal(defaults.logoScale, 2.3)
  assert.equal(defaults.nameLang, 'zh')
  assert.equal(defaults.panelOpacity, 0.9)
  assert.equal(defaults.uiAccent, '#d9b26a')
  assert.equal(defaults.fps, 'refresh')
  assert.equal(defaults.fpsIdle, 30)
  assert.equal(defaults.reflectionFps, 30)
  assert.equal(defaults.selectedCharacterId, '004302')
  assert.equal(defaults.pixiStageEnabled, true)
  assert.equal('petalsEnabled' in defaults, false)
  assert.equal(defaults.stageTheme, 'auto')
  assert.equal(defaults.compactPanelEnabled, false)
  for (const key of [
    'bgOpacity', 'shadowScale', 'shadowOffsetX', 'shadowOffsetY', 'foregroundOpacity',
    'backgroundColor', 'customBackgroundImage', 'customBackgroundVideo',
    'customForegroundImage', 'customForegroundVideo',
  ]) {
    assert.equal(key in defaults, false, `legacy pref should be removed: ${key}`)
  }

  const state = {
    ...defaults,
    roleScale: 1.25,
    roleOffsetX: 7,
    roleOffsetY: -3,
    volume: 0.6,
    nameLang: 'ja',
    panelOpacity: 0.75,
    fps: 30,
    fpsIdle: 'refresh',
    hudVisible: true,
    pixiStageEnabled: false,
    reflectionFps: 60,
    stageTheme: 'paper',
    compactPanelEnabled: true,
  }
  assert.equal(prefs.persistWallpaperPrefs(state, storage), true)
  const loaded = prefs.loadWallpaperPrefs(['004302'], storage)
  assert.equal(loaded.roleScale, 1.25)
  assert.equal(loaded.roleOffsetX, 7)
  assert.equal(loaded.nameLang, 'ja')
  assert.equal(loaded.volume, 0.6)
  assert.equal(loaded.panelOpacity, 0.75)
  assert.equal(loaded.fps, 30)
  assert.equal(loaded.fpsIdle, 'refresh')
  assert.equal(loaded.hudVisible, true)
  assert.equal('petalsEnabled' in loaded, false)
  assert.equal(loaded.pixiStageEnabled, false)
  assert.equal(loaded.reflectionFps, 60)
  assert.equal(loaded.stageTheme, 'paper')
  assert.equal(loaded.compactPanelEnabled, true)

  // Invalid persisted values fall back/clamp to safe defaults.
  memory.set(prefs.WALLPAPER_PREFS_KEY, JSON.stringify({
    wallpaperMode: 'bad',
    roleScale: 'not-a-number',
    roleOffsetX: 999,
    bgOpacity: 0.01,
    panelOpacity: 2,
    nameLang: 'xx',
    uiAccent: 'nope',
    selectedCharacterId: 'missing',
    logoVisible: true,
    pixiStageEnabled: 'bad',
    stageTheme: 'bogus',
    compactPanelEnabled: 'bad',
    lifespan: 1,
  }))
  const sanitized = prefs.loadWallpaperPrefs(['004302'], storage)
  assert.equal(sanitized.wallpaperMode, true)
  assert.equal(sanitized.roleScale, 1)
  assert.equal(sanitized.roleOffsetX, 50)
  assert.equal(sanitized.panelOpacity, 1)
  assert.equal(sanitized.nameLang, 'zh')
  assert.equal(sanitized.uiAccent, '#d9b26a')
  assert.equal(sanitized.selectedCharacterId, '004302')
  assert.equal(sanitized.logoVisible, true)
  assert.equal(sanitized.pixiStageEnabled, true)
  assert.equal(sanitized.stageTheme, 'auto')
  assert.equal(sanitized.compactPanelEnabled, false)
  assert.equal(sanitized.fpsIdle, 30)
  assert.equal('bgOpacity' in sanitized, false)

  // Quota failure reports false without throwing.
  memory.clear()
  const quotaStorage = {
    getItem: () => null,
    setItem: () => { throw new Error('quota') },
  }
  assert.equal(prefs.persistWallpaperPrefs(state, quotaStorage), false)
  assert.equal(memory.has(prefs.WALLPAPER_PREFS_KEY), false)

  // Color normalization helper.
  assert.equal(prefs.normalizeWallpaperColor('1 0.5 0'), '#ff8000')
  assert.equal(prefs.normalizeWallpaperColor('#abc'), '#abc')
  assert.equal(prefs.normalizeWallpaperColor('bad'), null)
  assert.equal(prefs.normalizeWallpaperPath, undefined)
  assert.equal(prefs.isVideoPath, undefined)

  // WE property normalization and defaults.
  const target = { ...defaults }
  const settings = {
    audioLanguage: 'JP',
    setAudioLanguage(language) { this.audioLanguage = language },
  }
  props.applyWallpaperProperties(target, settings, {
    roleScale: '120',
    roleOffsetX: 10,
    roleOffsetY: -20,
    volume: '50',
    logoScale: '250',
    panelOpacity: { value: 200 },
    uiAccent: '0.2 0.4 0.6',
    schemecolor: '0 0 0',
    bgColor: '1 0 0.5',
    background: 'C:\\wallpapers\\bg.webm',
    background_dark: './backgrounds/dark.webm',
    foreground: './backgrounds/fg.png',
    bgOpacity: 0.01,
    foregroundOpacity: 80,
    shadowOffsetX: 8,
    shadowOffsetY: -6,
    shadowScale: 150,
    audioLanguage: 'kr',
    fps: '60',
    fpsIdle: 'display',
    hud: 'on',
    petals: true,
    reflectionFps: '60',
    stageTheme: 'paper',
    compactPanel: 'on',
    unknownKey: 'ignored',
  })
  assert.equal(target.roleScale, 1.2)
  assert.equal(target.roleOffsetX, 10)
  assert.equal(target.roleOffsetY, -20)
  assert.equal(target.volume, 0.5)
  assert.equal(target.logoScale, 2.5)
  assert.equal(target.panelOpacity, 1)
  assert.equal(target.uiAccent, '#000000')
  assert.equal(settings.audioLanguage, 'KR')
  assert.equal(target.fps, 60)
  assert.equal(target.fpsIdle, 'refresh')
  assert.equal(target.hudVisible, true)
  assert.equal('petalsEnabled' in target, false)
  assert.equal(target.reflectionFps, 60)
  assert.equal(target.stageTheme, 'paper')
  assert.equal(target.compactPanelEnabled, true)
  props.applyWallpaperProperties(target, settings, { compactPanel: 'off' })
  assert.equal(target.compactPanelEnabled, false)
  props.applyWallpaperProperties(target, settings, { stageTheme: { value: 'dark' } })
  assert.equal(target.stageTheme, 'ink')
  props.applyWallpaperProperties(target, settings, { stageTheme: '跟随系统' })
  assert.equal(target.stageTheme, 'auto')
  props.applyWallpaperProperties(target, settings, { stageTheme: 'bogus' })
  assert.equal(target.stageTheme, 'auto')
  for (const key of [
    'backgroundColor', 'customBackgroundImage', 'customBackgroundVideo',
    'customForegroundImage', 'customForegroundVideo', 'bgOpacity',
    'foregroundOpacity', 'shadowOffsetX', 'shadowOffsetY', 'shadowScale',
    'backgroundLight', 'backgroundDark',
  ]) {
    assert.equal(key in target, false, `legacy WE property should stay absent: ${key}`)
  }
  props.applyWallpaperProperties(target, settings, { audioLanguage: 'bogus', fps: 'nope', background: '' })
  assert.equal(settings.audioLanguage, 'KR')
  assert.equal(target.fps, 60)
  assert.equal('customBackgroundImage' in target, false)

  // Character store defaults + 233 current upstream names/elements.
  setActivePinia(createPinia())
  const store = storeModule.useCharacterStore()
  assert.equal(store.characters.length, 233)
  assert.ok(store.characters.every(c => !c.id.startsWith('npc-illust_')))
  assert.equal(store.selectedCharacterId, '004302')
  assert.equal(store.stageTheme, 'auto')
  assert.equal(store.compactPanelEnabled, false)
  assert.equal(store.selectedAnimation, 'idle')
  assert.equal(store.selectedSkin, 'default')
  assert.equal(store.characters[0].id, '100101')
  assert.equal(store.backgroundLight, undefined)
  assert.equal(store.backgroundDark, undefined)
  const selected = store.characters.find(c => c.id === '004302')
  assert.ok(selected)
  assert.equal(selected.elem, 'wind')
  assert.ok(selected.audioFiles.JP[0].endsWith('.webm'))
  const palette = store.characters.find(c => c.id === '004292')
  assert.ok(palette)
  assert.ok(palette.names.en.startsWith('Palette · '))
  assert.ok(palette.names.zh.startsWith('帕莱特 · '))
  assert.ok(palette.names.ja.startsWith('パレット · '))
  assert.deepEqual(palette.audioFiles.JP, ['004292/JP/1.wav', '004292/JP/2.wav', '004292/JP/3.wav'])
  assert.equal(palette.audioFiles.KR.length, 3)
  for (const lang of ['zh', 'ja', 'en']) {
    assert.ok(selected.names[lang].length > 0)
    for (const c of store.characters) assert.ok(c.names[lang].length > 0)
  }
  assert.ok(store.characters.every(c => typeof c.elem === 'string' && c.elem.length > 0))

  // URL sync round-trip covers wallpaper parameters, not removed bg color.
  urlModule.applyUrlParams(store, '?char=100101&anim=motion&wallpaper=1&scale=1.1&ox=5&oy=-5&bg=abc&logo=1&logoScale=2&lox=-10&loy=12')
  assert.equal(store.selectedCharacterId, '100101')
  assert.equal(store.animationCategory, 'character')
  assert.equal(store.roleScale, 1.1)
  assert.equal(store.roleOffsetX, 5)
  assert.equal(store.roleOffsetY, -5)
  assert.equal(store.backgroundColor, undefined)
  assert.equal(store.logoVisible, true)
  assert.equal(store.logoScale, 2)
  const built = new URLSearchParams(urlModule.buildUrl(store))
  assert.equal(built.get('char'), '100101')
  assert.equal(built.get('wallpaper'), '1')
  assert.equal(built.get('scale'), '1.1')
  assert.equal(built.get('ox'), '5')
  assert.equal(built.get('bg'), null)
  assert.equal(built.get('logo'), '1')
  assert.equal(built.get('lox'), '-10')

  console.log('wallpaper prefs and properties PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_prefs_and_properties():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper prefs and properties PASS" in result.stdout

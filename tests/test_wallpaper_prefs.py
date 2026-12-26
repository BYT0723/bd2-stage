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
  assert.equal(defaults.bgOpacity, 1)
  assert.equal(defaults.panelOpacity, 0.9)
  assert.equal(defaults.uiAccent, '#d9b26a')
  assert.equal(defaults.shadowScale, 100)
  assert.equal(defaults.foregroundOpacity, 0.45)
  assert.equal(defaults.fps, 'refresh')
  assert.equal(defaults.fpsIdle, 30)
  assert.equal(defaults.reflectionFps, 30)
  assert.equal(defaults.selectedCharacterId, '004302')

  const state = {
    ...defaults,
    roleScale: 1.25,
    roleOffsetX: 7,
    roleOffsetY: -3,
    volume: 0.6,
    nameLang: 'ja',
    customBackgroundImage: './backgrounds/bd2-starlit-vault-2560x1440.jpg',
    customForegroundImage: './backgrounds/fg.png',
    shadowOffsetX: -4,
    shadowOffsetY: 2,
    shadowScale: 125,
    foregroundOpacity: 0.7,
    fps: 30,
    fpsIdle: 'refresh',
    hudVisible: true,
    petalsEnabled: true,
    reflectionFps: 60,
  }
  assert.equal(prefs.persistWallpaperPrefs(state, storage), true)
  const loaded = prefs.loadWallpaperPrefs(['004302'], storage)
  assert.equal(loaded.roleScale, 1.25)
  assert.equal(loaded.roleOffsetX, 7)
  assert.equal(loaded.nameLang, 'ja')
  assert.equal(loaded.customBackgroundImage, state.customBackgroundImage)
  assert.equal(loaded.volume, 0.6)
  assert.equal(loaded.shadowScale, 125)
  assert.equal(loaded.foregroundOpacity, 0.7)
  assert.equal(loaded.fps, 30)
  assert.equal(loaded.fpsIdle, 'refresh')
  assert.equal(loaded.hudVisible, true)
  assert.equal(loaded.petalsEnabled, true)
  assert.equal(loaded.reflectionFps, 60)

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
    lifespan: 1,
  }))
  const sanitized = prefs.loadWallpaperPrefs(['004302'], storage)
  assert.equal(sanitized.wallpaperMode, true)
  assert.equal(sanitized.roleScale, 1)
  assert.equal(sanitized.roleOffsetX, 50)
  assert.equal(sanitized.bgOpacity, 0.05)
  assert.equal(sanitized.panelOpacity, 1)
  assert.equal(sanitized.nameLang, 'zh')
  assert.equal(sanitized.uiAccent, '#d9b26a')
  assert.equal(sanitized.selectedCharacterId, '004302')
  assert.equal(sanitized.logoVisible, true)
  assert.equal(sanitized.fpsIdle, 30)

  // Quota retry stores prefs without the background image.
  let calls = 0
  const quotaStorage = {
    getItem: () => null,
    setItem: (key, value) => {
      calls += 1
      if (calls === 1) throw new Error('quota')
      memory.set(key, String(value))
    },
  }
  assert.equal(prefs.persistWallpaperPrefs(state, quotaStorage), true)
  assert.equal(JSON.parse(memory.get(prefs.WALLPAPER_PREFS_KEY)).customBackgroundImage, null)

  // Path/color normalization helpers.
  assert.equal(prefs.normalizeWallpaperPath('C:\\pics\\a.png'), 'file:///C:/pics/a.png')
  assert.equal(prefs.normalizeWallpaperPath(' ./a.png '), './a.png')
  assert.equal(prefs.normalizeWallpaperPath(''), '')
  assert.equal(prefs.normalizeWallpaperColor('1 0.5 0'), '#ff8000')
  assert.equal(prefs.normalizeWallpaperColor('#abc'), '#abc')
  assert.equal(prefs.normalizeWallpaperColor('bad'), null)
  assert.equal(prefs.isVideoPath('a.WEBM?x=1'), true)
  assert.equal(prefs.isVideoPath('a.jpg'), false)
  assert.equal(prefs.needsMediaTypeProbe('http://127.0.0.1:9000/_xw/file/0'), true)
  assert.equal(prefs.needsMediaTypeProbe('https://cdn.example/no-ext'), true)
  assert.equal(prefs.needsMediaTypeProbe('https://cdn.example/a.webm?x=1'), false)
  assert.equal(prefs.needsMediaTypeProbe('https://cdn.example/a.jpg'), false)
  assert.equal(prefs.needsMediaTypeProbe('./backgrounds/a.jpg'), false)
  assert.equal(prefs.needsMediaTypeProbe(''), false)
  const originalFetch = globalThis.fetch
  const fetchCalls = []
  globalThis.fetch = async (url, init) => {
    fetchCalls.push([url, init && init.method])
    if (String(url).endsWith('/video')) return new Response('', { headers: { 'content-type': 'video/webm; charset=utf-8' } })
    if (String(url).endsWith('/image')) return new Response('', { headers: { 'content-type': 'image/jpeg' } })
    if (String(url).endsWith('/empty')) return new Response('', { headers: { 'content-type': 'application/octet-stream' } })
    throw new Error('offline')
  }
  try {
    assert.equal(prefs.cachedMediaKind('http://x/video'), null)
    assert.equal(await prefs.probeMediaKind('http://x/video'), 'video')
    assert.deepEqual(fetchCalls[0], ['http://x/video', 'HEAD'])
    assert.equal(prefs.cachedMediaKind('http://x/video'), 'video')
    assert.equal(await prefs.probeMediaKind('http://x/video'), 'video')
    assert.equal(fetchCalls.length, 1)
    assert.equal(await prefs.probeMediaKind('http://x/image'), 'image')
    assert.equal(prefs.cachedMediaKind('http://x/image'), 'image')
    assert.equal(await prefs.probeMediaKind('http://x/empty'), 'unknown')
    assert.equal(prefs.cachedMediaKind('http://x/empty'), null)
    assert.equal(await prefs.probeMediaKind('http://x/down'), 'unknown')
  } finally {
    globalThis.fetch = originalFetch
  }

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
    bgOpacity: 0.01,
    panelOpacity: { value: 200 },
    bgColor: '1 0 0.5',
    uiAccent: '0.2 0.4 0.6',
    schemecolor: '0 0 0',
    background: 'C:\\wallpapers\\bg.webm',
    foreground: './backgrounds/fg.png',
    audioLanguage: 'kr',
    fps: '60',
    fpsIdle: 'display',
    hud: 'on',
    petals: true,
    reflectionFps: '60',
    shadowOffsetX: 8,
    shadowOffsetY: -6,
    shadowScale: 150,
    foregroundOpacity: 80,
    unknownKey: 'ignored',
  })
  assert.equal(target.roleScale, 1.2)
  assert.equal(target.roleOffsetX, 10)
  assert.equal(target.roleOffsetY, -20)
  assert.equal(target.volume, 0.5)
  assert.equal(target.logoScale, 2.5)
  assert.equal(target.bgOpacity, 0.05)
  assert.equal(target.panelOpacity, 1)
  assert.equal(target.backgroundColor, '#ff0080')
  assert.equal(target.uiAccent, '#000000')
  assert.equal(target.customBackgroundVideo, 'file:///C:/wallpapers/bg.webm')
  assert.equal(target.customBackgroundImage, null)
  assert.equal(target.customForegroundImage, './backgrounds/fg.png')
  assert.equal(target.customForegroundVideo, null)
  assert.equal(settings.audioLanguage, 'KR')
  assert.equal(target.fps, 60)
  assert.equal(target.fpsIdle, 'refresh')
  assert.equal(target.hudVisible, true)
  assert.equal(target.petalsEnabled, true)
  assert.equal(target.reflectionFps, 60)
  assert.equal(target.shadowOffsetX, 8)
  assert.equal(target.shadowOffsetY, -6)
  assert.equal(target.shadowScale, 150)
  assert.equal(target.foregroundOpacity, 0.8)
  props.applyWallpaperProperties(target, settings, { audioLanguage: 'bogus', fps: 'nope', background: '' })
  assert.equal(settings.audioLanguage, 'KR')
  assert.equal(target.fps, 60)
  assert.equal(target.customBackgroundImage, prefs.DEFAULT_BACKGROUND_LIGHT)
  assert.equal(target.customBackgroundVideo, null)

  // Uploaded custom char defaults + 234 legacy names/elements.
  setActivePinia(createPinia())
  const store = storeModule.useCharacterStore()
  assert.equal(store.characters.length, 234)
  assert.equal(store.selectedCharacterId, '004302')
  assert.equal(store.selectedAnimation, 'idle')
  assert.equal(store.selectedSkin, 'default')
  assert.equal(store.characters[0].id, '100101')
  const selected = store.characters.find(c => c.id === '004302')
  assert.ok(selected)
  assert.equal(selected.elem, 'wind')
  for (const lang of ['zh', 'ja', 'en']) {
    assert.ok(selected.names[lang].length > 0)
    for (const c of store.characters) assert.ok(c.names[lang].length > 0)
  }
  assert.ok(store.characters.every(c => typeof c.elem === 'string' && c.elem.length > 0))

  // URL sync round-trip covers wallpaper parameters.
  urlModule.applyUrlParams(store, '?char=100101&anim=motion&wallpaper=1&scale=1.1&ox=5&oy=-5&bg=abc&logo=1&logoScale=2&lox=-10&loy=12')
  assert.equal(store.selectedCharacterId, '100101')
  assert.equal(store.animationCategory, 'character')
  assert.equal(store.roleScale, 1.1)
  assert.equal(store.roleOffsetX, 5)
  assert.equal(store.roleOffsetY, -5)
  assert.equal(store.backgroundColor, '#abc')
  assert.equal(store.logoVisible, true)
  assert.equal(store.logoScale, 2)
  const built = new URLSearchParams(urlModule.buildUrl(store))
  assert.equal(built.get('char'), '100101')
  assert.equal(built.get('wallpaper'), '1')
  assert.equal(built.get('scale'), '1.1')
  assert.equal(built.get('ox'), '5')
  assert.equal(built.get('bg'), '#abc')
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

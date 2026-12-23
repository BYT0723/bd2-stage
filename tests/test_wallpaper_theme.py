"""Background theme, manual override, and video slot migration contracts (Task 9)."""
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
  const theme = await server.ssrLoadModule('/src/utils/wallpaperTheme.ts')
  const prefs = await server.ssrLoadModule('/src/utils/wallpaperPrefs.ts')
  const properties = await server.ssrLoadModule('/src/utils/wallpaperProperties.ts')

  const LIGHT = prefs.DEFAULT_BACKGROUND_LIGHT
  const DARK = prefs.DEFAULT_BACKGROUND_DARK
  assert.equal(theme.isSystemBackground(null), true)
  assert.equal(theme.isSystemBackground(LIGHT), true)
  assert.equal(theme.isSystemBackground(DARK), true)
  assert.equal(theme.isSystemBackground('./custom.jpg'), false)
  assert.equal(theme.isManualBackground('./custom.jpg'), true)
  assert.equal(theme.isManualBackground('./clip.webm'), false)
  assert.equal(theme.preferredBackgroundForScheme(false), LIGHT)
  assert.equal(theme.preferredBackgroundForScheme(true), DARK)

  assert.equal(theme.resolveThemeBackground({ isDark: false, currentImage: null }), LIGHT)
  assert.equal(theme.resolveThemeBackground({ isDark: true, currentImage: null }), DARK)
  assert.equal(theme.resolveThemeBackground({ isDark: true, currentImage: './custom.jpg' }), './custom.jpg')
  assert.equal(theme.resolveThemeBackground({ isDark: false, currentImage: LIGHT }), LIGHT)
  assert.equal(theme.resolveThemeBackground({ isDark: false, currentImage: './custom.jpg', backgroundLight: './we-light.jpg', backgroundDark: './we-dark.jpg' }), './we-light.jpg')
  assert.equal(theme.resolveThemeBackground({ isDark: true, currentImage: './custom.jpg', backgroundLight: './we-light.jpg', backgroundDark: './we-dark.jpg' }), './we-dark.jpg')
  assert.equal(theme.resolveThemeBackground({ isDark: true, currentImage: './custom.jpg', backgroundLight: './we-light.jpg' }), './we-light.jpg')

  const slots = {
    customBackgroundImage: './clips/a.webm?x=1',
    customBackgroundVideo: null,
    customForegroundImage: './clips/fg.mp4',
    customForegroundVideo: null,
  }
  assert.equal(theme.sanitizeBackgroundSlots(slots), true)
  assert.equal(slots.customBackgroundImage, null)
  assert.equal(slots.customBackgroundVideo, './clips/a.webm?x=1')
  assert.equal(slots.customForegroundImage, null)
  assert.equal(slots.customForegroundVideo, './clips/fg.mp4')
  assert.equal(theme.sanitizeBackgroundSlots(slots), false)
  theme.applyBackgroundToSlots(slots, './wall.jpg')
  assert.equal(slots.customBackgroundImage, './wall.jpg')
  assert.equal(slots.customBackgroundVideo, null)

  // Fake matchMedia/document for controller tests.
  let dark = false
  let changeHandler = null
  const classes = new Set()
  const win = {
    matchMedia(query) {
      assert.match(query, /prefers-color-scheme: dark/)
      return {
        get matches() { return dark },
        addEventListener(type, fn) { if (type === 'change') changeHandler = fn },
        removeEventListener(type, fn) { if (type === 'change' && changeHandler === fn) changeHandler = null },
      }
    },
  }
  const doc = {
    documentElement: {
      classList: {
        toggle(name, force) {
          if (force) classes.add(name)
          else classes.delete(name)
          return !!force
        },
      },
    },
  }
  const target = {
    ...prefs.WALLPAPER_DEFAULTS,
    customBackgroundImage: null,
    customBackgroundVideo: null,
    customForegroundImage: null,
    customForegroundVideo: null,
  }
  const controller = theme.installBackgroundTheme(target, win, doc)
  assert.equal(target.customBackgroundImage, LIGHT)
  assert.equal(classes.has('bd2-paper-theme'), true)
  dark = true
  changeHandler()
  assert.equal(target.customBackgroundImage, DARK)
  assert.equal(classes.has('bd2-paper-theme'), false)
  dark = false
  changeHandler()
  assert.equal(target.customBackgroundImage, LIGHT)

  // Manual image survives system changes.
  target.customBackgroundImage = './manual.jpg'
  dark = true
  changeHandler()
  assert.equal(target.customBackgroundImage, './manual.jpg')
  assert.equal(controller.isDark, true)

  // WE light/dark properties switch live with the system preference.
  target.backgroundLight = './we-light.jpg'
  target.backgroundDark = './we-dark.jpg'
  changeHandler()
  assert.equal(target.customBackgroundImage, './we-dark.jpg')
  dark = false
  changeHandler()
  assert.equal(target.customBackgroundImage, './we-light.jpg')

  // Legacy video stored in the image slot migrates to the video slot and stays visible.
  const videoTarget = {
    ...prefs.WALLPAPER_DEFAULTS,
    customBackgroundImage: './legacy.webm',
    customBackgroundVideo: null,
    customForegroundImage: null,
    customForegroundVideo: null,
  }
  const videoController = theme.installBackgroundTheme(videoTarget, win, doc)
  assert.equal(videoTarget.customBackgroundImage, null)
  assert.equal(videoTarget.customBackgroundVideo, './legacy.webm')
  assert.equal(videoController.isDark, false)
  controller.destroy()
  videoController.destroy()
  assert.equal(changeHandler, null)

  // Property handling keeps WE background path slots coherent.
  const propertyTarget = { ...prefs.WALLPAPER_DEFAULTS, backgroundLight: null, backgroundDark: null }
  const settings = { audioLanguage: 'JP', setAudioLanguage() {} }
  properties.applyWallpaperProperties(propertyTarget, settings, {
    background: './we-light.jpg',
    background_dark: './we-dark.webm',
  })
  assert.equal(propertyTarget.backgroundLight, './we-light.jpg')
  assert.equal(propertyTarget.backgroundDark, './we-dark.webm')
  assert.equal(propertyTarget.customBackgroundImage, './we-light.jpg')
  assert.equal(propertyTarget.customBackgroundVideo, null)
  properties.applyWallpaperProperties(propertyTarget, settings, {
    background: '',
    background_dark: '',
  })
  assert.equal(propertyTarget.backgroundLight, null)
  assert.equal(propertyTarget.backgroundDark, null)
  assert.equal(propertyTarget.customBackgroundImage, LIGHT)
  assert.equal(propertyTarget.customBackgroundVideo, null)
  console.log('wallpaper theme PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_theme_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper theme PASS" in result.stdout


def test_wallpaper_theme_contracts():
    theme = (VIEWER / "src" / "utils" / "wallpaperTheme.ts").read_text()
    properties = (VIEWER / "src" / "utils" / "wallpaperProperties.ts").read_text()
    main = (VIEWER / "src" / "main.ts").read_text()
    for token in [
        'prefers-color-scheme: dark', 'bd2-paper-theme', 'DEFAULT_BACKGROUND_LIGHT',
        'DEFAULT_BACKGROUND_DARK', 'sanitizeBackgroundSlots', 'isManualBackground',
        'resolveThemeBackground', 'addEventListener', 'removeEventListener',
        'backgroundLight', 'backgroundDark', 'applyBackgroundToSlots',
    ]:
        assert token in theme, f"missing theme token: {token}"
    assert "installBackgroundTheme(store)" in main
    assert main.index('installBackgroundTheme(store)') < main.index('persistWallpaperPrefs(store)')
    assert "background_dark" in properties and "backgroundDark" in properties
    assert "logWallpaperProperties" not in properties and "dsh-props-log" not in properties

"""PixiJS procedural stage geometry and component contracts."""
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
  const stage = await server.ssrLoadModule('/src/utils/wallpaperStage.ts')

  const base = stage.computeStageLayout({ roleScale: 1, roleOffsetX: 0, roleOffsetY: 0 })
  assert.ok(Math.abs(base.anchor.x - 0.52) < 1e-9)
  assert.ok(Math.abs(base.anchor.y - 0.945) < 1e-9)
  assert.ok(Math.abs(base.shadow.cx - 0.52) < 1e-9)
  assert.ok(Math.abs(base.shadow.cy - 0.945) < 1e-9)
  assert.ok(Math.abs(base.shadow.width - 0.235) < 1e-9)
  assert.ok(Math.abs(base.shadow.height - 0.062) < 1e-9)
  assert.ok(Math.abs(base.pool.cx - 0.52) < 1e-9)
  assert.ok(Math.abs(base.pool.width - 0.46) < 1e-9)
  assert.ok(Math.abs(base.pool.height - 0.13) < 1e-9)
  assert.equal(base.dustCount, 18)

  const scaled = stage.computeStageLayout({ roleScale: 0.8, roleOffsetX: 5, roleOffsetY: -5 })
  assert.ok(Math.abs(scaled.anchor.x - 0.466) < 1e-9)
  assert.ok(Math.abs(scaled.anchor.y - 0.895) < 1e-9)
  assert.ok(Math.abs(scaled.shadow.width - 0.188) < 1e-9)
  assert.ok(Math.abs(scaled.shadow.height - 0.0496) < 1e-9)
  assert.ok(Math.abs(scaled.pool.width - 0.368) < 1e-9)
  assert.ok(Math.abs(scaled.pool.height - 0.104) < 1e-9)

  const clamped = stage.computeStageLayout({ roleScale: 1, roleOffsetX: -100, roleOffsetY: 100 })
  assert.equal(clamped.anchor.x, 1)
  assert.equal(clamped.anchor.y, 1)
  const invalid = stage.computeStageLayout({ roleScale: Number.NaN, roleOffsetX: Number.NaN, roleOffsetY: Number.NaN })
  assert.equal(invalid.anchor.x, base.anchor.x)
  assert.equal(invalid.anchor.y, base.anchor.y)

  assert.equal(stage.shouldAnimateStage(false, false), true)
  assert.equal(stage.shouldAnimateStage(true, false), false)
  assert.equal(stage.shouldAnimateStage(false, true), false)
  assert.equal(stage.shouldAnimateStage(true, true), false)
  assert.equal(stage.shouldAnimateStage(false, false, false), false)
  assert.equal(stage.shouldAnimateStage(true, false, false), false)
  assert.equal(stage.shouldAnimateStage(false, true, false), false)
  assert.equal(stage.shouldAnimateStage(false, false, true), true)
  assert.equal(stage.STAGE_MAX_FPS, 30)

  assert.equal(stage.normalizeStageElement('fire'), 'fire')
  assert.equal(stage.normalizeStageElement('water'), 'water')
  assert.equal(stage.normalizeStageElement('storm'), 'none')
  assert.equal(stage.normalizeStageElement('toString'), 'none')
  assert.equal(stage.normalizeStageElement('constructor'), 'none')
  assert.equal(stage.normalizeStageElement('__proto__'), 'none')
  assert.equal(stage.normalizeStageElement(undefined), 'none')

  assert.equal(stage.normalizeStageThemePreference('auto'), 'auto')
  assert.equal(stage.normalizeStageThemePreference('ink'), 'ink')
  assert.equal(stage.normalizeStageThemePreference('dark'), 'ink')
  assert.equal(stage.normalizeStageThemePreference(' 深色墨金 '), 'ink')
  assert.equal(stage.normalizeStageThemePreference('paper'), 'paper')
  assert.equal(stage.normalizeStageThemePreference('light'), 'paper')
  assert.equal(stage.normalizeStageThemePreference('浅色纸签'), 'paper')
  assert.equal(stage.normalizeStageThemePreference('system'), 'auto')
  assert.equal(stage.normalizeStageThemePreference('跟随系统'), 'auto')
  assert.equal(stage.normalizeStageThemePreference('bogus'), null)
  assert.equal(stage.normalizeStageThemePreference(undefined), null)
  assert.equal(stage.resolveStageTheme('ink', true), 'ink')
  assert.equal(stage.resolveStageTheme('paper', false), 'paper')
  assert.equal(stage.resolveStageTheme('auto', true), 'paper')
  assert.equal(stage.resolveStageTheme('auto', false), 'ink')

  const elements = ['fire', 'water', 'wind', 'light', 'dark', 'none']
  const motions = new Set()
  for (const element of elements) {
    const theme = stage.STAGE_ELEMENT_THEMES[element]
    assert.equal(typeof theme.accent, 'number')
    assert.equal(typeof theme.light, 'number')
    assert.equal(typeof theme.particle, 'number')
    assert.equal(typeof theme.highlight, 'number')
    assert.equal(typeof theme.motion, 'string')
    motions.add(theme.motion)
    const paper = stage.STAGE_ELEMENT_THEMES_BY_THEME.paper[element]
    assert.equal(paper.motion, theme.motion, 'paper theme keeps the element motion')
    assert.notEqual(paper.accent, theme.accent, 'paper theme uses pigment accents')
  }
  assert.equal(motions.size, elements.length, 'each element must have a distinct motion')
  assert.equal(stage.STAGE_ELEMENT_THEMES.fire.accent, 0xff7c36)
  assert.equal(stage.STAGE_ELEMENT_THEMES.water.accent, 0x58b7ff)
  assert.equal(stage.STAGE_ELEMENT_THEMES.wind.accent, 0x8fd89a)
  assert.equal(stage.STAGE_ELEMENT_THEMES.light.accent, 0xffe28a)
  assert.equal(stage.STAGE_ELEMENT_THEMES.dark.accent, 0x9d7ccc)
  assert.equal(stage.STAGE_ELEMENT_THEMES.none.accent, 0xe8b36a)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.fire.accent, 0xc24f1f)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.fire.particle, 0xa8431c)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.fire.highlight, 0xfff1dc)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.water.accent, 0x3d7fae)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.wind.accent, 0x4f8a5e)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.light.accent, 0xb8892e)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.dark.accent, 0x6b5494)
  assert.equal(stage.STAGE_ELEMENT_THEMES_BY_THEME.paper.none.accent, 0xa67c3f)

  const ink = stage.resolveStagePalette('ink', 'fire')
  assert.deepEqual(ink.background, [
    { offset: 0, color: '#09080d' },
    { offset: 0.52, color: '#141017' },
    { offset: 1, color: '#07070b' },
  ])
  assert.equal(ink.vignette.color, 0x000000)
  assert.equal(ink.vignette.alpha, 0.48)
  assert.equal(ink.separation, null)
  assert.equal(ink.beam.color, 0xffe0a1)
  assert.deepEqual(ink.beam.alphas, [0.16, 0.05, 0])
  assert.equal(ink.rule[0].color, 0xd9b26a)
  assert.equal(ink.rule[2].color, 0xffe0a1)
  assert.deepEqual(ink.shadow.alphas, [0.72, 0.32, 0])
  assert.equal(ink.shadow.widthScale, 1)
  assert.equal(ink.shadow.heightScale, 1)
  assert.deepEqual(ink.glowPulse, { alphaBase: 0.55, alphaAmp: 0.28, scaleBase: 0.97, scaleAmp: 0.045 })
  assert.equal(ink.depth, null)

  // Night stage layer: backdrop bokeh, sweeping side spots, edge strip, mist, floor pulse ring.
  const night = ink.night
  assert.ok(night, 'ink theme must provide a night stage palette')
  assert.equal(night.bokeh.length, 10)
  assert.deepEqual(night.bokeh[0], { x: 0.1, y: 0.22, radius: 0.03, alpha: 0.14, color: 0xd9b26a })
  assert.deepEqual(night.bokeh[1], { x: 0.2, y: 0.14, radius: 0.018, alpha: 0.12, color: 0xff7c36 })
  for (const light of night.bokeh) {
    assert.ok(light.x >= 0 && light.x <= 1)
    assert.ok(light.y >= 0 && light.y <= 1)
    assert.ok(light.radius > 0 && light.radius <= 0.05)
    assert.ok(light.alpha >= 0.05 && light.alpha <= 0.2)
    assert.ok(light.color === 0xd9b26a || light.color === 0xff7c36)
  }
  assert.deepEqual(night.spots, {
    color: 0xff7c36,
    alphas: [0.2, 0.07, 0],
    topHalf: 0.02,
    bottomHalf: 0.11,
    length: 0.95,
    baseAngle: 0.22,
    sway: 0.16,
    speed: 0.32,
  })
  assert.deepEqual(night.strip, { color: 0xd9b26a, alpha: 0.32 })
  assert.deepEqual(night.mist, { color: 0xff7c36, alpha: 0.06 })
  assert.deepEqual(night.ring, { color: 0xff7c36, alpha: 0.32, period: 4.5 })
  // Bokeh and side spots follow the selected element accent; gold stays neutral.
  const inkWater = stage.resolveStagePalette('ink', 'water')
  assert.equal(inkWater.night.bokeh[1].color, 0x58b7ff)
  assert.equal(inkWater.night.spots.color, 0x58b7ff)
  assert.equal(inkWater.night.ring.color, 0x58b7ff)
  assert.equal(inkWater.night.bokeh[0].color, 0xd9b26a)

  const paper = stage.resolveStagePalette('paper', 'none')
  assert.deepEqual(paper.background, [
    { offset: 0, color: '#F7F1E6' },
    { offset: 0.52, color: '#EFE4D0' },
    { offset: 1, color: '#E2D1B6' },
  ])
  assert.equal(paper.vignette.color, 0x6e502d)
  assert.equal(paper.vignette.alpha, 0.16)
  assert.equal(paper.separation.color, 0x7a5a34)
  assert.equal(paper.aura.color, 0xa67c3f)
  assert.deepEqual(paper.aura.alphas, [0.12, 0.05, 0])
  assert.equal(paper.beam.color, 0xfff9ea)
  assert.deepEqual(paper.beam.alphas, [0.42, 0.16, 0])
  assert.equal(paper.floor.color, 0x6e502d)
  assert.equal(paper.rule[2].color, 0x8c6a3a)
  assert.equal(paper.rule[2].alpha, 0.3)
  assert.equal(paper.poolStroke.color, 0x8c6a3a)
  assert.equal(paper.pool[0].color, 0xfff7e3)
  assert.equal(paper.pool[0].alpha, 0.55)
  assert.equal(paper.shadow.color, 0x4a3420)
  assert.deepEqual(paper.shadow.alphas, [0.46, 0.18, 0])
  assert.equal(paper.shadow.widthScale, 0.72)
  assert.equal(paper.shadow.heightScale, 0.7)
  assert.equal(paper.glow.lightColor, 0xfff9ea)
  assert.deepEqual(paper.glowPulse, { alphaBase: 0.4, alphaAmp: 0.2, scaleBase: 0.985, scaleAmp: 0.025 })
  assert.equal(paper.night, null)

  const screen = paper.depth.screen
  assert.equal(screen.width, 0.42)
  assert.equal(screen.height, 0.78)
  assert.equal(screen.centerShare, 0.4)
  assert.equal(screen.wingAngleDeg, 26)
  assert.equal(screen.setback, 0.55)
  assert.equal(screen.refDepth, 1.15)
  assert.equal(screen.floorOffset, 0.2)
  assert.equal(screen.shadowColor, 0x5e4227)
  assert.deepEqual(screen.shadowAlphas, [0.04, 0.03, 0.02])
  assert.equal(screen.shadowOffsetX, 0.02)
  assert.equal(screen.shadowOffsetY, 0.014)
  assert.equal(screen.frameColor, 0x8c6b4c)
  assert.equal(screen.frameLight, 0xb0916a)
  assert.equal(screen.hingeColor, 0xb08a4c)
  assert.equal(screen.footColor, 0x7c5c40)
  assert.deepEqual(screen.silk.left, [0xf1e7d4, 0xe3d3b8])
  assert.deepEqual(screen.silk.center, [0xf5efe3, 0xebe0cc])
  assert.deepEqual(screen.silk.right, [0xe8dbc4, 0xd4c1a2])
  assert.equal(screen.embroidery.branch, 0x6f5a45)
  assert.equal(screen.embroidery.leaf, 0x8fa089)
  assert.equal(screen.embroidery.petal, 0xfbf1e3)
  assert.equal(screen.embroidery.petalShade, 0xdfc0ad)
  assert.equal(screen.embroidery.birdBody, 0xb78b5e)
  assert.equal(paper.depth.floor, undefined)
  assert.equal(paper.depth.runway, undefined)
  assert.equal(paper.depth.castShadow, undefined)
  assert.equal(paper.depth.sunlight.slope, 0.38)
  assert.equal(paper.depth.sunlight.color, 0xfff2cf)
  assert.deepEqual(paper.depth.sunlight.alphas, [0.34, 0.15, 0.03])
  assert.equal(paper.depth.sunlight.shafts.length, 2)
  assert.deepEqual(paper.depth.sunlight.shafts[0], { topX: 0.08, width: 0.14, alpha: 0.9 })

  // Folding screen shares the dark floor's vanishing horizon and true pinhole rails.
  const geometry = stage.computeScreenPerspective(1280, 720, 0.52 * 1280, 0.945 * 720, screen)
  const eps = 1e-6
  assert.ok(Math.abs(geometry.horizonY - (5 * 0.945 * 720 - 4 * 720)) < eps)
  assert.ok(geometry.horizonY > geometry.panels.center.tl[1])
  assert.ok(geometry.horizonY < geometry.panels.center.bl[1])
  for (const name of ['left', 'center', 'right']) {
    const p = geometry.panels[name]
    assert.ok(Math.abs(p.tl[0] - p.bl[0]) < eps, `${name} left stile stays vertical`)
    assert.ok(Math.abs(p.tr[0] - p.br[0]) < eps, `${name} right stile stays vertical`)
  }
  const { left, center, right } = geometry.panels
  assert.ok(left.tl[1] < left.tr[1], 'left wing outer top is closer and higher')
  assert.ok(left.bl[1] > left.br[1], 'left wing outer bottom is closer and lower')
  assert.ok((left.bl[1] - left.tl[1]) > (left.br[1] - left.tr[1]), 'left wing outer stile is taller')
  assert.ok(right.tr[1] < right.tl[1], 'right wing outer top is closer and higher')
  assert.ok(right.br[1] > right.bl[1], 'right wing outer bottom is closer and lower')
  assert.ok((right.br[1] - right.tr[1]) > (right.bl[1] - right.tl[1]), 'right wing outer stile is taller')
  assert.ok(Math.abs(left.tr[0] - center.tl[0]) < eps && Math.abs(left.br[0] - center.bl[0]) < eps)
  assert.ok(Math.abs(right.tl[0] - center.tr[0]) < eps && Math.abs(right.bl[0] - center.br[0]) < eps)
  const intersectRails = (a, b, c, d) => {
    const s1x = b[0] - a[0], s1y = b[1] - a[1]
    const s2x = d[0] - c[0], s2y = d[1] - c[1]
    const s = (-s1y * (a[0] - c[0]) + s1x * (a[1] - c[1])) / (-s2x * s1y + s1x * s2y)
    return [c[0] + s * s2x, c[1] + s * s2y]
  }
  const leftVp = intersectRails(left.tl, left.tr, left.bl, left.br)
  assert.ok(Math.abs(leftVp[1] - geometry.horizonY) < eps, 'left rails vanish on horizon')
  assert.ok(leftVp[0] > left.tr[0], 'left wing vanishing point is to the right of its inner hinge')
  const rightVp = intersectRails(right.tl, right.tr, right.bl, right.br)
  assert.ok(Math.abs(rightVp[1] - geometry.horizonY) < eps, 'right rails vanish on horizon')
  assert.ok(rightVp[0] < right.tl[0], 'right wing vanishing point is to the left of its inner hinge')
  assert.equal(geometry.feet.length, 4)
  for (const foot of geometry.feet) {
    assert.ok(Math.abs(foot.tl[0] - foot.bl[0]) < eps && Math.abs(foot.tr[0] - foot.br[0]) < eps)
    assert.ok(foot.bl[1] > geometry.horizonY && foot.bl[1] < 0.945 * 720 && foot.br[1] < 0.945 * 720)
  }

  // Setback places the screen's floor line behind the character and shrinks its apparent size.
  assert.ok(geometry.floorY < 0.945 * 720)
  assert.ok(geometry.centerScale > 0.4 && geometry.centerScale < 0.8, 'setback scale shrinks the screen')
  const spanX = Math.max(left.tl[0], right.tr[0]) - Math.min(left.tl[0], right.tr[0])
  assert.ok(spanX < 0.34 * 1280, 'apparent screen span stays modest behind the character')
  assert.ok(center.tl[1] > 720 * 0.28, 'screen top stays below the character head zone')

  const seed = { x: 0.5, y: 0.5, radius: 2, speed: 10, sway: 5, phase: 0, alpha: 0.5, angle: 0.25 }
  const emberStart = stage.computeStageParticle(seed, 'ember', 0, 1000, 800)
  const emberLater = stage.computeStageParticle(seed, 'ember', 2, 1000, 800)
  assert.ok(emberLater.y < emberStart.y, 'embers should rise')
  const motesStart = stage.computeStageParticle(seed, 'motes', 0, 1000, 800)
  const motesLater = stage.computeStageParticle(seed, 'motes', 2, 1000, 800)
  assert.ok(motesLater.y > motesStart.y, 'motes should fall')
  const leafStart = stage.computeStageParticle(seed, 'leaf', 0, 1000, 800)
  const leafLater = stage.computeStageParticle(seed, 'leaf', 2, 1000, 800)
  assert.notEqual(leafLater.x, leafStart.x, 'leaves should drift sideways')
  for (const element of elements) {
    const motion = stage.STAGE_ELEMENT_THEMES[element].motion
    for (const time of [0, 3.5, 12]) {
      const particle = stage.computeStageParticle(seed, motion, time, 1000, 800)
      assert.ok(particle.x >= 0 && particle.x <= 1000)
      assert.ok(particle.y >= 0 && particle.y <= 800)
      assert.ok(particle.alpha >= 0 && particle.alpha <= 1)
    }
  }
  const layer = await server.ssrLoadModule('/src/utils/wallpaperStageLayer.ts')
  const seen = []
  const stopListening = layer.onSharedStageContext((context) => seen.push(context))
  assert.equal(seen.length, 0)
  layer.registerSharedStageContext('gl-1', 'canvas-1')
  assert.equal(seen.length, 1)
  assert.equal(seen[0].gl, 'gl-1')
  assert.equal(layer.getStageFrame(), null)
  let providerCalls = 0
  const stopProvider = layer.setStageFrameProvider(() => {
    providerCalls++
    return { texture: 'stage-texture' }
  })
  assert.equal(layer.getStageFrame().texture, 'stage-texture')
  assert.equal(providerCalls, 1)
  layer.registerSharedStageContext('gl-1', 'canvas-1')
  assert.equal(seen.length, 1)
  layer.registerSharedStageContext('gl-2', 'canvas-2')
  assert.equal(seen.length, 2)
  assert.equal(seen[1].gl, 'gl-2')
  stopProvider()
  assert.equal(layer.getStageFrame(), null)
  stopListening()
  layer.registerSharedStageContext('gl-3', 'canvas-3')
  assert.equal(seen.length, 2)
  console.log('wallpaper stage PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_stage_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper stage PASS" in result.stdout


def test_wallpaper_stage_component_contract():
    pkg = (VIEWER / "package.json").read_text()
    stage_path = VIEWER / "src" / "components" / "WallpaperPixiStage.vue"
    assert stage_path.is_file(), "missing WallpaperPixiStage.vue"
    stage = stage_path.read_text()
    spine = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()

    assert '"pixi.js": "8.24.0"' in pkg
    for token in [
        "import { Application",
        "from 'pixi.js'",
        "await app.init(",
        "preference: ['webgl']",
        "context: shared.gl",
        "RenderTexture.create",
        "onSharedStageContext",
        "setStageFrameProvider",
        "getGlSource",
        "renderer.resetState()",
        "renderer.render({ container: app.stage, target, clear: false })",
        "geometry?.resetState?.()",
        "requestAnimationFrame",
        "backgroundAlpha: 0",
        "autoStart: false",
        "computeStageLayout",
        "FillGradient",
        "useReducedMotion",
        "shouldAnimateStage",
        "visibilitychange",
        "document.hidden",
        "disposed",
        "app.destroy(",
        "removeView: false",
        "children: true",
        "texture: true",
        "textureSource: true",
        "catch",
        'aria-hidden="true"',
        "pointer-events-none",
        "z-0",
        "bd2-pixi-stage",
        "data-stage-state",
        "data-stage-motion",
        "defineProps<{ enabled?: boolean }>",
        "data-stage-enabled",
        "data-stage-element",
        "bd2-pixi-stage--off",
        "props.enabled",
        "STAGE_ELEMENT_THEMES",
        "normalizeStageElement",
        "computeStageParticle",
        "selectedCharacterId",
        "STAGE_MAX_FPS",
        "horizonLayer",
        "useResolvedStageTheme",
        "resolveStagePalette",
        "STAGE_ELEMENT_THEMES_BY_THEME",
        "data-stage-theme",
        'data-stage-theme="paper"',
        "#F7F1E6",
        "palette.beam",
        "palette.pool",
        "palette.depth",
        "depth.screen",
        "depth.sunlight",
        "screen.embroidery",
        "silk",
        "drawSunlight",
        "drawPaperScreen",
        "drawSuzhouEmbroidery",
        "computeScreenPerspective",
        "screenLayer",
        "palette.night",
        "night.bokeh",
        "night.spots",
        "night.strip",
        "night.mist",
        "night.ring",
        "bokehLayer",
        "spotLayer",
        "ringLayer",
        "drawBokeh",
        "drawNightSpots",
        "drawPulseRing",
    ]:
        assert token in stage, f"stage component missing token: {token}"
    assert "drawPaperRunway" not in stage
    assert "<canvas" not in stage and "bd2-pixi-stage__canvas" not in stage
    assert "app.ticker" not in stage and "app.screen" not in stage
    assert "drawPaperScreen(backgroundLayer" not in stage
    assert "STAGE_PAPER_DEPTH" in (VIEWER / "src" / "utils" / "wallpaperStage.ts").read_text()

    assert '<WallpaperPixiStage :enabled="store.pixiStageEnabled" />' in spine
    stage_pos = spine.index("<WallpaperPixiStage")
    spine_pos = spine.index('ref="container"')
    assert stage_pos < spine_pos, "Pixi stage must mount below the Spine container"
    assert "z-10" in spine[spine_pos:spine_pos + 160]


def test_stage_hit_layer_and_lighting_contracts():
    spine = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    stage = (VIEWER / "src" / "components" / "WallpaperPixiStage.vue").read_text()
    assert 'class="character-hit-layer pointer-events-auto absolute inset-0 z-30"' in spine, \
        "hit layer must re-enable pointer events inside the pointer-events-none wallpaper root"
    for token in ["beamLayer", "auraLayer"]:
        assert token in stage, f"stage lighting layer missing: {token}"

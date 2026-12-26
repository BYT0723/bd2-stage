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

  const elements = ['fire', 'water', 'wind', 'light', 'dark', 'none']
  const motions = new Set()
  for (const element of elements) {
    const theme = stage.STAGE_ELEMENT_THEMES[element]
    assert.equal(typeof theme.accent, 'number')
    assert.equal(typeof theme.light, 'number')
    assert.equal(typeof theme.particle, 'number')
    assert.equal(typeof theme.motion, 'string')
    motions.add(theme.motion)
  }
  assert.equal(motions.size, elements.length, 'each element must have a distinct motion')
  assert.equal(stage.STAGE_ELEMENT_THEMES.fire.accent, 0xff7c36)
  assert.equal(stage.STAGE_ELEMENT_THEMES.water.accent, 0x58b7ff)
  assert.equal(stage.STAGE_ELEMENT_THEMES.wind.accent, 0x8fd89a)
  assert.equal(stage.STAGE_ELEMENT_THEMES.light.accent, 0xffe28a)
  assert.equal(stage.STAGE_ELEMENT_THEMES.dark.accent, 0x9d7ccc)
  assert.equal(stage.STAGE_ELEMENT_THEMES.none.accent, 0xe8b36a)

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
        "resizeTo: host",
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
        "removeView: true",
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
        "app.ticker.maxFPS = STAGE_MAX_FPS",
        "horizonLayer",
    ]:
        assert token in stage, f"stage component missing token: {token}"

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

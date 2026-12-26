<script setup lang="ts">
// Source: https://github.com/pixijs/pixijs/blob/dev/src/app/__docs__/app.md
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Application, Container, FillGradient, Graphics } from 'pixi.js'
import { useReducedMotion } from '@/composables/useReducedMotion'
import { useCharacterStore } from '@/stores/characterStore'
import {
  computeStageLayout,
  computeStageParticle,
  normalizeStageElement,
  shouldAnimateStage,
  STAGE_ELEMENT_THEMES,
  STAGE_MAX_FPS,
  type StageElement,
  type StageParticleMotion,
  type StageParticleSeed,
} from '@/utils/wallpaperStage'

const props = withDefaults(defineProps<{ enabled?: boolean }>(), { enabled: true })

const host = ref<HTMLDivElement | null>(null)
const canvas = ref<HTMLCanvasElement | null>(null)
const stageState = ref<'pending' | 'ready' | 'fallback'>('pending')
const stageMotion = ref<'static' | 'animating'>('static')
const stageElement = ref<StageElement>('none')
const reducedMotion = useReducedMotion()
const store = useCharacterStore()
const layout = ref(computeStageLayout(store))

let activeApp: Application | null = null
let disposed = false
let hidden = false
let observer: ResizeObserver | null = null
let stageTime = 0
let backgroundLayer: Graphics | null = null
let auraLayer: Graphics | null = null
let beamLayer: Graphics | null = null
let horizonLayer: Graphics | null = null
let poolLayer: Graphics | null = null
let shadowLayer: Graphics | null = null
let glowLayer: Graphics | null = null
let dustLayer: Container | null = null
let dustNodes: Graphics[] = []

const DUST_COUNT = computeStageLayout({}).dustCount
const dustSeeds: StageParticleSeed[] = Array.from({ length: DUST_COUNT }, (_, index) => {
  const hash = Math.abs(Math.sin((index + 1) * 12.9898) * 43758.5453) % 1
  const hashY = Math.abs(Math.sin((index + 2) * 78.233) * 12345.6789) % 1
  const hashAngle = Math.abs(Math.sin((index + 3) * 37.719) * 9876.543) % 1
  return {
    x: 0.06 + hash * 0.88,
    y: hashY,
    radius: 1.1 + hash * 2,
    speed: 4 + hash * 9,
    sway: 8 + hash * 18,
    phase: hash * Math.PI * 2,
    alpha: 0.24 + hash * 0.34,
    angle: hashAngle * Math.PI * 2,
  }
})

function rgba(color: number, alpha: number): string {
  const red = (color >> 16) & 0xff
  const green = (color >> 8) & 0xff
  const blue = color & 0xff
  return `rgba(${red}, ${green}, ${blue}, ${alpha})`
}

function radialGradient(stops: { offset: number; color: string }[]) {
  return new FillGradient({
    type: 'radial',
    center: { x: 0.5, y: 0.5 },
    innerRadius: 0,
    outerCenter: { x: 0.5, y: 0.5 },
    outerRadius: 0.5,
    colorStops: stops,
    textureSpace: 'local',
  })
}

function drawParticleShape(node: Graphics, seed: StageParticleSeed, motion: StageParticleMotion) {
  const theme = STAGE_ELEMENT_THEMES[stageElement.value]
  node.clear()
  node.rotation = seed.angle
  switch (motion) {
    case 'leaf':
      node.ellipse(0, 0, seed.radius * 2.3, seed.radius * 0.9).fill(rgba(theme.particle, 0.28))
      node.ellipse(0, 0, seed.radius * 1.5, seed.radius * 0.5).fill(rgba(theme.light, 0.85))
      break
    case 'smoke':
      node.circle(0, 0, seed.radius * 2.4).fill(rgba(theme.accent, 0.12))
      node.circle(0, 0, seed.radius * 1.3).fill(rgba(theme.light, 0.28))
      break
    case 'drift':
      node.circle(0, 0, seed.radius * 2.1).fill(rgba(theme.accent, 0.18))
      node.circle(0, 0, seed.radius * 0.65).fill(rgba(theme.light, 0.92))
      break
    case 'ember':
      node.circle(0, 0, seed.radius * 2.1).fill(rgba(theme.particle, 0.24))
      node.circle(0, 0, seed.radius * 0.8).fill(rgba(theme.light, 0.95))
      break
    case 'motes':
      node.circle(0, 0, seed.radius * 2.6).fill(rgba(theme.accent, 0.2))
      node.circle(0, 0, seed.radius * 0.85).fill(rgba(theme.light, 0.95))
      break
    case 'dust':
    default:
      node.circle(0, 0, seed.radius * 2.2).fill(rgba(theme.accent, 0.22))
      node.circle(0, 0, seed.radius * 0.75).fill(rgba(theme.light, 0.82))
      break
  }
}

function styleParticles() {
  const motion = STAGE_ELEMENT_THEMES[stageElement.value].motion
  dustNodes.forEach((node, index) => {
    const seed = dustSeeds[index]
    if (seed) drawParticleShape(node, seed, motion)
  })
}

function drawScene() {
  const app = activeApp
  if (
    !app ||
    !backgroundLayer ||
    !auraLayer ||
    !beamLayer ||
    !horizonLayer ||
    !poolLayer ||
    !shadowLayer ||
    !glowLayer
  ) return
  const width = app.screen.width
  const height = app.screen.height
  if (!width || !height) return

  const theme = STAGE_ELEMENT_THEMES[stageElement.value]
  const gold = 0xd9b26a
  const { anchor, pool } = layout.value
  const anchorX = anchor.x * width
  const anchorY = anchor.y * height

  backgroundLayer.clear()
  backgroundLayer.rect(0, 0, width, height).fill(new FillGradient({
    type: 'linear',
    start: { x: 0.5, y: 0 },
    end: { x: 0.5, y: 1 },
    colorStops: [
      { offset: 0, color: '#09080d' },
      { offset: 0.52, color: '#141017' },
      { offset: 1, color: '#07070b' },
    ],
    textureSpace: 'local',
  }))

  auraLayer.clear()
  auraLayer.ellipse(anchorX, height * 0.44, width * 0.48, height * 0.55).fill(radialGradient([
    { offset: 0, color: rgba(theme.accent, 0.2) },
    { offset: 0.45, color: rgba(theme.accent, 0.08) },
    { offset: 1, color: rgba(theme.accent, 0) },
  ]))

  const beamTopHalf = width * 0.075
  const beamBottomHalf = pool.width * width * 0.36
  beamLayer.clear()
  beamLayer
    .moveTo(anchorX - beamTopHalf, 0)
    .lineTo(anchorX + beamTopHalf, 0)
    .lineTo(anchorX + beamBottomHalf, anchorY)
    .lineTo(anchorX - beamBottomHalf, anchorY)
    .closePath()
    .fill(new FillGradient({
      type: 'linear',
      start: { x: 0.5, y: 0 },
      end: { x: 0.5, y: 1 },
      colorStops: [
        { offset: 0, color: rgba(theme.light, 0.16) },
        { offset: 0.6, color: rgba(theme.light, 0.05) },
        { offset: 1, color: rgba(theme.light, 0) },
      ],
      textureSpace: 'local',
    }))

  horizonLayer.clear()
  horizonLayer
    .moveTo(width * 0.1, anchorY)
    .lineTo(width * 0.9, anchorY)
    .lineTo(width, height)
    .lineTo(0, height)
    .closePath()
    .fill(new FillGradient({
      type: 'linear',
      start: { x: 0.5, y: 0 },
      end: { x: 0.5, y: 1 },
      colorStops: [
        { offset: 0, color: rgba(theme.accent, 0.07) },
        { offset: 0.55, color: rgba(theme.accent, 0.02) },
        { offset: 1, color: rgba(theme.accent, 0) },
      ],
      textureSpace: 'local',
    }))
  horizonLayer.rect(0, anchorY - 1, width, 2).fill(new FillGradient({
    type: 'linear',
    start: { x: 0, y: 0.5 },
    end: { x: 1, y: 0.5 },
    colorStops: [
      { offset: 0, color: rgba(gold, 0) },
      { offset: 0.32, color: rgba(gold, 0.18) },
      { offset: 0.52, color: rgba(theme.light, 0.34) },
      { offset: 0.68, color: rgba(gold, 0.18) },
      { offset: 1, color: rgba(gold, 0) },
    ],
    textureSpace: 'local',
  }))
  horizonLayer
    .ellipse(pool.cx * width, pool.cy * height, pool.width * width * 0.66, pool.height * height * 0.9)
    .stroke({ width: 1.2, color: gold, alpha: 0.22 })

  poolLayer.clear()
  poolLayer.ellipse(pool.cx * width, pool.cy * height, pool.width * width * 0.68, pool.height * height * 0.82).fill(radialGradient([
    { offset: 0, color: rgba(theme.light, 0.34) },
    { offset: 0.42, color: rgba(theme.accent, 0.18) },
    { offset: 0.78, color: rgba(theme.accent, 0.06) },
    { offset: 1, color: rgba(theme.accent, 0) },
  ]))

  shadowLayer.clear()
  shadowLayer.ellipse(anchorX, anchorY, pool.width * width * 0.26, pool.height * height * 0.5).fill(radialGradient([
    { offset: 0, color: 'rgba(0,0,0,0.72)' },
    { offset: 0.55, color: 'rgba(0,0,0,0.32)' },
    { offset: 1, color: 'rgba(0,0,0,0)' },
  ]))

  glowLayer.clear()
  glowLayer.position.set(anchorX, height * 0.46)
  glowLayer.ellipse(0, 0, width * 0.26, height * 0.36).fill(radialGradient([
    { offset: 0, color: rgba(theme.light, 0.26) },
    { offset: 0.42, color: rgba(theme.accent, 0.12) },
    { offset: 1, color: rgba(theme.accent, 0) },
  ]))

  updateScene(0, false)
}

function updateScene(deltaMs: number, advanceTime = true) {
  const app = activeApp
  if (!app) return
  if (advanceTime) stageTime += deltaMs * 0.001

  const theme = STAGE_ELEMENT_THEMES[stageElement.value]
  const pulse = 0.5 + 0.5 * Math.sin(stageTime * 0.65)
  if (glowLayer) {
    glowLayer.alpha = 0.55 + pulse * 0.28
    glowLayer.scale.set(0.97 + pulse * 0.045)
  }

  const width = app.screen.width
  const height = app.screen.height
  dustNodes.forEach((node, index) => {
    const seed = dustSeeds[index]
    if (!seed) return
    const particle = computeStageParticle(seed, theme.motion, stageTime, width, height)
    node.position.set(particle.x, particle.y)
    node.alpha = particle.alpha
    if (theme.motion === 'leaf') {
      node.rotation = seed.angle + Math.sin(stageTime * 0.55 + seed.phase) * 0.5
    }
  })
}

function buildScene(app: Application) {
  backgroundLayer = new Graphics()
  auraLayer = new Graphics()
  beamLayer = new Graphics()
  horizonLayer = new Graphics()
  poolLayer = new Graphics()
  shadowLayer = new Graphics()
  glowLayer = new Graphics()
  dustLayer = new Container()
  dustNodes = dustSeeds.map(() => new Graphics())
  styleParticles()
  dustNodes.forEach(node => dustLayer?.addChild(node))
  app.stage.addChild(backgroundLayer, auraLayer, beamLayer, horizonLayer, poolLayer, shadowLayer, glowLayer, dustLayer)
  drawScene()
}

function redrawScene() {
  drawScene()
  if (activeApp && stageMotion.value === 'static') activeApp.render()
}

function applyMotionMode(app: Application | null = activeApp) {
  if (!app) return
  if (shouldAnimateStage(reducedMotion.value, hidden, props.enabled)) {
    stageMotion.value = 'animating'
    app.start()
    return
  }
  // prefers-reduced-motion / hidden tab: render one static frame and never advance the ticker.
  stageMotion.value = 'static'
  app.stop()
  stageTime = 0
  updateScene(0, false)
  app.render()
}

function handleVisibilityChange() {
  hidden = typeof document !== 'undefined' && document.hidden
  applyMotionMode()
}

function handleResize() {
  const app = activeApp
  if (!app) return
  app.resize()
  redrawScene()
}

watch(reducedMotion, () => applyMotionMode())
watch(() => props.enabled, () => applyMotionMode())

watch(
  () => store.characters.find(character => character.id === store.selectedCharacterId)?.elem,
  (element) => {
    stageElement.value = normalizeStageElement(element)
    styleParticles()
    redrawScene()
  },
  { immediate: true },
)

watch(
  () => [store.roleScale, store.roleOffsetX, store.roleOffsetY] as const,
  () => {
    layout.value = computeStageLayout(store)
    redrawScene()
  },
)

onMounted(async () => {
  hidden = typeof document !== 'undefined' && document.hidden
  document.addEventListener('visibilitychange', handleVisibilityChange)
  layout.value = computeStageLayout(store)
  const hostEl = host.value
  const canvasEl = canvas.value
  if (!hostEl || !canvasEl) return

  const app = new Application()
  try {
    await app.init({
      canvas: canvasEl,
      preference: ['webgl'],
      resizeTo: hostEl,
      antialias: true,
      autoDensity: true,
      resolution: Math.min(window.devicePixelRatio || 1, 2),
      backgroundAlpha: 0,
      autoStart: false,
    })
  } catch {
    // WebGL unavailable: keep the CSS fallback gradient and never throw.
    try {
      app.destroy()
    } catch {
      // destroy can throw when init() did not resolve.
    }
    stageState.value = 'fallback'
    stageMotion.value = 'static'
    return
  }

  if (disposed) {
    try {
      app.destroy({ removeView: true }, { children: true, texture: true, textureSource: true })
    } catch {
      // ignore teardown errors after unmount
    }
    return
  }

  activeApp = app
  stageState.value = 'ready'
  buildScene(app)
  app.ticker.add(ticker => updateScene(ticker.deltaMS))
  app.ticker.maxFPS = STAGE_MAX_FPS
  applyMotionMode(app)
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(handleResize)
    observer.observe(hostEl)
  }
})

onBeforeUnmount(() => {
  disposed = true
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  observer?.disconnect()
  observer = null
  stageMotion.value = 'static'
  backgroundLayer = null
  auraLayer = null
  beamLayer = null
  horizonLayer = null
  poolLayer = null
  shadowLayer = null
  glowLayer = null
  dustLayer = null
  dustNodes = []
  const app = activeApp
  activeApp = null
  if (app) {
    try {
      app.destroy({ removeView: true }, { children: true, texture: true, textureSource: true })
    } catch {
      // leave cleanly even if the renderer was already lost
    }
  }
})
</script>

<template>
  <div
    ref="host"
    class="bd2-pixi-stage absolute inset-0 z-0 overflow-hidden pointer-events-none"
    :class="{ 'bd2-pixi-stage--off': !props.enabled }"
    aria-hidden="true"
    :data-stage-state="stageState"
    :data-stage-motion="stageMotion"
    :data-stage-enabled="props.enabled"
    :data-stage-element="stageElement"
  >
    <canvas ref="canvas" class="bd2-pixi-stage__canvas" aria-hidden="true"></canvas>
  </div>
</template>

<style scoped>
.bd2-pixi-stage {
  background:
    radial-gradient(ellipse 50% 46% at 50% 44%, rgba(232, 179, 106, 0.16), transparent 70%),
    radial-gradient(ellipse 46% 19% at 52% 94%, rgba(242, 234, 216, 0.18), rgba(217, 178, 106, 0.12) 38%, transparent 74%),
    linear-gradient(180deg, #09080d 0%, #141017 52%, #07070b 100%);
}
.bd2-pixi-stage--off {
  background: linear-gradient(180deg, #0a0a0e 0%, #0d0c11 55%, #07070b 100%);
}
.bd2-pixi-stage--off .bd2-pixi-stage__canvas {
  display: none;
}
.bd2-pixi-stage__canvas {
  display: block;
  width: 100%;
  height: 100%;
}
</style>

<script setup lang="ts">
// Source: https://github.com/pixijs/pixijs/blob/dev/src/app/__docs__/app.md
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Application, Container, FillGradient, Graphics, RenderTexture } from 'pixi.js'
import { useReducedMotion } from '@/composables/useReducedMotion'
import { useResolvedStageTheme } from '@/composables/useStageTheme'
import { useCharacterStore } from '@/stores/characterStore'
import {
  computeScreenPerspective,
  computeStageLayout,
  computeStageParticle,
  normalizeStageElement,
  resolveStagePalette,
  shouldAnimateStage,
  STAGE_ELEMENT_THEMES_BY_THEME,
  STAGE_GLOW_PULSE,
  STAGE_MAX_FPS,
  type StageDepthPalette,
  type StageNightPalette,
  type StageScreenPalette,
  type StageElement,
  type StageParticleMotion,
  type StageParticleSeed,
  type StageTheme,
  type StageThemePalette,
} from '@/utils/wallpaperStage'
import {
  onSharedStageContext,
  setStageFrameProvider,
  type SharedStageContext,
} from '@/utils/wallpaperStageLayer'

const props = withDefaults(defineProps<{ enabled?: boolean }>(), { enabled: true })

const host = ref<HTMLDivElement | null>(null)
const stageState = ref<'pending' | 'ready' | 'fallback'>('pending')
const stageMotion = ref<'static' | 'animating'>('static')
const stageElement = ref<StageElement>('none')
const reducedMotion = useReducedMotion()
const store = useCharacterStore()
const stageTheme = useResolvedStageTheme()
const layout = ref(computeStageLayout(store))

let activeApp: Application | null = null
let renderTexture: RenderTexture | null = null
let stageGl: SharedStageContext['gl'] | null = null
let stageWidth = 0
let stageHeight = 0
let stageResolution = 1
let disposed = false
let hidden = false
let observer: ResizeObserver | null = null
let unsubscribeContext: (() => void) | null = null
let unregisterProvider: (() => void) | null = null
let rafId = 0
let lastTickAt = 0
let sharedCanvas: HTMLCanvasElement | null = null
let sharedContextLost: ((event: Event) => void) | null = null
let sharedContextRestored: (() => void) | null = null
let stageTime = 0
let backgroundLayer: Graphics | null = null
let bokehLayer: Graphics | null = null
let auraLayer: Graphics | null = null
let beamLayer: Graphics | null = null
let spotLayer: Container | null = null
let spotLeft: Graphics | null = null
let spotRight: Graphics | null = null
let horizonLayer: Graphics | null = null
let poolLayer: Graphics | null = null
let ringLayer: Graphics | null = null
let screenLayer: Graphics | null = null
let shadowLayer: Graphics | null = null
let glowLayer: Graphics | null = null
let dustLayer: Container | null = null
let dustNodes: Graphics[] = []
let currentPalette: StageThemePalette | null = null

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

interface ScreenPanel {
  tl: [number, number]
  tr: [number, number]
  br: [number, number]
  bl: [number, number]
}

interface ScreenPanels {
  left: ScreenPanel
  center: ScreenPanel
  right: ScreenPanel
}

function tracePanel(g: Graphics, panel: ScreenPanel, dx = 0, dy = 0) {
  return g
    .moveTo(panel.tl[0] + dx, panel.tl[1] + dy)
    .lineTo(panel.tr[0] + dx, panel.tr[1] + dy)
    .lineTo(panel.br[0] + dx, panel.br[1] + dy)
    .lineTo(panel.bl[0] + dx, panel.bl[1] + dy)
    .closePath()
}

function panelPoint(panel: ScreenPanel, u: number, v: number): [number, number] {
  const topX = panel.tl[0] + (panel.tr[0] - panel.tl[0]) * u
  const topY = panel.tl[1] + (panel.tr[1] - panel.tl[1]) * u
  const bottomX = panel.bl[0] + (panel.br[0] - panel.bl[0]) * u
  const bottomY = panel.bl[1] + (panel.br[1] - panel.bl[1]) * u
  return [topX + (bottomX - topX) * v, topY + (bottomY - topY) * v]
}

function panelSize(panel: ScreenPanel): [number, number] {
  return [
    (Math.hypot(panel.tr[0] - panel.tl[0], panel.tr[1] - panel.tl[1])
      + Math.hypot(panel.br[0] - panel.bl[0], panel.br[1] - panel.bl[1])) / 2,
    (Math.hypot(panel.bl[0] - panel.tl[0], panel.bl[1] - panel.tl[1])
      + Math.hypot(panel.br[0] - panel.tr[0], panel.br[1] - panel.tr[1])) / 2,
  ]
}

function mapLocal(
  panel: ScreenPanel,
  u: number,
  v: number,
  ox: number,
  oy: number,
  panelWidth: number,
  panelHeight: number,
): [number, number] {
  return panelPoint(panel, u + ox / panelWidth, v + oy / panelHeight)
}

function traceLocalEllipse(
  g: Graphics,
  panel: ScreenPanel,
  u: number,
  v: number,
  cx: number,
  cy: number,
  rx: number,
  ry: number,
  rotation: number,
  panelWidth: number,
  panelHeight: number,
  segments = 16,
) {
  const cos = Math.cos(rotation)
  const sin = Math.sin(rotation)
  for (let index = 0; index <= segments; index += 1) {
    const angle = (index / segments) * Math.PI * 2
    const ex = Math.cos(angle) * rx
    const ey = Math.sin(angle) * ry
    const [x, y] = mapLocal(panel, u, v, cx + ex * cos - ey * sin, cy + ex * sin + ey * cos, panelWidth, panelHeight)
    if (index === 0) g.moveTo(x, y)
    else g.lineTo(x, y)
  }
  return g.closePath()
}

function traceLocalPolygon(
  g: Graphics,
  panel: ScreenPanel,
  u: number,
  v: number,
  points: Array<[number, number]>,
  panelWidth: number,
  panelHeight: number,
) {
  points.forEach(([ox, oy], index) => {
    const [x, y] = mapLocal(panel, u, v, ox, oy, panelWidth, panelHeight)
    if (index === 0) g.moveTo(x, y)
    else g.lineTo(x, y)
  })
  return g.closePath()
}

function strokePanelCurve(
  g: Graphics,
  panel: ScreenPanel,
  from: [number, number],
  control: [number, number],
  to: [number, number],
  width: number,
  color: number,
  alpha: number,
) {
  for (let index = 0; index <= 14; index += 1) {
    const t = index / 14
    const inv = 1 - t
    const u = inv * inv * from[0] + 2 * inv * t * control[0] + t * t * to[0]
    const v = inv * inv * from[1] + 2 * inv * t * control[1] + t * t * to[1]
    const [x, y] = panelPoint(panel, u, v)
    if (index === 0) g.moveTo(x, y)
    else g.lineTo(x, y)
  }
  g.stroke({ width, color, alpha })
}

function drawLeaf(
  g: Graphics,
  panel: ScreenPanel,
  u: number,
  v: number,
  length: number,
  halfWidth: number,
  angle: number,
  color: number,
  lineColor: number,
  panelWidth: number,
  panelHeight: number,
  px: number,
  alpha = 0.86,
) {
  const cos = Math.cos(angle)
  const sin = Math.sin(angle)
  const steps = 8
  const upper: Array<[number, number]> = []
  const lower: Array<[number, number]> = []
  for (let index = 0; index <= steps; index += 1) {
    const t = index / steps
    const along = length * t
    const width = Math.sin(Math.PI * t) * halfWidth
    upper.push([along * cos - width * sin, along * sin + width * cos])
    lower.push([along * cos + width * sin, along * sin - width * cos])
  }
  const points = [...upper, ...lower.reverse()]
  traceLocalPolygon(g, panel, u, v, points, panelWidth, panelHeight).fill(rgba(color, alpha))
  traceLocalPolygon(g, panel, u, v, points, panelWidth, panelHeight)
    .stroke({ width: Math.max(0.7, px * 0.65), color: lineColor, alpha: 0.5 })
  const [vx0, vy0] = mapLocal(panel, u, v, 0, 0, panelWidth, panelHeight)
  const [vx1, vy1] = mapLocal(panel, u, v, cos * length * 0.9, sin * length * 0.9, panelWidth, panelHeight)
  g.moveTo(vx0, vy0).lineTo(vx1, vy1).stroke({ width: Math.max(0.6, px * 0.5), color: lineColor, alpha: 0.5 })
}

function drawBlossom(
  g: Graphics,
  panel: ScreenPanel,
  u: number,
  v: number,
  size: number,
  rotation: number,
  screen: StageScreenPalette,
  panelWidth: number,
  panelHeight: number,
  px: number,
) {
  const palette = screen.embroidery
  for (let petal = 0; petal < 5; petal += 1) {
    const angle = rotation + (petal / 5) * Math.PI * 2
    const distance = size * 0.54
    const cx = Math.cos(angle) * distance
    const cy = Math.sin(angle) * distance
    traceLocalEllipse(g, panel, u, v, cx, cy, size * 0.54, size * 0.32, angle, panelWidth, panelHeight)
      .fill(rgba(palette.petal, 0.96))
    traceLocalEllipse(g, panel, u, v, cx, cy, size * 0.54, size * 0.32, angle, panelWidth, panelHeight)
      .stroke({ width: Math.max(0.7, px * 0.6), color: palette.petalShade, alpha: 0.55 })
    traceLocalEllipse(g, panel, u, v, cx * 0.72, cy * 0.72, size * 0.27, size * 0.1, angle, panelWidth, panelHeight)
      .fill(rgba(palette.petalShade, 0.22))
  }
  traceLocalEllipse(g, panel, u, v, 0, 0, size * 0.17, size * 0.17, 0, panelWidth, panelHeight)
    .fill(rgba(palette.petalHeart, 0.85))
  for (let node = 0; node < 5; node += 1) {
    const angle = rotation + 0.35 + (node / 5) * Math.PI * 2
    traceLocalEllipse(
      g, panel, u, v,
      Math.cos(angle) * size * 0.25, Math.sin(angle) * size * 0.25,
      size * 0.045, size * 0.045, 0, panelWidth, panelHeight, 10,
    ).fill(rgba(palette.petalHeart, 0.78))
  }
}

function drawBird(
  g: Graphics,
  panel: ScreenPanel,
  u: number,
  v: number,
  size: number,
  screen: StageScreenPalette,
  panelWidth: number,
  panelHeight: number,
  px: number,
) {
  const palette = screen.embroidery
  // Tail feathers, thin legs, rounded body, head and beak: a small perched songbird facing left.
  traceLocalPolygon(g, panel, u, v, [
    [size * 0.28, size * 0.04],
    [size * 1.62, size * 0.92],
    [size * 1.46, size * 0.62],
    [size * 0.44, size * 0.26],
  ], panelWidth, panelHeight).fill(rgba(palette.birdWing, 0.86))
  traceLocalPolygon(g, panel, u, v, [
    [size * 0.30, size * 0.24],
    [size * 1.34, size * 0.98],
    [size * 1.22, size * 0.70],
    [size * 0.40, size * 0.38],
  ], panelWidth, panelHeight).fill(rgba(palette.branch, 0.58))

  for (const legX of [size * 0.02, size * 0.26]) {
    const [lx0, ly0] = mapLocal(panel, u, v, legX, size * 0.42, panelWidth, panelHeight)
    const [lx1, ly1] = mapLocal(panel, u, v, legX - size * 0.04, size * 0.82, panelWidth, panelHeight)
    g.moveTo(lx0, ly0).lineTo(lx1, ly1).stroke({ width: Math.max(0.8, px * 0.85), color: palette.birdBeak, alpha: 0.86 })
    const [fx0, fx1] = [lx1 - size * 0.1, lx1 + size * 0.1]
    const [tx0, ty0] = [fx0, ly1 + size * 0.02]
    const [tx1, ty1] = [fx1, ly1 + size * 0.02]
    g.moveTo(lx1, ly1).lineTo(tx0, ty0)
    g.moveTo(lx1, ly1).lineTo(tx1, ty1)
      .stroke({ width: Math.max(0.8, px * 0.7), color: palette.birdBeak, alpha: 0.72 })
  }

  traceLocalEllipse(g, panel, u, v, 0, 0, size * 0.95, size * 0.62, -0.22, panelWidth, panelHeight)
    .fill(rgba(palette.birdBody, 0.96))
  traceLocalEllipse(g, panel, u, v, 0, 0, size * 0.95, size * 0.62, -0.22, panelWidth, panelHeight)
    .stroke({ width: Math.max(0.8, px * 0.7), color: palette.branch, alpha: 0.5 })
  traceLocalEllipse(g, panel, u, v, size * 0.10, size * 0.25, size * 0.60, size * 0.34, -0.18, panelWidth, panelHeight)
    .fill(rgba(palette.birdBreast, 0.9))
  traceLocalEllipse(g, panel, u, v, -size * 0.72, -size * 0.48, size * 0.43, size * 0.42, 0, panelWidth, panelHeight)
    .fill(rgba(palette.birdBody, 0.96))
  traceLocalPolygon(g, panel, u, v, [
    [-size * 1.00, -size * 0.54],
    [-size * 1.42, -size * 0.42],
    [-size * 1.00, -size * 0.30],
  ], panelWidth, panelHeight).fill(rgba(palette.birdBeak, 0.95))
  traceLocalEllipse(g, panel, u, v, -size * 0.82, -size * 0.56, size * 0.085, size * 0.085, 0, panelWidth, panelHeight, 10)
    .fill(rgba(0x2e2118, 0.9))
  traceLocalEllipse(g, panel, u, v, -size * 0.85, -size * 0.59, size * 0.027, size * 0.027, 0, panelWidth, panelHeight, 8)
    .fill(rgba(0xffffff, 0.82))
  traceLocalEllipse(g, panel, u, v, size * 0.10, -size * 0.04, size * 0.62, size * 0.34, -0.28, panelWidth, panelHeight)
    .fill(rgba(palette.birdWing, 0.86))
  traceLocalEllipse(g, panel, u, v, size * 0.10, -size * 0.04, size * 0.62, size * 0.34, -0.28, panelWidth, panelHeight)
    .stroke({ width: Math.max(0.7, px * 0.6), color: palette.branch, alpha: 0.45 })
  for (const step of [0, 1]) {
    const [fx0, fy0] = mapLocal(panel, u, v, size * (0.04 + step * 0.26), -size * 0.14, panelWidth, panelHeight)
    const [fx1, fy1] = mapLocal(panel, u, v, size * (0.34 + step * 0.26), size * (0.06 + step * 0.06), panelWidth, panelHeight)
    g.moveTo(fx0, fy0).lineTo(fx1, fy1).stroke({ width: Math.max(0.6, px * 0.55), color: palette.birdBody, alpha: 0.55 })
  }
}

function drawSuzhouEmbroidery(g: Graphics, panels: ScreenPanels, screen: StageScreenPalette, height: number) {
  const embroidery = screen.embroidery
  const px = Math.max(0.75, height / 720)
  const bloom = height * 0.023
  const bird = height * 0.026
  const left = panels.left
  const center = panels.center
  const right = panels.right
  const [leftW, leftH] = panelSize(left)
  const [centerW, centerH] = panelSize(center)
  const [rightW, rightH] = panelSize(right)

  // Left leaf: a magnolia branch reaching upward across the lit panel.
  strokePanelCurve(g, left, [0.14, 0.84], [0.24, 0.60], [0.50, 0.48], 3.4 * px, embroidery.branch, 0.82)
  strokePanelCurve(g, left, [0.50, 0.48], [0.66, 0.41], [0.84, 0.19], 2.5 * px, embroidery.branch, 0.82)
  strokePanelCurve(g, left, [0.50, 0.48], [0.32, 0.44], [0.12, 0.36], 1.6 * px, embroidery.branchLight, 0.72)
  strokePanelCurve(g, left, [0.66, 0.41], [0.74, 0.34], [0.80, 0.25], 1.3 * px, embroidery.branchLight, 0.68)
  drawLeaf(g, left, 0.25, 0.69, 24 * px, 7 * px, -1.05, embroidery.leaf, embroidery.leafDark, leftW, leftH, px)
  drawLeaf(g, left, 0.43, 0.52, 21 * px, 6 * px, 0.55, embroidery.leafDark, embroidery.leafDark, leftW, leftH, px, 0.78)
  drawLeaf(g, left, 0.61, 0.42, 20 * px, 6 * px, -0.45, embroidery.leaf, embroidery.leafDark, leftW, leftH, px, 0.82)
  drawLeaf(g, left, 0.72, 0.29, 17 * px, 5 * px, 0.42, embroidery.leaf, embroidery.leafDark, leftW, leftH, px, 0.78)
  drawLeaf(g, left, 0.21, 0.40, 17 * px, 5 * px, -2.78, embroidery.leafDark, embroidery.leafDark, leftW, leftH, px, 0.76)
  drawBlossom(g, left, 0.37, 0.56, bloom, 0.35, screen, leftW, leftH, px)
  drawBlossom(g, left, 0.56, 0.40, bloom * 0.94, -0.4, screen, leftW, leftH, px)
  drawBlossom(g, left, 0.81, 0.22, bloom * 0.66, 0.7, screen, leftW, leftH, px)

  // Center panel stays mostly quiet; just one twig continuing over the left hinge.
  strokePanelCurve(g, center, [0.02, 0.32], [0.10, 0.21], [0.26, 0.12], 2.0 * px, embroidery.branch, 0.72)
  drawLeaf(g, center, 0.11, 0.22, 20 * px, 6 * px, -0.85, embroidery.leaf, embroidery.leafDark, centerW, centerH, px, 0.8)
  drawBlossom(g, center, 0.26, 0.12, bloom * 0.62, 0.15, screen, centerW, centerH, px)

  // Right leaf: a blossom branch with a small songbird perched facing the figure.
  strokePanelCurve(g, right, [0.94, 0.78], [0.80, 0.62], [0.62, 0.52], 3.2 * px, embroidery.branch, 0.82)
  strokePanelCurve(g, right, [0.62, 0.52], [0.54, 0.48], [0.40, 0.46], 2.3 * px, embroidery.branch, 0.82)
  strokePanelCurve(g, right, [0.40, 0.46], [0.30, 0.38], [0.20, 0.25], 1.5 * px, embroidery.branchLight, 0.74)
  strokePanelCurve(g, right, [0.64, 0.52], [0.75, 0.46], [0.86, 0.38], 1.6 * px, embroidery.branch, 0.72)
  drawLeaf(g, right, 0.83, 0.65, 21 * px, 6 * px, -0.78, embroidery.leaf, embroidery.leafDark, rightW, rightH, px, 0.8)
  drawLeaf(g, right, 0.50, 0.47, 19 * px, 5.5 * px, 2.45, embroidery.leafDark, embroidery.leafDark, rightW, rightH, px, 0.76)
  drawLeaf(g, right, 0.29, 0.34, 17 * px, 5 * px, -2.3, embroidery.leaf, embroidery.leafDark, rightW, rightH, px, 0.8)
  drawLeaf(g, right, 0.80, 0.43, 17 * px, 5 * px, 0.62, embroidery.leafDark, embroidery.leafDark, rightW, rightH, px, 0.76)
  drawBlossom(g, right, 0.25, 0.30, bloom * 0.82, -0.25, screen, rightW, rightH, px)
  drawBlossom(g, right, 0.83, 0.40, bloom * 0.72, 0.5, screen, rightW, rightH, px)
  drawBird(g, right, 0.54, 0.44, bird, screen, rightW, rightH, px)
}

function drawPaperScreen(
  g: Graphics,
  width: number,
  height: number,
  anchorX: number,
  anchorY: number,
  screen: StageScreenPalette,
) {
  const geometry = computeScreenPerspective(width, height, anchorX, anchorY, screen)
  const panels: ScreenPanels = geometry.panels
  const scale = geometry.centerScale
  const panelList = [panels.left, panels.center, panels.right]
  const silkList = [screen.silk.left, screen.silk.center, screen.silk.right]
  const minX = Math.min(panels.left.tl[0], panels.right.tl[0])
  const maxX = Math.max(panels.left.tr[0], panels.right.tr[0])
  const apparentWidth = maxX - minX
  const centerX = (minX + maxX) / 2

  // Layered umber shadows on the wall, falling right and down away from the upper-left sun.
  const shadowDx = width * screen.shadowOffsetX * scale
  const shadowDy = height * screen.shadowOffsetY * scale
  for (let layer = 2; layer >= 0; layer -= 1) {
    const spread = 1 + layer * 0.42
    for (const panel of panelList) {
      tracePanel(g, panel, shadowDx * spread, shadowDy * spread).fill(rgba(screen.shadowColor, screen.shadowAlphas[layer]))
    }
  }
  g.ellipse(centerX + apparentWidth * 0.04, geometry.floorY, apparentWidth * 0.52, height * 0.014 * scale).fill(radialGradient([
    { offset: 0, color: rgba(screen.shadowColor, 0.1) },
    { offset: 0.55, color: rgba(screen.shadowColor, 0.04) },
    { offset: 1, color: rgba(screen.shadowColor, 0) },
  ]))

  // Four small walnut feet rest on the floor plane beneath the folded panels.
  for (const foot of geometry.feet) {
    tracePanel(g, foot).fill(rgba(screen.footColor, 0.96))
    g.moveTo(foot.tl[0], foot.tl[1]).lineTo(foot.bl[0], foot.bl[1])
      .stroke({ width: Math.max(0.75, height * 0.0015 * scale), color: screen.frameLight, alpha: 0.4 })
  }

  for (let index = 0; index < panelList.length; index += 1) {
    const panel = panelList[index]
    const silk = silkList[index]
    if (!panel || !silk) continue
    tracePanel(g, panel).fill(new FillGradient({
      type: 'linear',
      start: { x: 0.5, y: 0 },
      end: { x: 0.5, y: 1 },
      colorStops: [
        { offset: 0, color: rgba(silk[0], 1) },
        { offset: 1, color: rgba(silk[1], 1) },
      ],
      textureSpace: 'local',
    }))
    tracePanel(g, panel).fill(new FillGradient({
      type: 'linear',
      start: { x: 0, y: 0.1 },
      end: { x: 1, y: 0.9 },
      colorStops: [
        { offset: 0, color: rgba(0xffffff, index === 2 ? screen.silk.sheen * 0.4 : screen.silk.sheen) },
        { offset: 0.45, color: rgba(0xffffff, 0) },
        { offset: 0.72, color: rgba(screen.frameDark, 0) },
        { offset: 1, color: rgba(screen.frameDark, screen.silk.shade) },
      ],
      textureSpace: 'local',
    }))
  }

  drawSuzhouEmbroidery(g, panels, screen, height * scale)

  const framePx = Math.max(1.5, height * screen.frameWidth * scale)
  for (const panel of panelList) {
    const [panelWidth, panelHeight] = panelSize(panel)
    tracePanel(g, panel).stroke({ width: framePx, color: screen.frameColor, alpha: 1 })
    g.moveTo(panel.tl[0], panel.tl[1]).lineTo(panel.tr[0], panel.tr[1])
      .stroke({ width: Math.max(1, framePx * 0.22), color: screen.frameLight, alpha: 0.55 })
    g.moveTo(panel.tl[0], panel.tl[1]).lineTo(panel.bl[0], panel.bl[1])
      .stroke({ width: Math.max(1, framePx * 0.2), color: screen.frameLight, alpha: 0.34 })
    g.moveTo(panel.tr[0], panel.tr[1]).lineTo(panel.br[0], panel.br[1])
      .stroke({ width: Math.max(1, framePx * 0.24), color: screen.frameDark, alpha: 0.55 })
    g.moveTo(panel.bl[0], panel.bl[1]).lineTo(panel.br[0], panel.br[1])
      .stroke({ width: Math.max(1, framePx * 0.24), color: screen.frameDark, alpha: 0.55 })
    const insetU = Math.min(0.08, (framePx * 0.95) / panelWidth)
    const insetV = Math.min(0.08, (framePx * 0.95) / panelHeight)
    const trim = [
      panelPoint(panel, insetU, insetV),
      panelPoint(panel, 1 - insetU, insetV),
      panelPoint(panel, 1 - insetU, 1 - insetV),
      panelPoint(panel, insetU, 1 - insetV),
    ]
    g.moveTo(trim[0]?.[0] ?? 0, trim[0]?.[1] ?? 0)
      .lineTo(trim[1]?.[0] ?? 0, trim[1]?.[1] ?? 0)
      .lineTo(trim[2]?.[0] ?? 0, trim[2]?.[1] ?? 0)
      .lineTo(trim[3]?.[0] ?? 0, trim[3]?.[1] ?? 0)
      .closePath()
      .stroke({ width: Math.max(1, framePx * 0.24), color: screen.frameLight, alpha: 0.62 })
  }

  // Brass hinge plates where the three panels meet.
  const hingeWidth = Math.max(2, framePx * 0.5)
  const hingeHeight = framePx * 2.4
  const hinges: Array<[[number, number], [number, number]]> = [
    [panels.center.tl, panels.center.bl],
    [panels.center.tr, panels.center.br],
  ]
  for (const [hingeTop, hingeBottom] of hinges) {
    const hingeX = hingeTop[0]
    g.moveTo(hingeX, hingeTop[1]).lineTo(hingeX, hingeBottom[1])
      .stroke({ width: Math.max(1, framePx * 0.18), color: screen.hingeColor, alpha: 0.5 })
    for (const fraction of [0.14, 0.5, 0.86]) {
      const plateY = hingeTop[1] + (hingeBottom[1] - hingeTop[1]) * fraction
      g.rect(hingeX - hingeWidth / 2, plateY - hingeHeight / 2, hingeWidth, hingeHeight)
        .fill(rgba(screen.hingeColor, 0.78))
      g.moveTo(hingeX - hingeWidth / 2, plateY - hingeHeight / 2)
        .lineTo(hingeX - hingeWidth / 2, plateY + hingeHeight / 2)
        .stroke({ width: Math.max(0.7, framePx * 0.1), color: screen.frameLight, alpha: 0.6 })
    }
  }
}

function drawSunlight(g: Graphics, width: number, height: number, depth: StageDepthPalette) {
  const sun = depth.sunlight
  const bottomY = height * 0.96
  const shift = sun.slope * width * (bottomY / height)
  for (const shaft of sun.shafts) {
    const left = shaft.topX * width
    const right = (shaft.topX + shaft.width) * width
    g.moveTo(left, 0)
      .lineTo(right, 0)
      .lineTo(right + shift, bottomY)
      .lineTo(left + shift, bottomY)
      .closePath()
      .fill(new FillGradient({
        type: 'linear',
        start: { x: 0.5, y: 0 },
        end: { x: 0.5, y: 1 },
        colorStops: [
          { offset: 0, color: rgba(sun.color, sun.alphas[0] * shaft.alpha) },
          { offset: 0.6, color: rgba(sun.color, sun.alphas[1] * shaft.alpha) },
          { offset: 1, color: rgba(sun.color, sun.alphas[2] * shaft.alpha) },
        ],
        textureSpace: 'local',
      }))
  }
}


function drawBokeh(g: Graphics, width: number, height: number, night: StageNightPalette) {
  g.clear()
  for (const light of night.bokeh) {
    g.circle(light.x * width, light.y * height, light.radius * width).fill(radialGradient([
      { offset: 0, color: rgba(light.color, light.alpha) },
      { offset: 0.55, color: rgba(light.color, light.alpha * 0.55) },
      { offset: 1, color: rgba(light.color, 0) },
    ]))
  }
}

function drawNightSpots(left: Graphics, right: Graphics, width: number, height: number, night: StageNightPalette) {
  const spots = night.spots
  const length = height * spots.length
  for (const g of [left, right]) {
    g.clear()
    g.moveTo(-spots.topHalf * width, 0)
      .lineTo(spots.topHalf * width, 0)
      .lineTo(spots.bottomHalf * width, length)
      .lineTo(-spots.bottomHalf * width, length)
      .closePath()
      .fill(new FillGradient({
        type: 'linear',
        start: { x: 0.5, y: 0 },
        end: { x: 0.5, y: 1 },
        colorStops: [
          { offset: 0, color: rgba(spots.color, spots.alphas[0]) },
          { offset: 0.6, color: rgba(spots.color, spots.alphas[1]) },
          { offset: 1, color: rgba(spots.color, spots.alphas[2]) },
        ],
        textureSpace: 'local',
      }))
  }
  left.position.set(width * 0.1, -height * 0.02)
  right.position.set(width * 0.9, -height * 0.02)
  left.rotation = -spots.baseAngle
  right.rotation = spots.baseAngle
}

function drawPulseRing(g: Graphics, width: number, height: number, night: StageNightPalette) {
  const { pool } = layout.value
  g.clear()
  g.ellipse(0, 0, pool.width * width * 0.42, pool.height * height * 0.62)
    .stroke({ width: 1.5, color: night.ring.color, alpha: night.ring.alpha })
  g.position.set(pool.cx * width, pool.cy * height)
}

function drawParticleShape(node: Graphics, seed: StageParticleSeed, motion: StageParticleMotion, mode: StageTheme) {
  const theme = STAGE_ELEMENT_THEMES_BY_THEME[mode][stageElement.value]
  node.clear()
  node.rotation = seed.angle
  if (mode === 'paper') {
    // Paper theme: pigment specks with a small cream highlight instead of additive glow.
    switch (motion) {
      case 'leaf':
        node.ellipse(seed.radius * 0.25, seed.radius * 0.35, seed.radius * 2.3, seed.radius * 0.9).fill(rgba(0x5a3c1e, 0.14))
        node.ellipse(0, 0, seed.radius * 2.3, seed.radius * 0.9).fill(rgba(theme.accent, 0.18))
        node.ellipse(0, 0, seed.radius * 1.5, seed.radius * 0.5).fill(rgba(theme.particle, 0.82))
        break
      case 'smoke':
        node.circle(0, 0, seed.radius * 2.4).fill(rgba(theme.accent, 0.07))
        node.circle(0, 0, seed.radius * 1.3).fill(rgba(theme.particle, 0.24))
        break
      case 'drift':
        node.circle(0, 0, seed.radius * 2.1).fill(rgba(theme.accent, 0.16))
        node.circle(0, 0, seed.radius * 0.65).fill(rgba(theme.particle, 0.78))
        node.circle(-seed.radius * 0.18, -seed.radius * 0.18, seed.radius * 0.28).fill(rgba(theme.highlight, 0.85))
        break
      case 'ember':
        node.circle(0, 0, seed.radius * 2.1).fill(rgba(theme.accent, 0.18))
        node.circle(0, 0, seed.radius * 0.8).fill(rgba(theme.particle, 0.85))
        node.circle(0, 0, seed.radius * 0.32).fill(rgba(theme.highlight, 0.78))
        break
      case 'motes':
        node.circle(0, 0, seed.radius * 2.6).fill(rgba(theme.accent, 0.16))
        node.circle(0, 0, seed.radius * 0.85).fill(rgba(theme.particle, 0.82))
        node.circle(0, 0, seed.radius * 0.34).fill(rgba(theme.highlight, 0.82))
        break
      case 'dust':
      default:
        node.circle(0, 0, seed.radius * 2.2).fill(rgba(theme.accent, 0.16))
        node.circle(0, 0, seed.radius * 0.75).fill(rgba(theme.particle, 0.78))
        node.circle(0, 0, seed.radius * 0.3).fill(rgba(theme.highlight, 0.8))
        break
    }
    return
  }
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
  const motion = STAGE_ELEMENT_THEMES_BY_THEME[stageTheme.value][stageElement.value].motion
  dustNodes.forEach((node, index) => {
    const seed = dustSeeds[index]
    if (seed) drawParticleShape(node, seed, motion, stageTheme.value)
  })
}

function drawScene() {
  const app = activeApp
  if (
    !app ||
    !backgroundLayer ||
    !bokehLayer ||
    !auraLayer ||
    !beamLayer ||
    !horizonLayer ||
    !poolLayer ||
    !ringLayer ||
    !screenLayer ||
    !shadowLayer ||
    !glowLayer
  ) return
  const width = stageWidth
  const height = stageHeight
  if (!width || !height) return

  const palette = resolveStagePalette(stageTheme.value, stageElement.value)
  currentPalette = palette
  const { anchor, pool } = layout.value
  const anchorX = anchor.x * width
  const anchorY = anchor.y * height

  backgroundLayer.clear()
  backgroundLayer.rect(0, 0, width, height).fill(new FillGradient({
    type: 'linear',
    start: { x: 0.5, y: 0 },
    end: { x: 0.5, y: 1 },
    colorStops: palette.background,
    textureSpace: 'local',
  }))
  if (palette.vignette) {
    backgroundLayer.rect(0, 0, width, height).fill(radialGradient([
      { offset: 0, color: rgba(palette.vignette.color, 0) },
      { offset: 0.6, color: rgba(palette.vignette.color, 0) },
      { offset: 1, color: rgba(palette.vignette.color, palette.vignette.alpha) },
    ]))
  }

  bokehLayer.clear()
  if (palette.night) drawBokeh(bokehLayer, width, height, palette.night)

  auraLayer.clear()
  if (palette.separation) {
    auraLayer.ellipse(anchorX, height * 0.44, width * 0.48, height * 0.55).fill(radialGradient([
      { offset: 0, color: rgba(palette.separation.color, palette.separation.alphas[0]) },
      { offset: 0.5, color: rgba(palette.separation.color, palette.separation.alphas[1]) },
      { offset: 1, color: rgba(palette.separation.color, palette.separation.alphas[2]) },
    ]))
  }
  auraLayer.ellipse(anchorX, height * 0.44, width * 0.48, height * 0.55).fill(radialGradient([
    { offset: 0, color: rgba(palette.aura.color, palette.aura.alphas[0]) },
    { offset: 0.45, color: rgba(palette.aura.color, palette.aura.alphas[1]) },
    { offset: 1, color: rgba(palette.aura.color, palette.aura.alphas[2]) },
  ]))

  beamLayer.clear()
  if (palette.depth) {
    drawSunlight(beamLayer, width, height, palette.depth)
  } else {
    const beamTopHalf = width * 0.075
    const beamBottomHalf = pool.width * width * 0.36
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
          { offset: 0, color: rgba(palette.beam.color, palette.beam.alphas[0]) },
          { offset: 0.6, color: rgba(palette.beam.color, palette.beam.alphas[1]) },
          { offset: 1, color: rgba(palette.beam.color, palette.beam.alphas[2]) },
        ],
        textureSpace: 'local',
      }))
  }

  if (spotLeft && spotRight) {
    if (palette.night) drawNightSpots(spotLeft, spotRight, width, height, palette.night)
    else {
      spotLeft.clear()
      spotRight.clear()
    }
  }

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
        { offset: 0, color: rgba(palette.floor.color, palette.floor.alphas[0]) },
        { offset: 0.55, color: rgba(palette.floor.color, palette.floor.alphas[1]) },
        { offset: 1, color: rgba(palette.floor.color, palette.floor.alphas[2]) },
      ],
      textureSpace: 'local',
    }))
  if (palette.night) {
    const night = palette.night
    horizonLayer.rect(0, anchorY - height * 0.05, width, height * 0.14).fill(new FillGradient({
      type: 'linear',
      start: { x: 0.5, y: 0 },
      end: { x: 0.5, y: 1 },
      colorStops: [
        { offset: 0, color: rgba(night.mist.color, 0) },
        { offset: 0.35, color: rgba(night.mist.color, night.mist.alpha) },
        { offset: 1, color: rgba(night.mist.color, 0) },
      ],
      textureSpace: 'local',
    }))
    horizonLayer.rect(0, anchorY - height * 0.008, width, height * 0.016).fill(new FillGradient({
      type: 'linear',
      start: { x: 0, y: 0.5 },
      end: { x: 1, y: 0.5 },
      colorStops: [
        { offset: 0, color: rgba(night.strip.color, 0) },
        { offset: 0.32, color: rgba(night.strip.color, night.strip.alpha * 0.5) },
        { offset: 0.52, color: rgba(night.strip.color, night.strip.alpha) },
        { offset: 0.68, color: rgba(night.strip.color, night.strip.alpha * 0.5) },
        { offset: 1, color: rgba(night.strip.color, 0) },
      ],
      textureSpace: 'local',
    }))
  }
  horizonLayer.rect(0, anchorY - 1, width, 2).fill(new FillGradient({
    type: 'linear',
    start: { x: 0, y: 0.5 },
    end: { x: 1, y: 0.5 },
    colorStops: palette.rule.map(stop => ({ offset: stop.offset, color: rgba(stop.color, stop.alpha) })),
    textureSpace: 'local',
  }))
  horizonLayer
    .ellipse(pool.cx * width, pool.cy * height, pool.width * width * 0.66, pool.height * height * 0.9)
    .stroke({ width: 1.2, color: palette.poolStroke.color, alpha: palette.poolStroke.alpha })

  poolLayer.clear()
  poolLayer.ellipse(pool.cx * width, pool.cy * height, pool.width * width * 0.68, pool.height * height * 0.82).fill(
    radialGradient(palette.pool.map(stop => ({ offset: stop.offset, color: rgba(stop.color, stop.alpha) }))),
  )

  ringLayer.clear()
  if (palette.night) drawPulseRing(ringLayer, width, height, palette.night)

  // Screen sits in front of the floor wash and horizon rule so floor lines never cross its frame.
  screenLayer.clear()
  if (palette.depth) {
    drawPaperScreen(screenLayer, width, height, anchorX, anchorY, palette.depth.screen)
  }

  shadowLayer.clear()
  shadowLayer.ellipse(
    anchorX,
    anchorY,
    pool.width * width * 0.26 * palette.shadow.widthScale,
    pool.height * height * 0.5 * palette.shadow.heightScale,
  ).fill(radialGradient([
    { offset: 0, color: rgba(palette.shadow.color, palette.shadow.alphas[0]) },
    { offset: 0.55, color: rgba(palette.shadow.color, palette.shadow.alphas[1]) },
    { offset: 1, color: rgba(palette.shadow.color, palette.shadow.alphas[2]) },
  ]))

  glowLayer.clear()
  glowLayer.position.set(anchorX, height * 0.46)
  glowLayer.ellipse(0, 0, width * 0.26, height * 0.36).fill(radialGradient([
    { offset: 0, color: rgba(palette.glow.lightColor, palette.glow.lightAlpha) },
    { offset: 0.42, color: rgba(palette.glow.accentColor, palette.glow.accentAlpha) },
    { offset: 1, color: rgba(palette.glow.accentColor, 0) },
  ]))

  updateScene(0, false)
}

function updateScene(deltaMs: number, advanceTime = true) {
  const app = activeApp
  if (!app) return
  if (advanceTime) stageTime += deltaMs * 0.001

  const theme = STAGE_ELEMENT_THEMES_BY_THEME[stageTheme.value][stageElement.value]
  const pulse = 0.5 + 0.5 * Math.sin(stageTime * 0.65)
  const glowPulse = STAGE_GLOW_PULSE[stageTheme.value]
  if (glowLayer) {
    glowLayer.alpha = glowPulse.alphaBase + pulse * glowPulse.alphaAmp
    glowLayer.scale.set(glowPulse.scaleBase + pulse * glowPulse.scaleAmp)
  }
  const night = currentPalette?.night
  if (night) {
    if (bokehLayer) bokehLayer.alpha = 0.8 + 0.2 * Math.sin(stageTime * 0.45)
    if (spotLeft) spotLeft.rotation = -night.spots.baseAngle + Math.sin(stageTime * night.spots.speed) * night.spots.sway
    if (spotRight) spotRight.rotation = night.spots.baseAngle + Math.sin(stageTime * night.spots.speed + 1.7) * night.spots.sway
    if (ringLayer) {
      const phase = (stageTime % night.ring.period) / night.ring.period
      ringLayer.scale.set(0.55 + 0.75 * phase)
      ringLayer.alpha = 1 - phase
    }
  }

  const width = stageWidth
  const height = stageHeight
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
  bokehLayer = new Graphics()
  auraLayer = new Graphics()
  beamLayer = new Graphics()
  spotLayer = new Container()
  spotLeft = new Graphics()
  spotRight = new Graphics()
  spotLayer.addChild(spotLeft, spotRight)
  horizonLayer = new Graphics()
  poolLayer = new Graphics()
  ringLayer = new Graphics()
  screenLayer = new Graphics()
  shadowLayer = new Graphics()
  glowLayer = new Graphics()
  dustLayer = new Container()
  dustNodes = dustSeeds.map(() => new Graphics())
  styleParticles()
  dustNodes.forEach(node => dustLayer?.addChild(node))
  app.stage.addChild(
    backgroundLayer,
    bokehLayer,
    auraLayer,
    beamLayer,
    spotLayer,
    horizonLayer,
    poolLayer,
    ringLayer,
    screenLayer,
    shadowLayer,
    glowLayer,
    dustLayer,
  )
  drawScene()
}

type PixiStageRenderer = {
  resetState(): void
  render(options: { container: unknown; target: RenderTexture; clear: boolean }): void
  texture: { getGlSource(source: unknown): { texture: WebGLTexture } | null }
}

function renderStage(): void {
  const app = activeApp
  const target = renderTexture
  if (!app || !target || !stageGl || props.enabled === false || stageGl.isContextLost()) return
  const renderer = app.renderer as unknown as PixiStageRenderer
  renderer.resetState()
  renderer.render({ container: app.stage, target, clear: false })
  const geometry = (app.renderer as unknown as { geometry?: { resetState?: () => void } }).geometry
  geometry?.resetState?.()
}

function stageTexture(): WebGLTexture | null {
  const app = activeApp
  const target = renderTexture
  if (!app || !target || props.enabled === false || stageState.value !== 'ready') return null
  const renderer = app.renderer as unknown as PixiStageRenderer
  return renderer.texture.getGlSource(target.source)?.texture ?? null
}

function stopStageTicker(): void {
  if (rafId) cancelAnimationFrame(rafId)
  rafId = 0
  lastTickAt = 0
}

function scheduleStageTick(): void {
  if (!rafId) rafId = requestAnimationFrame(tickStage)
}

function tickStage(now: number): void {
  rafId = 0
  if (!activeApp || stageMotion.value !== 'animating') return
  const interval = 1000 / STAGE_MAX_FPS
  if (!lastTickAt) lastTickAt = now - interval
  const elapsed = now - lastTickAt
  if (elapsed < interval - 1) {
    scheduleStageTick()
    return
  }
  lastTickAt = now
  updateScene(Math.min(elapsed, 250))
  renderStage()
  scheduleStageTick()
}

function redrawScene() {
  drawScene()
  if (activeApp && stageMotion.value === 'static') renderStage()
}

function applyMotionMode(app: Application | null = activeApp) {
  if (!app) return
  if (shouldAnimateStage(reducedMotion.value, hidden, props.enabled)) {
    stageMotion.value = 'animating'
    lastTickAt = 0
    scheduleStageTick()
    return
  }
  // prefers-reduced-motion / hidden tab: render one static frame and never advance the ticker.
  stageMotion.value = 'static'
  stopStageTicker()
  stageTime = 0
  updateScene(0, false)
  renderStage()
}

function handleVisibilityChange() {
  hidden = typeof document !== 'undefined' && document.hidden
  applyMotionMode()
}

function readStageResolution(): number {
  return Math.min(typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1, 2)
}

function readStageSize(hostEl: HTMLElement): { width: number; height: number } {
  return {
    width: Math.max(1, hostEl.clientWidth || window.innerWidth || 1),
    height: Math.max(1, hostEl.clientHeight || window.innerHeight || 1),
  }
}

function handleResize() {
  const hostEl = host.value
  const target = renderTexture
  if (!hostEl || !activeApp || !target) return
  const { width, height } = readStageSize(hostEl)
  const resolution = readStageResolution()
  if (width === stageWidth && height === stageHeight && resolution === stageResolution) return
  stageWidth = width
  stageHeight = height
  stageResolution = resolution
  target.resize(width, height, resolution)
  redrawScene()
}

watch(reducedMotion, () => applyMotionMode())
watch(() => props.enabled, () => applyMotionMode())

watch(stageTheme, () => {
  styleParticles()
  redrawScene()
})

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

function releaseSharedContext(app: Application): void {
  try {
    const renderer = app.renderer as unknown as {
      context?: { extensions?: { loseContext?: unknown } }
    }
    if (renderer.context?.extensions) renderer.context.extensions.loseContext = null
  } catch {
    // Renderer may not have finished initializing.
  }
}

function detachSharedContextEvents(): void {
  if (!sharedCanvas) return
  if (sharedContextLost) sharedCanvas.removeEventListener('webglcontextlost', sharedContextLost)
  if (sharedContextRestored) sharedCanvas.removeEventListener('webglcontextrestored', sharedContextRestored)
  sharedCanvas = null
  sharedContextLost = null
  sharedContextRestored = null
}

async function initStage(shared: SharedStageContext): Promise<void> {
  const hostEl = host.value
  if (disposed || activeApp || stageState.value === 'fallback' || !hostEl) return
  stageGl = shared.gl
  const { width, height } = readStageSize(hostEl)
  stageWidth = width
  stageHeight = height
  stageResolution = readStageResolution()

  const app = new Application()
  try {
    await app.init({
      canvas: document.createElement('canvas'),
      context: shared.gl as WebGL2RenderingContext,
      preference: ['webgl'],
      width,
      height,
      antialias: true,
      autoDensity: true,
      resolution: stageResolution,
      backgroundAlpha: 0,
      autoStart: false,
    })
  } catch {
    // WebGL unavailable: keep the CSS fallback gradient and never throw.
    releaseSharedContext(app)
    try {
      app.destroy({ removeView: false })
    } catch {
      // destroy can throw when init() did not resolve.
    }
    stageState.value = 'fallback'
    stageMotion.value = 'static'
    return
  }

  if (disposed) {
    releaseSharedContext(app)
    try {
      app.destroy({ removeView: false }, { children: true, texture: true, textureSource: true })
    } catch {
      // ignore teardown errors after unmount
    }
    return
  }

  activeApp = app
  renderTexture = RenderTexture.create({
    width,
    height,
    resolution: stageResolution,
    dynamic: true,
  })
  const contextSystem = (app.renderer as unknown as {
    context?: {
      handleContextLost?: (event: Event) => void
      handleContextRestored?: () => void
    }
  }).context ?? {}
  sharedCanvas = shared.canvas
  sharedContextLost = (event: Event) => contextSystem.handleContextLost?.(event)
  sharedContextRestored = () => contextSystem.handleContextRestored?.()
  shared.canvas.addEventListener('webglcontextlost', sharedContextLost)
  shared.canvas.addEventListener('webglcontextrestored', sharedContextRestored)

  stageState.value = 'ready'
  buildScene(app)
  unregisterProvider = setStageFrameProvider(() => {
    const texture = stageTexture()
    return texture ? { texture } : null
  })
  applyMotionMode()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(handleResize)
    observer.observe(hostEl)
  }
}

onMounted(() => {
  hidden = typeof document !== 'undefined' && document.hidden
  document.addEventListener('visibilitychange', handleVisibilityChange)
  layout.value = computeStageLayout(store)
  if (!host.value) return
  unsubscribeContext = onSharedStageContext((shared) => {
    void initStage(shared)
  })
})

onBeforeUnmount(() => {
  disposed = true
  stopStageTicker()
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  observer?.disconnect()
  observer = null
  unsubscribeContext?.()
  unsubscribeContext = null
  unregisterProvider?.()
  unregisterProvider = null
  detachSharedContextEvents()
  stageMotion.value = 'static'
  backgroundLayer = null
  bokehLayer = null
  auraLayer = null
  beamLayer = null
  spotLayer = null
  spotLeft = null
  spotRight = null
  horizonLayer = null
  poolLayer = null
  ringLayer = null
  screenLayer = null
  shadowLayer = null
  glowLayer = null
  dustLayer = null
  dustNodes = []
  currentPalette = null
  const app = activeApp
  activeApp = null
  const target = renderTexture
  renderTexture = null
  if (target) {
    try {
      target.destroy(true)
    } catch {
      // ignore teardown errors after unmount
    }
  }
  if (app) {
    releaseSharedContext(app)
    try {
      app.destroy({ removeView: false }, { children: true, texture: true, textureSource: true })
    } catch {
      // leave cleanly even if the renderer was already lost
    }
  }
  stageGl = null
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
    :data-stage-theme="stageTheme"
  />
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
.bd2-pixi-stage[data-stage-theme="paper"] {
  background:
    radial-gradient(ellipse 52% 40% at 50% 44%, rgba(255, 249, 234, 0.5), transparent 70%),
    linear-gradient(180deg, rgba(110, 80, 45, 0.06) 0%, transparent 28%, transparent 95%, rgba(110, 80, 45, 0.06) 100%),
    linear-gradient(180deg, #F7F1E6 0%, #EFE4D0 52%, #E2D1B6 100%);
}
.bd2-pixi-stage--off[data-stage-theme="paper"] {
  background: linear-gradient(180deg, #F2EBDD 0%, #E8DDC8 55%, #DDCEB4 100%);
}
</style>

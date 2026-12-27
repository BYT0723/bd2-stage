export interface StageTransformInput {
  roleScale?: number
  roleOffsetX?: number
  roleOffsetY?: number
}

export interface StageZone {
  cx: number
  cy: number
  width: number
  height: number
}

export interface StageLayout {
  anchor: { x: number; y: number }
  shadow: StageZone
  pool: StageZone
  dustCount: number
}

function finiteOr(value: number | undefined, fallback: number): number {
  return Number.isFinite(value) ? (value as number) : fallback
}

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value))
}

export function computeStageLayout(input: StageTransformInput): StageLayout {
  const roleScale = Number.isFinite(input.roleScale) && (input.roleScale as number) > 0
    ? (input.roleScale as number)
    : 1
  const offsetX = finiteOr(input.roleOffsetX, 0)
  const offsetY = finiteOr(input.roleOffsetY, 0)
  const x = clamp01(0.5 + 0.02 * roleScale - offsetX / 100)
  const y = clamp01(0.945 + offsetY / 100)
  return {
    anchor: { x, y },
    shadow: { cx: x, cy: y, width: 0.235 * roleScale, height: 0.062 * roleScale },
    pool: {
      cx: x,
      cy: clamp01(y + 0.015 * roleScale),
      width: 0.46 * roleScale,
      height: 0.13 * roleScale,
    },
    dustCount: 18,
  }
}

// Source: https://github.com/pixijs/pixijs/blob/dev/src/ticker/__docs__/ticker.md
export const STAGE_MAX_FPS = 30

export function shouldAnimateStage(reducedMotion: boolean, hidden: boolean, enabled = true): boolean {
  return enabled && !reducedMotion && !hidden
}

export type StageElement = 'fire' | 'water' | 'wind' | 'light' | 'dark' | 'none'
export type StageParticleMotion = 'ember' | 'drift' | 'leaf' | 'motes' | 'smoke' | 'dust'

export type StageTheme = 'ink' | 'paper'
export type StageThemePreference = StageTheme | 'auto'

export interface StageElementTheme {
  accent: number
  light: number
  particle: number
  highlight: number
  motion: StageParticleMotion
}

// Element palettes mirror the wallpaper element tokens in legacy.css.
export const STAGE_ELEMENT_THEMES: Record<StageElement, StageElementTheme> = {
  fire: { accent: 0xff7c36, light: 0xffe0a1, particle: 0xf06522, highlight: 0xffe0a1, motion: 'ember' },
  water: { accent: 0x58b7ff, light: 0xd6f1ff, particle: 0x4b9bd6, highlight: 0xd6f1ff, motion: 'drift' },
  wind: { accent: 0x8fd89a, light: 0xe3f4bd, particle: 0x69b37a, highlight: 0xe3f4bd, motion: 'leaf' },
  light: { accent: 0xffe28a, light: 0xfff5c2, particle: 0xe6b94c, highlight: 0xfff5c2, motion: 'motes' },
  dark: { accent: 0x9d7ccc, light: 0xd8c3ee, particle: 0x5b477d, highlight: 0xd8c3ee, motion: 'smoke' },
  none: { accent: 0xe8b36a, light: 0xf2ead8, particle: 0xd9b26a, highlight: 0xf2ead8, motion: 'dust' },
}

export const STAGE_PAPER_ELEMENT_THEMES: Record<StageElement, StageElementTheme> = {
  fire: { accent: 0xc24f1f, light: 0xf4b27a, particle: 0xa8431c, highlight: 0xfff1dc, motion: 'ember' },
  water: { accent: 0x3d7fae, light: 0xb9d8e8, particle: 0x34698f, highlight: 0xeaf5fa, motion: 'drift' },
  wind: { accent: 0x4f8a5e, light: 0xc9dfb4, particle: 0x446f4d, highlight: 0xf0f6e4, motion: 'leaf' },
  light: { accent: 0xb8892e, light: 0xf3db9a, particle: 0x9a7226, highlight: 0xfff9e8, motion: 'motes' },
  dark: { accent: 0x6b5494, light: 0xcbb8dc, particle: 0x544071, highlight: 0xefe8f5, motion: 'smoke' },
  none: { accent: 0xa67c3f, light: 0xe8cf9e, particle: 0xb08a4c, highlight: 0xfff5de, motion: 'dust' },
}

export const STAGE_ELEMENT_THEMES_BY_THEME: Record<StageTheme, Record<StageElement, StageElementTheme>> = {
  ink: STAGE_ELEMENT_THEMES,
  paper: STAGE_PAPER_ELEMENT_THEMES,
}

export interface StageGlowPulse {
  alphaBase: number
  alphaAmp: number
  scaleBase: number
  scaleAmp: number
}

export const STAGE_GLOW_PULSE: Record<StageTheme, StageGlowPulse> = {
  ink: { alphaBase: 0.55, alphaAmp: 0.28, scaleBase: 0.97, scaleAmp: 0.045 },
  paper: { alphaBase: 0.4, alphaAmp: 0.2, scaleBase: 0.985, scaleAmp: 0.025 },
}

export interface StageGradientStop {
  offset: number
  color: number
  alpha: number
}

export interface StageSunlightShaft {
  topX: number
  width: number
  alpha: number
}

export interface StageScreenPalette {
  width: number
  height: number
  centerShare: number
  wingAngleDeg: number
  setback: number
  refDepth: number
  // Fraction of (anchorY - horizonY) that places the screen's floor line behind the character.
  floorOffset: number
  shadowColor: number
  shadowAlphas: [number, number, number]
  shadowOffsetX: number
  shadowOffsetY: number
  frameColor: number
  frameLight: number
  frameDark: number
  hingeColor: number
  footColor: number
  frameWidth: number
  feetHeight: number
  silk: {
    left: [number, number]
    center: [number, number]
    right: [number, number]
    sheen: number
    shade: number
  }
  embroidery: {
    branch: number
    branchLight: number
    leaf: number
    leafDark: number
    petal: number
    petalShade: number
    petalHeart: number
    birdBody: number
    birdWing: number
    birdBreast: number
    birdBeak: number
  }
}

export interface StageSunlightPalette {
  slope: number
  color: number
  shafts: StageSunlightShaft[]
  alphas: [number, number, number]
}

export interface StageDepthPalette {
  screen: StageScreenPalette
  sunlight: StageSunlightPalette
}

// Paper theme only: a pale embroidered folding screen and parallel sunlight give the bright stage depth.
export const STAGE_PAPER_DEPTH: StageDepthPalette = {
  screen: {
    width: 0.42,
    height: 0.78,
    centerShare: 0.4,
    wingAngleDeg: 26,
    setback: 0.55,
    refDepth: 1.15,
    floorOffset: 0.2,
    shadowColor: 0x5e4227,
    shadowAlphas: [0.04, 0.03, 0.02],
    shadowOffsetX: 0.02,
    shadowOffsetY: 0.014,
    frameColor: 0x8c6b4c,
    frameLight: 0xb0916a,
    frameDark: 0x6b4f36,
    hingeColor: 0xb08a4c,
    footColor: 0x7c5c40,
    frameWidth: 0.007,
    feetHeight: 0.016,
    silk: {
      left: [0xf1e7d4, 0xe3d3b8],
      center: [0xf5efe3, 0xebe0cc],
      right: [0xe8dbc4, 0xd4c1a2],
      sheen: 0.12,
      shade: 0.07,
    },
    embroidery: {
      branch: 0x6f5a45,
      branchLight: 0x9a8164,
      leaf: 0x8fa089,
      leafDark: 0x6f8570,
      petal: 0xfbf1e3,
      petalShade: 0xdfc0ad,
      petalHeart: 0xb9795c,
      birdBody: 0xb78b5e,
      birdWing: 0x80654a,
      birdBreast: 0xead3b2,
      birdBeak: 0x5a4633,
    },
  },
  sunlight: {
    slope: 0.38,
    color: 0xfff2cf,
    shafts: [
      { topX: 0.08, width: 0.14, alpha: 0.9 },
      { topX: 0.3, width: 0.055, alpha: 0.55 },
    ],
    alphas: [0.34, 0.15, 0.03],
  },
}

export type StageScreenPoint = [number, number]

export interface StageScreenPanel {
  tl: StageScreenPoint
  tr: StageScreenPoint
  br: StageScreenPoint
  bl: StageScreenPoint
}

export interface StageScreenGeometry {
  vpX: number
  horizonY: number
  floorY: number
  centerScale: number
  panels: { left: StageScreenPanel; center: StageScreenPanel; right: StageScreenPanel }
  feet: StageScreenPanel[]
}

// Pinhole projection: vertical stiles stay vertical, horizontal rails meet on the shared floor horizon.
export function computeScreenPerspective(
  width: number,
  height: number,
  anchorX: number,
  anchorY: number,
  screen: StageScreenPalette,
): StageScreenGeometry {
  const vpX = width * 0.5
  const horizonY = Math.min(anchorY - height * 0.08, Math.max(height * 0.08, 5 * anchorY - 4 * height))
  const floorY = anchorY - (anchorY - horizonY) * screen.floorOffset
  const refDepthPx = width * screen.refDepth
  const centerOffsetX = anchorX - vpX
  // Push the whole screen back along the camera axis so its floor line also recedes toward the horizon.
  const zBack = width * screen.setback
  const centerScale = refDepthPx / (refDepthPx + zBack)
  const floorRefY = horizonY + (floorY - horizonY) / centerScale
  const project = (xOff: number, heightAboveFloor: number, dz: number): StageScreenPoint => {
    const k = refDepthPx / (refDepthPx + zBack + dz)
    return [vpX + (centerOffsetX + xOff) * k, horizonY + (floorRefY - horizonY - heightAboveFloor) * k]
  }

  const totalW = width * screen.width
  const centerW = totalW * screen.centerShare
  const sideChord = (totalW - centerW) / 2
  // Wings angle forward toward the viewer so outer tips are nearer than the center panel.
  const zOuter = -sideChord * Math.tan((screen.wingAngleDeg * Math.PI) / 180)
  const topH = height * screen.height
  const bottomH = height * screen.feetHeight

  const leftOuterX = -centerW / 2 - sideChord
  const rightOuterX = centerW / 2 + sideChord
  const panels = {
    left: {
      tl: project(leftOuterX, topH, zOuter),
      tr: project(-centerW / 2, topH, 0),
      br: project(-centerW / 2, bottomH, 0),
      bl: project(leftOuterX, bottomH, zOuter),
    },
    center: {
      tl: project(-centerW / 2, topH, 0),
      tr: project(centerW / 2, topH, 0),
      br: project(centerW / 2, bottomH, 0),
      bl: project(-centerW / 2, bottomH, 0),
    },
    right: {
      tl: project(centerW / 2, topH, 0),
      tr: project(rightOuterX, topH, zOuter),
      br: project(rightOuterX, bottomH, zOuter),
      bl: project(centerW / 2, bottomH, 0),
    },
  }

  const footHalf = sideChord * 0.04
  const makeFoot = (innerX: number, t: number): StageScreenPanel => {
    const z = zOuter * (1 - t)
    const xOff = innerX + (Math.sign(innerX) * sideChord) * (1 - t)
    return {
      tl: project(xOff - footHalf, bottomH, z),
      tr: project(xOff + footHalf, bottomH, z),
      br: project(xOff + footHalf, 0, z),
      bl: project(xOff - footHalf, 0, z),
    }
  }
  const feet = [makeFoot(-centerW / 2, 0.16), makeFoot(-centerW / 2, 0.84), makeFoot(centerW / 2, 0.84), makeFoot(centerW / 2, 0.16)]
  return { vpX, horizonY, floorY, centerScale, panels, feet }
}

export interface StageBokehLight {
  x: number
  y: number
  radius: number
  alpha: number
  color: number
}

export interface StageNightSpotsPalette {
  color: number
  alphas: [number, number, number]
  topHalf: number
  bottomHalf: number
  length: number
  baseAngle: number
  sway: number
  speed: number
}

export interface StageNightPalette {
  bokeh: StageBokehLight[]
  spots: StageNightSpotsPalette
  strip: { color: number; alpha: number }
  mist: { color: number; alpha: number }
  ring: { color: number; alpha: number; period: number }
}

export interface StageThemePalette {
  background: Array<{ offset: number; color: string }>
  vignette: { color: number; alpha: number } | null
  separation: { color: number; alphas: [number, number, number] } | null
  aura: { color: number; alphas: [number, number, number] }
  beam: { color: number; alphas: [number, number, number] }
  floor: { color: number; alphas: [number, number, number] }
  rule: StageGradientStop[]
  poolStroke: { color: number; alpha: number }
  pool: StageGradientStop[]
  shadow: { color: number; alphas: [number, number, number]; widthScale: number; heightScale: number }
  glow: { lightColor: number; accentColor: number; lightAlpha: number; accentAlpha: number }
  glowPulse: StageGlowPulse
  depth: StageDepthPalette | null
  night: StageNightPalette | null
}

// Ink theme only: scattered backdrop lights, sweeping side spots, edge strip, floor mist and pulse ring.
const NIGHT_BOKEH_SEEDS: Array<{ x: number; y: number; radius: number; alpha: number; gold: boolean }> = [
  { x: 0.1, y: 0.22, radius: 0.03, alpha: 0.14, gold: true },
  { x: 0.2, y: 0.14, radius: 0.018, alpha: 0.12, gold: false },
  { x: 0.3, y: 0.3, radius: 0.024, alpha: 0.1, gold: false },
  { x: 0.42, y: 0.12, radius: 0.016, alpha: 0.1, gold: true },
  { x: 0.62, y: 0.18, radius: 0.022, alpha: 0.11, gold: false },
  { x: 0.74, y: 0.28, radius: 0.03, alpha: 0.13, gold: true },
  { x: 0.84, y: 0.16, radius: 0.018, alpha: 0.12, gold: false },
  { x: 0.92, y: 0.34, radius: 0.024, alpha: 0.1, gold: true },
  { x: 0.08, y: 0.48, radius: 0.02, alpha: 0.09, gold: false },
  { x: 0.9, y: 0.52, radius: 0.022, alpha: 0.08, gold: true },
]

export function resolveStagePalette(theme: StageTheme, element: StageElement): StageThemePalette {
  const elementTheme = STAGE_ELEMENT_THEMES_BY_THEME[theme][element]
  if (theme === 'ink') {
    const gold = 0xd9b26a
    return {
      background: [
        { offset: 0, color: '#09080d' },
        { offset: 0.52, color: '#141017' },
        { offset: 1, color: '#07070b' },
      ],
      vignette: { color: 0x000000, alpha: 0.48 },
      separation: null,
      aura: { color: elementTheme.accent, alphas: [0.2, 0.08, 0] },
      beam: { color: elementTheme.light, alphas: [0.16, 0.05, 0] },
      floor: { color: elementTheme.accent, alphas: [0.07, 0.02, 0] },
      rule: [
        { offset: 0, color: gold, alpha: 0 },
        { offset: 0.32, color: gold, alpha: 0.18 },
        { offset: 0.52, color: elementTheme.light, alpha: 0.34 },
        { offset: 0.68, color: gold, alpha: 0.18 },
        { offset: 1, color: gold, alpha: 0 },
      ],
      poolStroke: { color: gold, alpha: 0.22 },
      pool: [
        { offset: 0, color: elementTheme.light, alpha: 0.34 },
        { offset: 0.42, color: elementTheme.accent, alpha: 0.18 },
        { offset: 0.78, color: elementTheme.accent, alpha: 0.06 },
        { offset: 1, color: elementTheme.accent, alpha: 0 },
      ],
      shadow: { color: 0x000000, alphas: [0.72, 0.32, 0], widthScale: 1, heightScale: 1 },
      glow: { lightColor: elementTheme.light, accentColor: elementTheme.accent, lightAlpha: 0.26, accentAlpha: 0.12 },
      glowPulse: STAGE_GLOW_PULSE.ink,
      depth: null,
      night: {
        bokeh: NIGHT_BOKEH_SEEDS.map(light => ({
          x: light.x,
          y: light.y,
          radius: light.radius,
          alpha: light.alpha,
          color: light.gold ? gold : elementTheme.accent,
        })),
        spots: {
          color: elementTheme.accent,
          alphas: [0.2, 0.07, 0],
          topHalf: 0.02,
          bottomHalf: 0.11,
          length: 0.95,
          baseAngle: 0.22,
          sway: 0.16,
          speed: 0.32,
        },
        strip: { color: gold, alpha: 0.32 },
        mist: { color: elementTheme.accent, alpha: 0.06 },
        ring: { color: elementTheme.accent, alpha: 0.32, period: 4.5 },
      },
    }
  }

  const bronze = 0x8c6a3a
  return {
    background: [
      { offset: 0, color: '#F7F1E6' },
      { offset: 0.52, color: '#EFE4D0' },
      { offset: 1, color: '#E2D1B6' },
    ],
    vignette: { color: 0x6e502d, alpha: 0.16 },
    separation: { color: 0x7a5a34, alphas: [0.1, 0.04, 0] },
    aura: { color: elementTheme.accent, alphas: [0.12, 0.05, 0] },
    beam: { color: 0xfff9ea, alphas: [0.42, 0.16, 0] },
    floor: { color: 0x6e502d, alphas: [0.06, 0.02, 0] },
    rule: [
      { offset: 0, color: bronze, alpha: 0 },
      { offset: 0.32, color: bronze, alpha: 0.1 },
      { offset: 0.52, color: bronze, alpha: 0.3 },
      { offset: 0.68, color: bronze, alpha: 0.1 },
      { offset: 1, color: bronze, alpha: 0 },
    ],
    poolStroke: { color: bronze, alpha: 0.26 },
    pool: [
      { offset: 0, color: 0xfff7e3, alpha: 0.55 },
      { offset: 0.42, color: elementTheme.accent, alpha: 0.22 },
      { offset: 0.78, color: elementTheme.accent, alpha: 0.08 },
      { offset: 1, color: elementTheme.accent, alpha: 0 },
    ],
    shadow: { color: 0x4a3420, alphas: [0.46, 0.18, 0], widthScale: 0.72, heightScale: 0.7 },
    glow: { lightColor: 0xfff9ea, accentColor: elementTheme.accent, lightAlpha: 0.2, accentAlpha: 0.08 },
    glowPulse: STAGE_GLOW_PULSE.paper,
    depth: STAGE_PAPER_DEPTH,
    night: null,
  }
}

export function normalizeStageThemePreference(value: unknown): StageThemePreference | null {
  if (typeof value !== 'string') return null
  const raw = value.trim().toLowerCase()
  if (raw === 'ink' || raw === 'dark' || raw === '深色墨金') return 'ink'
  if (raw === 'paper' || raw === 'light' || raw === '浅色纸签') return 'paper'
  if (raw === 'auto' || raw === 'system' || raw === '跟随系统') return 'auto'
  return null
}

export function resolveStageTheme(preference: StageThemePreference, prefersLight: boolean): StageTheme {
  if (preference === 'ink' || preference === 'paper') return preference
  return prefersLight ? 'paper' : 'ink'
}

export function normalizeStageElement(value: unknown): StageElement {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(STAGE_ELEMENT_THEMES, value)
    ? (value as StageElement)
    : 'none'
}

export interface StageParticleSeed {
  x: number
  y: number
  radius: number
  speed: number
  sway: number
  phase: number
  alpha: number
  angle: number
}

export interface StageParticleState {
  x: number
  y: number
  alpha: number
}

function wrap(value: number, span: number): number {
  return span > 0 ? ((value % span) + span) % span : 0
}

export function computeStageParticle(
  seed: StageParticleSeed,
  motion: StageParticleMotion,
  time: number,
  width: number,
  height: number,
): StageParticleState {
  const baseX = seed.x * width
  const baseY = seed.y * height
  const pulse = Math.sin(time * 0.5 + seed.phase) ** 2
  switch (motion) {
    case 'ember':
      return {
        x: baseX + Math.sin(time * 0.45 + seed.phase) * seed.sway * 0.55,
        y: wrap(baseY - time * seed.speed * 2.2, height),
        alpha: seed.alpha * (0.35 + 0.65 * Math.abs(Math.sin(time * 1.4 + seed.phase))),
      }
    case 'drift':
      return {
        x: baseX + Math.sin(time * 0.35 + seed.phase) * seed.sway,
        y: wrap(baseY - time * seed.speed * 0.8, height),
        alpha: seed.alpha * (0.55 + 0.45 * pulse),
      }
    case 'leaf':
      return {
        x: wrap(baseX + time * seed.speed * 1.6, width),
        y: wrap(baseY + Math.sin(time * 0.7 + seed.phase) * seed.sway + time * seed.speed * 0.35, height),
        alpha: seed.alpha * (0.55 + 0.45 * pulse),
      }
    case 'motes':
      return {
        x: baseX + Math.sin(time * 0.28 + seed.phase) * seed.sway,
        y: wrap(baseY + time * seed.speed, height),
        alpha: seed.alpha * (0.45 + 0.55 * pulse),
      }
    case 'smoke':
      return {
        x: baseX + Math.sin(time * 0.22 + seed.phase) * seed.sway * 1.4,
        y: wrap(baseY - time * seed.speed * 0.5, height),
        alpha: seed.alpha * (0.45 + 0.35 * pulse),
      }
    case 'dust':
    default:
      return {
        x: baseX + Math.sin(time * 0.28 + seed.phase) * seed.sway * 0.7,
        y: wrap(baseY - time * seed.speed * 0.6, height),
        alpha: seed.alpha * (0.6 + 0.4 * pulse),
      }
  }
}

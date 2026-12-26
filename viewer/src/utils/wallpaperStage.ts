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

export interface StageElementTheme {
  accent: number
  light: number
  particle: number
  motion: StageParticleMotion
}

// Element palettes mirror the wallpaper element tokens in legacy.css.
export const STAGE_ELEMENT_THEMES: Record<StageElement, StageElementTheme> = {
  fire: { accent: 0xff7c36, light: 0xffe0a1, particle: 0xf06522, motion: 'ember' },
  water: { accent: 0x58b7ff, light: 0xd6f1ff, particle: 0x4b9bd6, motion: 'drift' },
  wind: { accent: 0x8fd89a, light: 0xe3f4bd, particle: 0x69b37a, motion: 'leaf' },
  light: { accent: 0xffe28a, light: 0xfff5c2, particle: 0xe6b94c, motion: 'motes' },
  dark: { accent: 0x9d7ccc, light: 0xd8c3ee, particle: 0x5b477d, motion: 'smoke' },
  none: { accent: 0xe8b36a, light: 0xf2ead8, particle: 0xd9b26a, motion: 'dust' },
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

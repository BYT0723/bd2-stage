import { boostWallpaperFps } from '@/composables/useFpsScheduler'
import {
  beginCarouselEnter,
  beginCarouselTransition,
  endCarouselTransition,
  type CarouselDirection,
} from '@/utils/wallpaperCarouselLayer'

export const CAROUSEL_OUT_MS = 360
export const CAROUSEL_IN_MS = 460
export const CAROUSEL_HOLD_MS = 3000
export const CAROUSEL_SLIDE = 0.26
export const CAROUSEL_OUT_SCALE = 0.88
export const CAROUSEL_IN_SCALE = 0.9
export const CAROUSEL_BRIGHTNESS = 0.7
export const CAROUSEL_ORIGIN_X = 0.52
export const CAROUSEL_ORIGIN_Y = 0.58
export const CAROUSEL_ORIGIN = '52% 58%'

export type { CarouselDirection }

export type CarouselCard = {
  /** Horizontal offset as a fraction of the viewport width. */
  offsetX: number
  scale: number
  opacity: number
  brightness: number
}

function cubicBezier(x1: number, y1: number, x2: number, y2: number, t: number): number {
  const x = Math.min(1, Math.max(0, t))
  if (x === 0 || x === 1) return x
  const sample = (u: number, a: number, b: number) => {
    const inv = 1 - u
    return 3 * inv * inv * u * a + 3 * inv * u * u * b + u * u * u
  }
  const slope = (u: number, a: number, b: number) => {
    const inv = 1 - u
    return 3 * inv * inv * a + 6 * inv * u * (b - a) + 3 * u * u * (1 - b)
  }
  let u = x
  for (let i = 0; i < 6; i++) {
    const nx = sample(u, x1, x2) - x
    if (Math.abs(nx) < 1e-5) break
    const dx = slope(u, x1, x2)
    if (Math.abs(dx) < 1e-5) break
    u = Math.min(1, Math.max(0, u - nx / dx))
  }
  let lo = 0
  let hi = 1
  for (let i = 0; i < 12; i++) {
    const nx = sample(u, x1, x2) - x
    if (Math.abs(nx) < 1e-5) break
    if (nx < 0) lo = u
    else hi = u
    u = (lo + hi) * 0.5
  }
  return sample(u, y1, y2)
}

export function carouselOutCard(direction: CarouselDirection, elapsedMs: number): CarouselCard | null {
  if (!Number.isFinite(elapsedMs) || elapsedMs < 0 || elapsedMs >= CAROUSEL_OUT_MS) return null
  const eased = cubicBezier(0.45, 0, 0.55, 1, elapsedMs / CAROUSEL_OUT_MS)
  const opacity = eased <= 0.45 ? 1 : Math.max(0, (1 - eased) / 0.55)
  return {
    offsetX: direction * CAROUSEL_SLIDE * eased,
    scale: 1 - (1 - CAROUSEL_OUT_SCALE) * eased,
    opacity,
    brightness: 1 - (1 - CAROUSEL_BRIGHTNESS) * eased,
  }
}

export function carouselInCard(direction: CarouselDirection, elapsedMs: number): CarouselCard | null {
  if (!Number.isFinite(elapsedMs) || elapsedMs < 0 || elapsedMs >= CAROUSEL_IN_MS) return null
  const eased = cubicBezier(0.22, 0.61, 0.36, 1, elapsedMs / CAROUSEL_IN_MS)
  return {
    offsetX: -direction * CAROUSEL_SLIDE * (1 - eased),
    scale: CAROUSEL_IN_SCALE + (1 - CAROUSEL_IN_SCALE) * eased,
    opacity: Math.min(1, eased / 0.35),
    brightness: CAROUSEL_BRIGHTNESS + (1 - CAROUSEL_BRIGHTNESS) * eased,
  }
}

function reducedMotion(): boolean {
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  } catch {
    return false
  }
}

function canAnimate(): boolean {
  try {
    return typeof Element !== 'undefined' && !!Element.prototype.animate
  } catch {
    return false
  }
}

interface CarouselState {
  pending: boolean
  dir: CarouselDirection
  revealTimer: ReturnType<typeof setTimeout> | null
  hitTimer: ReturnType<typeof setTimeout> | null
  hitLayer: HTMLElement | null
  hitPointer: string
}

export interface WallpaperCarousel {
  swap(wrapper: HTMLElement | null): void
  enter(): void
  reveal(): void
  reset(): void
  destroy(): void
  readonly pending: boolean
  readonly direction: CarouselDirection
}

export function createWallpaperCarousel(): WallpaperCarousel {
  const state: CarouselState = {
    pending: false,
    dir: 1,
    revealTimer: null,
    hitTimer: null,
    hitLayer: null,
    hitPointer: '',
  }

  function clearRevealTimer() {
    if (!state.revealTimer) return
    clearTimeout(state.revealTimer)
    state.revealTimer = null
  }

  function clearHitTimer() {
    if (!state.hitTimer) return
    clearTimeout(state.hitTimer)
    state.hitTimer = null
  }

  function restoreHit() {
    clearHitTimer()
    if (!state.hitLayer) return
    state.hitLayer.style.pointerEvents = state.hitPointer
    state.hitLayer = null
    state.hitPointer = ''
  }

  function lockHit(wrapper: HTMLElement) {
    const hit = wrapper.querySelector<HTMLElement>('.character-hit-layer')
    if (!hit) return
    state.hitLayer = hit
    state.hitPointer = hit.style.pointerEvents
    hit.style.pointerEvents = 'none'
  }

  function reveal() {
    state.pending = false
    clearRevealTimer()
    restoreHit()
    endCarouselTransition()
  }

  function reset() {
    reveal()
  }

  function swap(wrapper: HTMLElement | null) {
    boostWallpaperFps()
    reset()
    if (!wrapper) return
    if (reducedMotion() || !canAnimate()) return

    state.pending = true
    state.dir = Math.random() < 0.5 ? -1 : 1
    lockHit(wrapper)
    beginCarouselTransition(state.dir)

    state.revealTimer = setTimeout(() => {
      state.revealTimer = null
      if (state.pending) reveal()
    }, CAROUSEL_HOLD_MS)
  }

  function enter() {
    if (!state.pending) return
    state.pending = false
    clearRevealTimer()
    beginCarouselEnter()
    clearHitTimer()
    state.hitTimer = setTimeout(() => {
      state.hitTimer = null
      restoreHit()
    }, CAROUSEL_IN_MS)
  }

  return {
    swap,
    enter,
    reveal,
    reset,
    destroy: reset,
    get pending() {
      return state.pending
    },
    get direction() {
      return state.dir
    },
  }
}

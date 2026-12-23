import { boostWallpaperFps } from '@/composables/useFpsScheduler'

export const CAROUSEL_OUT_MS = 420
export const CAROUSEL_IN_MS = 560
export const CAROUSEL_HOLD_MS = 3000
export const CAROUSEL_PERSPECTIVE = 1600
export const CAROUSEL_ANGLE = 62
export const CAROUSEL_SHIFT = 26
export const CAROUSEL_SCALE = 0.82
export const CAROUSEL_ORIGIN = '52% 58%'

export type CarouselDirection = -1 | 1

function pose(sign: CarouselDirection, edge: number): string {
  return `perspective(${CAROUSEL_PERSPECTIVE}px)`
    + ` translateX(${sign * CAROUSEL_SHIFT * edge}%)`
    + ` rotateY(${-sign * CAROUSEL_ANGLE * edge}deg)`
    + ` scale(${1 - (1 - CAROUSEL_SCALE) * edge})`
}

export function carouselPose(sign: CarouselDirection, edge: number): string {
  return pose(sign, edge)
}

export function carouselOutFrames(direction: CarouselDirection): Keyframe[] {
  const sign = (direction === 1 ? -1 : 1) as CarouselDirection
  return [
    { offset: 0, transform: pose(sign, 0), opacity: 1, filter: 'brightness(1)' },
    { offset: 0.55, opacity: 1 },
    { offset: 1, transform: pose(sign, 1), opacity: 0, filter: 'brightness(.55)' },
  ]
}

export function carouselInFrames(direction: CarouselDirection): Keyframe[] {
  const sign = direction
  return [
    { offset: 0, transform: pose(sign, 1), opacity: 0.6, filter: 'brightness(.65)' },
    { offset: 0.18, opacity: 1 },
    { offset: 1, transform: pose(sign, 0), opacity: 1, filter: 'brightness(1)' },
  ]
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

function findCanvas(wrapper: HTMLElement): HTMLCanvasElement | null {
  const canvas = wrapper.querySelector<HTMLCanvasElement>('canvas.spine-player-canvas')
  return canvas && canvas.width > 0 && canvas.height > 0 ? canvas : null
}

function findContainer(wrapper: HTMLElement, canvas: HTMLCanvasElement | null): HTMLElement | null {
  const playerDom = canvas?.parentElement
  if (playerDom?.parentElement && playerDom.parentElement !== wrapper) {
    return playerDom.parentElement
  }
  for (const child of Array.from(wrapper.children)) {
    if (child instanceof HTMLElement && /(^|\s)z-10(\s|$)/.test(String(child.className || ''))) {
      return child
    }
  }
  return null
}

interface CarouselState {
  pending: boolean
  dir: CarouselDirection
  wrapper: HTMLElement | null
  container: HTMLElement | null
  overlay: HTMLElement | null
  outAnim: Animation | null
  inAnim: Animation | null
  revealTimer: ReturnType<typeof setTimeout> | null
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
    wrapper: null,
    container: null,
    overlay: null,
    outAnim: null,
    inAnim: null,
    revealTimer: null,
    hitLayer: null,
    hitPointer: '',
  }

  function cancelAnimation(animation: Animation | null) {
    if (!animation) return
    try {
      animation.cancel()
    } catch {
      // Ignore stale animation handles.
    }
  }

  function releaseSnapshot() {
    const canvas = state.overlay?.querySelector('canvas')
    if (!canvas) return
    try {
      canvas.width = 0
      canvas.height = 0
    } catch {
      // Ignore canvas cleanup errors.
    }
  }

  function removeOverlay() {
    if (!state.overlay) return
    releaseSnapshot()
    try {
      state.overlay.remove()
    } catch {
      // Ignore detached overlays.
    }
    state.overlay = null
  }

  function restoreHit() {
    if (!state.hitLayer) return
    state.hitLayer.style.pointerEvents = state.hitPointer
    state.hitLayer = null
    state.hitPointer = ''
  }

  function restoreContainer() {
    const container = state.container
    if (!container) return
    container.style.opacity = ''
    container.style.transform = ''
    container.style.transformOrigin = ''
    container.style.backfaceVisibility = ''
    container.style.willChange = ''
    container.style.filter = ''
  }

  function lockHit(wrapper: HTMLElement) {
    const hit = wrapper.querySelector<HTMLElement>('.character-hit-layer')
    if (!hit) return
    state.hitLayer = hit
    state.hitPointer = hit.style.pointerEvents
    hit.style.pointerEvents = 'none'
  }

  function snapshot(canvas: HTMLCanvasElement): HTMLElement | null {
    const copy = document.createElement('canvas')
    copy.width = canvas.width
    copy.height = canvas.height
    let ctx: CanvasRenderingContext2D | null = null
    try {
      ctx = copy.getContext('2d')
    } catch {
      ctx = null
    }
    if (!ctx) return null
    try {
      ctx.drawImage(canvas, 0, 0)
    } catch {
      return null
    }
    copy.setAttribute('aria-hidden', 'true')
    copy.style.cssText = 'display:block;width:100%;height:100%'
    const box = document.createElement('div')
    box.className = 'bd2-carousel-out'
    box.setAttribute('aria-hidden', 'true')
    box.style.cssText = `position:absolute;inset:0;z-index:10;pointer-events:none;`
      + `transform-origin:${CAROUSEL_ORIGIN};will-change:transform,opacity;backface-visibility:hidden`
    box.appendChild(copy)
    return box
  }

  function playOut(box: HTMLElement) {
    let animation: Animation | null = null
    try {
      animation = box.animate(carouselOutFrames(state.dir), {
        duration: CAROUSEL_OUT_MS,
        easing: 'cubic-bezier(.45,0,.55,1)',
        fill: 'forwards',
      })
    } catch {
      animation = null
    }
    state.outAnim = animation
    if (!animation) {
      removeOverlay()
      return
    }
    const finish = () => {
      animation.onfinish = null
      animation.oncancel = null
      if (state.overlay === box) removeOverlay()
      if (state.outAnim === animation) state.outAnim = null
      try {
        animation.cancel()
      } catch {
        // Ignore already-finished animations.
      }
    }
    animation.onfinish = finish
    animation.oncancel = finish
  }

  function reveal() {
    state.pending = false
    if (state.revealTimer) {
      clearTimeout(state.revealTimer)
      state.revealTimer = null
    }
    cancelAnimation(state.inAnim)
    state.inAnim = null
    removeOverlay()
    restoreContainer()
    restoreHit()
  }

  function reset() {
    state.pending = false
    if (state.revealTimer) {
      clearTimeout(state.revealTimer)
      state.revealTimer = null
    }
    cancelAnimation(state.outAnim)
    state.outAnim = null
    cancelAnimation(state.inAnim)
    state.inAnim = null
    removeOverlay()
    restoreContainer()
    restoreHit()
  }

  function swap(wrapper: HTMLElement | null) {
    boostWallpaperFps()
    reset()
    if (!wrapper) return
    state.wrapper = wrapper
    const canvas = findCanvas(wrapper)
    const container = findContainer(wrapper, canvas)
    if (!container) return
    if (reducedMotion() || !canAnimate()) return

    state.pending = true
    state.container = container
    state.dir = Math.random() < 0.5 ? -1 : 1
    lockHit(wrapper)

    const box = canvas ? snapshot(canvas) : null
    if (box) {
      state.overlay = box
      container.parentNode?.insertBefore(box, container.nextSibling)
      playOut(box)
    }

    container.style.transformOrigin = CAROUSEL_ORIGIN
    container.style.backfaceVisibility = 'hidden'
    container.style.willChange = 'transform,opacity'
    container.style.transform = pose(state.dir, 1)
    container.style.opacity = '0'

    state.revealTimer = setTimeout(() => {
      state.revealTimer = null
      if (state.pending) reveal()
    }, CAROUSEL_HOLD_MS)
  }

  function enter() {
    const container = state.container
    if (!state.pending || !container) return
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        if (!state.pending || state.container !== container) return
        state.pending = false
        if (state.revealTimer) {
          clearTimeout(state.revealTimer)
          state.revealTimer = null
        }
        let animation: Animation | null = null
        try {
          animation = container.animate(carouselInFrames(state.dir), {
            duration: CAROUSEL_IN_MS,
            easing: 'cubic-bezier(.42,0,.28,1)',
            fill: 'forwards',
          })
        } catch {
          animation = null
        }
        state.inAnim = animation
        if (!animation) {
          reveal()
          return
        }
        const finish = () => {
          animation.onfinish = null
          animation.oncancel = null
          if (state.container !== container) return
          state.inAnim = null
          removeOverlay()
          restoreContainer()
          restoreHit()
          try {
            animation.cancel()
          } catch {
            // Ignore already-finished animations.
          }
        }
        animation.onfinish = finish
        animation.oncancel = finish
      })
    })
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

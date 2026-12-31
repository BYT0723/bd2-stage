type GL = WebGLRenderingContext | WebGL2RenderingContext

export type CarouselDirection = -1 | 1

export type CarouselSnapshot = {
  gl: GL
  framebuffer: WebGLFramebuffer
  texture: WebGLTexture
}

export type CarouselTransition = {
  active: boolean
  direction: CarouselDirection
  outStart: number
  inStart: number | null
}

let active = false
let direction: CarouselDirection = 1
let outStart = 0
let inStart: number | null = null
let snapshot: CarouselSnapshot | null = null

function now(): number {
  return typeof performance !== 'undefined' ? performance.now() : Date.now()
}

export function beginCarouselTransition(dir: CarouselDirection, startedAt = now()): void {
  releaseCarouselSnapshot()
  active = true
  direction = dir
  outStart = startedAt
  inStart = null
}

export function beginCarouselEnter(startedAt = now()): void {
  if (active && inStart === null) inStart = startedAt
}

export function endCarouselTransition(): void {
  active = false
  inStart = null
  releaseCarouselSnapshot()
}

export function isCarouselTransitionActive(): boolean {
  return active
}

export function getCarouselTransition(): CarouselTransition {
  return { active, direction, outStart, inStart }
}

export function setCarouselSnapshot(next: CarouselSnapshot): void {
  releaseCarouselSnapshot()
  snapshot = next
}

export function getCarouselSnapshot(): CarouselSnapshot | null {
  return snapshot
}

export function releaseCarouselSnapshot(): void {
  if (!snapshot) return
  const current = snapshot
  snapshot = null
  try {
    current.gl.deleteFramebuffer(current.framebuffer)
    current.gl.deleteTexture(current.texture)
  } catch {
    // The shared context may already be lost while tearing down.
  }
}

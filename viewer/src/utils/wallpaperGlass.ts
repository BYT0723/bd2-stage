export type GlassConfig = {
  radiusPx: number
  blurPx: number
  saturate: number
}

export type GlassRegion = {
  left: number
  top: number
  right: number
  bottom: number
  radiusPx: number
  stepX: number
  stepY: number
  saturate: number
}

export const GLASS_PANEL: GlassConfig = { radiusPx: 18, blurPx: 18, saturate: 1.12 }
export const GLASS_HUD: GlassConfig = { radiusPx: 12, blurPx: 14, saturate: 1.1 }
export const GLASS_BLUR_SPREAD = 0.75

export type GlassRect = {
  left: number
  top: number
  right: number
  bottom: number
}

/** Convert a DOM element rect (viewport CSS px) to canvas-local CSS px and blur steps. */
export function glassRegionFromRect(
  element: GlassRect,
  canvas: GlassRect,
  displayWidth: number,
  displayHeight: number,
  config: GlassConfig,
): GlassRegion | null {
  const canvasWidth = canvas.right - canvas.left
  const canvasHeight = canvas.bottom - canvas.top
  if (
    !Number.isFinite(displayWidth) || !Number.isFinite(displayHeight)
    || displayWidth <= 0 || displayHeight <= 0
    || !Number.isFinite(canvasWidth) || !Number.isFinite(canvasHeight)
    || canvasWidth <= 0 || canvasHeight <= 0
  ) return null
  const left = (element.left - canvas.left) * displayWidth / canvasWidth
  const right = (element.right - canvas.left) * displayWidth / canvasWidth
  const top = (element.top - canvas.top) * displayHeight / canvasHeight
  const bottom = (element.bottom - canvas.top) * displayHeight / canvasHeight
  if (!Number.isFinite(left) || !Number.isFinite(right) || !Number.isFinite(top) || !Number.isFinite(bottom)) return null
  if (right <= left || bottom <= top) return null
  return {
    left,
    top,
    right,
    bottom,
    radiusPx: Math.max(0, config.radiusPx),
    stepX: Math.max(0, config.blurPx) * GLASS_BLUR_SPREAD / displayWidth,
    stepY: Math.max(0, config.blurPx) * GLASS_BLUR_SPREAD / displayHeight,
    saturate: Math.max(0, config.saturate),
  }
}

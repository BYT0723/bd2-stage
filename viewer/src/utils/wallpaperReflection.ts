export const REFLECTION_MAX_WIDTH = 960
export const REFLECTION_DELAY = 180
export const REFLECTION_STRIP = 0.18
export const REFLECTION_RETRIES = 12
export const REFLECTION_RETRY_DELAY = 160
export const REFLECTION_DEFAULT_FPS = 30
export const REFLECTION_FPS_TOLERANCE = 1

export type ReflectionThemeStyle = {
  opacity: number
  blurPx: number
  saturate: number
}

const REFLECTION_THEME_STYLES: Record<'ink' | 'paper', ReflectionThemeStyle> = {
  ink: { opacity: 0.23, blurPx: 0.45, saturate: 1 },
  paper: { opacity: 0.065, blurPx: 2.6, saturate: 0.4 },
}

export function reflectionThemeStyle(theme: 'ink' | 'paper'): ReflectionThemeStyle {
  return theme === 'paper' ? REFLECTION_THEME_STYLES.paper : REFLECTION_THEME_STYLES.ink
}

export function reflectionGeometry(
  foot: number,
  sampleHeight: number,
): { footNorm: number; stripNorm: number; stripHeight: number } | null {
  if (!Number.isFinite(foot) || !Number.isFinite(sampleHeight) || sampleHeight <= 0 || foot <= 0) return null
  const clampedFoot = Math.min(Math.round(foot), Math.max(1, Math.round(sampleHeight)))
  const stripHeight = Math.max(1, Math.min(clampedFoot, Math.round(sampleHeight * REFLECTION_STRIP)))
  return {
    footNorm: clampedFoot / sampleHeight,
    stripNorm: stripHeight / sampleHeight,
    stripHeight,
  }
}

export function reflectionSampleSize(width: number, height: number): { width: number; height: number } {
  const scale = Math.min(1, REFLECTION_MAX_WIDTH / Math.max(1, width))
  return {
    width: Math.max(1, Math.round(width * scale)),
    height: Math.max(1, Math.round(height * scale)),
  }
}

export function findFootRowFromAlpha(
  data: ArrayLike<number>,
  width: number,
  height: number,
  bottomUp = false,
): number {
  if (!width || !height || data.length < width * height * 4) return 0
  const minPixels = Math.max(3, Math.round(width * 0.004))
  const rowHasFoot = (y: number) => {
    const row = y * width * 4
    let count = 0
    for (let x = 0; x < width; x++) {
      if (data[row + x * 4 + 3] > 8 && ++count >= minPixels) return true
    }
    return false
  }
  if (bottomUp) {
    for (let rowFromBottom = 0; rowFromBottom < height; rowFromBottom++) {
      if (rowHasFoot(rowFromBottom)) return Math.min(height, height - rowFromBottom)
    }
    return 0
  }
  for (let y = height - 1; y >= 0; y--) {
    if (rowHasFoot(y)) return Math.min(height, y + 1)
  }
  return 0
}

export function reflectionLiveCadence(options: {
  elapsed: number
  interval: number
  tolerance?: number
}): { due: boolean; advance: number } {
  const tolerance = options.tolerance ?? REFLECTION_FPS_TOLERANCE
  const elapsed = options.elapsed
  const interval = Math.max(1, options.interval)
  if (elapsed < interval - tolerance) return { due: false, advance: 0 }
  return {
    due: true,
    advance: Math.floor((elapsed + tolerance) / interval) * interval,
  }
}

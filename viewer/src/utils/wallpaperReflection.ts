export const REFLECTION_MAX_WIDTH = 960
export const REFLECTION_DELAY = 180
export const REFLECTION_STRIP = 0.18
export const REFLECTION_RETRIES = 12
export const REFLECTION_RETRY_DELAY = 160
export const REFLECTION_DEFAULT_FPS = 30
export const REFLECTION_FPS_TOLERANCE = 1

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
): number {
  if (!width || !height || data.length < width * height * 4) return 0
  const minPixels = Math.max(3, Math.round(width * 0.004))
  for (let y = height - 1; y >= 0; y--) {
    const row = y * width * 4
    let count = 0
    for (let x = 0; x < width; x++) {
      if (data[row + x * 4 + 3] > 8 && ++count >= minPixels) {
        return Math.min(height, y + 1)
      }
    }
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

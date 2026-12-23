export const BALL_SIZE = 58
export const BALL_DOCK_VISIBLE_WIDTH = 24
export const BALL_EXPANDED_WIDTH = 70
export const BALL_HOVER_WIDTH = 34

export function clampOffsetPercent(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.max(-50, Math.min(50, value))
}

export function formatOffsetPercent(rawPercent: number): string {
  const value = Math.round((Number(rawPercent) || 0) * 10) / 10
  return Number.isInteger(value) ? String(value) : value.toFixed(1)
}

export function parseOffsetPercent(input: string | number): number | null {
  const parsed = Number.parseFloat(String(input).replace(/[^0-9.-]/g, ''))
  if (!Number.isFinite(parsed)) return null
  return clampOffsetPercent(parsed)
}

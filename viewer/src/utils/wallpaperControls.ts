export const BALL_SIZE = 58
export const BALL_DOCK_VISIBLE_WIDTH = 24
export const BALL_EXPANDED_WIDTH = 70
export const BALL_HOVER_WIDTH = 34

export function clampOffsetPercent(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.max(-50, Math.min(50, value))
}

export function clampBallPosition(
  x: number,
  y: number,
  width: number,
  height: number,
  autoHide: boolean,
): { x: number; y: number } {
  const margin = 4
  const minX = autoHide ? -BALL_SIZE + BALL_DOCK_VISIBLE_WIDTH : 0
  const maxX = Math.max(minX, width - (autoHide ? BALL_DOCK_VISIBLE_WIDTH : BALL_SIZE))
  const minY = margin
  const maxY = Math.max(minY, height - BALL_SIZE - margin)
  return {
    x: Math.min(Math.max(Number.isFinite(x) ? x : 0, minX), maxX),
    y: Math.min(Math.max(Number.isFinite(y) ? y : 0, minY), maxY),
  }
}

export function defaultBallPosition(width: number, height: number, autoHide: boolean) {
  const x = Math.max(0, width - (autoHide ? BALL_DOCK_VISIBLE_WIDTH : BALL_SIZE))
  const clamped = clampBallPosition(x, Math.max(0, (height - BALL_SIZE) / 2), width, height, autoHide)
  return { ...clamped, side: 'right' as const }
}

export function positionPanelNearBall(
  ballX: number,
  ballY: number,
  panelWidth: number,
  panelHeight: number,
  viewportWidth: number,
  viewportHeight: number,
  preferRight: boolean,
  gap = 12,
  margin = 12,
): { left: number; top: number } {
  const width = Math.max(0, Math.min(panelWidth, Math.max(0, viewportWidth - margin * 2)))
  const height = Math.max(0, panelHeight)
  const right = ballX + BALL_SIZE + gap
  const left = ballX - gap - width
  const fits = (x: number) => x >= margin && x + width <= viewportWidth - margin
  const preferred = preferRight ? right : left
  const fallback = preferRight ? left : right
  const rawLeft = fits(preferred) ? preferred : fits(fallback) ? fallback : preferred
  const maxLeft = Math.max(margin, viewportWidth - width - margin)
  const maxTop = Math.max(margin, viewportHeight - height - margin)
  const centeredTop = ballY + BALL_SIZE / 2 - height / 2
  return {
    left: Math.min(Math.max(rawLeft, margin), maxLeft),
    top: Math.min(Math.max(centeredTop, margin), maxTop),
  }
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

import { normalizeFpsMode, type FpsMode } from '@/utils/wallpaperPrefs'

export type FpsTarget = 0 | 30 | 60

export const FPS_IDLE_MS = 5000
const PANEL_CHECK_INTERVAL_MS = 250
const INPUT_EVENTS = ['pointerdown', 'pointermove', 'pointerup', 'wheel', 'keydown', 'touchstart'] as const

type RafCallback = FrameRequestCallback
type RafNode = { id: number; cb: RafCallback; canceled: boolean }

export interface FpsScheduler {
  set(active?: FpsMode | FpsTarget | string, idle?: FpsMode | FpsTarget | string): void
  get(): { fps: FpsTarget; idle: FpsTarget }
  target(): FpsTarget
  boost(): void
  installed(): boolean
}

type SchedulerWindow = Pick<Window, 'requestAnimationFrame' | 'cancelAnimationFrame'> & {
  setTimeout?: typeof setTimeout
}

type SchedulerDocument = Pick<Document, 'querySelector' | 'addEventListener'> & {
  hidden?: boolean
}

export function normalizeFpsTarget(value: unknown, fallback: FpsTarget = 0): FpsTarget {
  if (value === 0 || value === '0') return 0
  const mode = normalizeFpsMode(value)
  if (mode === 30 || mode === 60) return mode
  if (mode === 'refresh') return 0
  return fallback
}

export function effectiveIdleTarget(active: FpsTarget, idle: FpsTarget): FpsTarget {
  if (idle > 0 && active > 0 && idle > active) return active
  return idle
}

export function createFpsScheduler(
  win: SchedulerWindow = window,
  doc: SchedulerDocument = document,
  now: () => number = () => Date.now(),
): FpsScheduler {
  let activeTarget: FpsTarget = 0
  let idleTarget: FpsTarget = 0
  let activeUntil = 0
  let installed = false
  let rafId: number | null = null
  let nextAt = 0
  let lastTarget = -1
  let warned = false
  let nextNodeId = 1
  const queue: RafNode[] = []
  const nodes: Record<number, RafNode> = {}

  const realRaf = win.requestAnimationFrame.bind(win)
  const realCaf = win.cancelAnimationFrame.bind(win)

  function warnOnce(error: unknown) {
    if (warned) return
    warned = true
    try {
      console.warn('[bd2-fps] rAF callback error', error)
    } catch {
      // console may be unavailable.
    }
  }

  function runQueue(timestamp: number) {
    const run = queue.splice(0, queue.length)
    for (const node of run) {
      delete nodes[node.id]
      if (node.canceled) continue
      try {
        node.cb.call(win, timestamp)
      } catch (error) {
        warnOnce(error)
      }
    }
  }

  function budget() {
    const target = targetValue()
    if (target !== lastTarget) {
      lastTarget = target
      nextAt = 0
    }
    return target > 0 ? 1000 / target : 0
  }

  function tick(timestamp: number) {
    rafId = null
    const step = budget()
    if (step <= 0 || nextAt === 0 || timestamp >= nextAt) {
      if (step > 0) {
        nextAt = (nextAt && timestamp - nextAt > step) ? timestamp + step : (nextAt || timestamp) + step
      }
      runQueue(timestamp)
    }
    if (queue.length) schedule()
  }

  function schedule() {
    if (rafId !== null || !installed) return
    rafId = realRaf(tick)
  }

  function wrapRaf(callback: RafCallback) {
    // Negative IDs keep wrapped handles separate from native positive browser IDs.
    const id = -nextNodeId++
    const node: RafNode = { id, cb: callback, canceled: false }
    nodes[id] = node
    queue.push(node)
    schedule()
    return id
  }

  function wrapCaf(id: number) {
    const node = nodes[id]
    if (node) {
      node.canceled = true
      delete nodes[id]
      return
    }
    realCaf(id)
  }

  function install() {
    if (installed) return
    installed = true
    win.requestAnimationFrame = wrapRaf
    win.cancelAnimationFrame = wrapCaf
    nextAt = 0
  }

  let panelCheckAt = 0
  let panelCached = false
  function panelVisible() {
    const n = now()
    if (n - panelCheckAt < PANEL_CHECK_INTERVAL_MS) return panelCached
    panelCheckAt = n
    try {
      const panel = doc.querySelector('.wc-panel')
      panelCached = !!panel && typeof panel.getClientRects === 'function' && panel.getClientRects().length > 0
    } catch {
      panelCached = false
    }
    return panelCached
  }

  function targetValue(): FpsTarget {
    if (now() < activeUntil) return activeTarget
    if (panelVisible()) return activeTarget
    return effectiveIdleTarget(activeTarget, idleTarget)
  }

  function boost() {
    const wasIdle = now() >= activeUntil
    activeUntil = now() + FPS_IDLE_MS
    if (wasIdle) nextAt = 0
  }

  function set(active?: FpsMode | FpsTarget | string, idle?: FpsMode | FpsTarget | string) {
    if (typeof active !== 'undefined') activeTarget = normalizeFpsTarget(active, activeTarget)
    if (typeof idle !== 'undefined') idleTarget = normalizeFpsTarget(idle, idleTarget)
    nextAt = 0
    if (activeTarget || idleTarget) install()
  }

  return {
    set,
    get: () => ({ fps: activeTarget, idle: idleTarget }),
    target: targetValue,
    boost,
    installed: () => installed,
  }
}

let activeScheduler: FpsScheduler | null = null

export function boostWallpaperFps() {
  activeScheduler?.boost()
}

export function installWallpaperFps(
  win: (SchedulerWindow & Partial<Window> & { __bd2Fps?: unknown; __bd2FpsBoost?: () => void }) =
    window as unknown as SchedulerWindow & Partial<Window> & { __bd2Fps?: unknown; __bd2FpsBoost?: () => void },
  doc: SchedulerDocument = document,
): FpsScheduler {
  const scheduler = createFpsScheduler(win, doc)
  activeScheduler = scheduler
  const targetWindow = win as unknown as {
    __bd2Fps?: unknown
    __bd2FpsBoost?: () => void
    addEventListener?: Window['addEventListener']
  }
  targetWindow.__bd2Fps = {
    version: 1,
    set: scheduler.set,
    get: scheduler.get,
    target: scheduler.target,
    boost: scheduler.boost,
    installed: scheduler.installed,
  }
  targetWindow.__bd2FpsBoost = scheduler.boost

  const onInput = () => scheduler.boost()
  for (const eventName of INPUT_EVENTS) {
    win.addEventListener?.(eventName, onInput, { capture: true, passive: true })
  }
  doc.addEventListener('visibilitychange', () => {
    if (!doc.hidden) scheduler.boost()
  })
  return scheduler
}

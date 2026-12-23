import {
  isVideoPath,
  normalizeFpsMode,
  normalizeReflectionFps,
  normalizeWallpaperColor,
  normalizeWallpaperPath,
  type FpsMode,
  type WallpaperPrefs,
} from './wallpaperPrefs'
import { applyBackgroundToSlots, isDarkScheme } from './wallpaperTheme'

export type WallpaperPropertyTarget = WallpaperPrefs & {
  backgroundLight?: string | null
  backgroundDark?: string | null
}
export type WallpaperAudioLanguage = 'JP' | 'KR'
export type WallpaperSettingsTarget = {
  audioLanguage: WallpaperAudioLanguage
  setAudioLanguage(language: WallpaperAudioLanguage): void
}

type WallpaperPropertyListenerLike = {
  applyUserProperties?: (properties?: Record<string, unknown>) => void
  applyGeneralProperties?: (properties?: Record<string, unknown>) => void
  setPaused?: (paused: boolean) => void
}

type WallpaperWindow = Window & {
  wallpaperPropertyListener?: WallpaperPropertyListenerLike
}

const COLOR_PROPERTY_MAP: Record<string, keyof WallpaperPropertyTarget> = {
  bgColor: 'backgroundColor',
  uiAccent: 'uiAccent',
  uiButtonBg: 'uiButtonBg',
  uiButtonDot: 'uiButtonDot',
  uiPanelBg: 'uiPanelBg',
  uiPanelText: 'uiPanelText',
  schemecolor: 'uiAccent',
}

const PERCENT_PROPERTY_MAP: Record<string, keyof WallpaperPropertyTarget> = {
  roleScale: 'roleScale',
  volume: 'volume',
  logoScale: 'logoScale',
  bgOpacity: 'bgOpacity',
  panelOpacity: 'panelOpacity',
  foregroundOpacity: 'foregroundOpacity',
}

const RAW_NUMBER_PROPERTY_MAP: Record<string, keyof WallpaperPropertyTarget> = {
  roleOffsetX: 'roleOffsetX',
  roleOffsetY: 'roleOffsetY',
  shadowOffsetX: 'shadowOffsetX',
  shadowOffsetY: 'shadowOffsetY',
  shadowScale: 'shadowScale',
}

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value))
}

function finitePropertyValue(value: unknown): number | null {
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

function parseToggle(value: unknown): boolean | null {
  if (typeof value === 'boolean') return value
  const raw = String(value ?? '').trim().toLowerCase()
  if (raw === 'on' || raw === 'true' || raw === '1') return true
  if (raw === 'off' || raw === 'false' || raw === '0') return false
  return null
}

function applyPathProperty(
  target: WallpaperPropertyTarget,
  key: 'background' | 'foreground' | 'bgImage' | 'background_dark' | 'backgroundDark',
  value: unknown,
): boolean {
  const path = normalizeWallpaperPath(value)
  if (key === 'background' || key === 'bgImage') {
    target.backgroundLight = path || null
    const isDark = isDarkScheme()
    const chosen = isDark
      ? (target.backgroundDark || target.backgroundLight)
      : (target.backgroundLight || target.backgroundDark)
    applyBackgroundToSlots(target as Parameters<typeof applyBackgroundToSlots>[0], chosen)
    return true
  }
  if (key === 'background_dark' || key === 'backgroundDark') {
    target.backgroundDark = path || null
    if (isDarkScheme()) {
      applyBackgroundToSlots(
        target as Parameters<typeof applyBackgroundToSlots>[0],
        target.backgroundDark || target.backgroundLight,
      )
    }
    return true
  }
  if (key === 'foreground') {
    if (isVideoPath(path)) {
      target.customForegroundVideo = path
      target.customForegroundImage = null
    } else {
      target.customForegroundImage = path || null
      target.customForegroundVideo = null
    }
    return true
  }
  return false
}

export function applyWallpaperProperty(
  target: WallpaperPropertyTarget,
  settings: WallpaperSettingsTarget,
  name: string,
  rawValue: unknown,
): boolean {
  const value = rawValue && typeof rawValue === 'object' && 'value' in rawValue
    ? (rawValue as { value: unknown }).value
    : rawValue

  if (name === 'background' || name === 'foreground' || name === 'bgImage' || name === 'background_dark' || name === 'backgroundDark') {
    return applyPathProperty(target, name, value)
  }

  if (name === 'audioLanguage') {
    const lang = String(value ?? '').trim().toUpperCase()
    if (lang === 'JP' || lang === '0') {
      settings.setAudioLanguage('JP')
      return true
    }
    if (lang === 'KR' || lang === '1') {
      settings.setAudioLanguage('KR')
      return true
    }
    return false
  }

  if (name === 'fps' || name === 'fpsIdle') {
    const mode = normalizeFpsMode(value)
    if (mode === null) return false
    target[name] = mode as FpsMode
    return true
  }

  if (name === 'hud' || name === 'petals') {
    const toggle = parseToggle(value)
    if (toggle === null) return false
    if (name === 'hud') target.hudVisible = toggle
    else target.petalsEnabled = toggle
    return true
  }

  if (name === 'reflectionFps') {
    const fps = normalizeReflectionFps(value)
    if (fps === null) return false
    target.reflectionFps = fps
    return true
  }

  const writable = target as unknown as Record<string, string | number | boolean | null>

  const colorKey = COLOR_PROPERTY_MAP[name]
  if (colorKey) {
    const color = normalizeWallpaperColor(value)
    if (!color) return false
    writable[colorKey] = color
    return true
  }

  if (PERCENT_PROPERTY_MAP[name]) {
    const n = finitePropertyValue(value)
    if (n === null) return false
    const fraction = n / 100
    if (name === 'volume') target.volume = clamp(fraction, 0, 1)
    else if (name === 'bgOpacity') target.bgOpacity = clamp(fraction, 0.05, 1)
    else if (name === 'panelOpacity') target.panelOpacity = clamp(fraction, 0.3, 1)
    else if (name === 'foregroundOpacity') target.foregroundOpacity = clamp(fraction, 0, 1)
    else writable[PERCENT_PROPERTY_MAP[name]] = fraction
    return true
  }

  const rawKey = RAW_NUMBER_PROPERTY_MAP[name]
  if (rawKey) {
    const n = finitePropertyValue(value)
    if (n === null) return false
    if (name === 'shadowOffsetX' || name === 'shadowOffsetY' || name === 'roleOffsetX' || name === 'roleOffsetY') {
      writable[rawKey] = clamp(n, -50, 50)
    } else if (name === 'shadowScale') {
      writable[rawKey] = clamp(n, 0, 200)
    } else {
      writable[rawKey] = n
    }
    return true
  }

  return false
}

export function applyWallpaperProperties(
  target: WallpaperPropertyTarget,
  settings: WallpaperSettingsTarget,
  properties: Record<string, unknown> | null | undefined,
): void {
  if (!properties || typeof properties !== 'object') return
  for (const [name, value] of Object.entries(properties)) {
    applyWallpaperProperty(target, settings, name, value)
  }
}

function logWallpaperProperties(kind: 'user' | 'general', properties: Record<string, unknown> | undefined): void {
  if (typeof window === 'undefined') return
  try {
    const raw = JSON.stringify(properties ?? {})
    const existing = JSON.parse(window.localStorage.getItem('dsh-props-log') || '[]') as unknown[]
    existing.push({
      t: Date.now(),
      kind,
      keys: properties && typeof properties === 'object' ? Object.keys(properties) : [],
      raw: raw.slice(0, 900),
    })
    window.localStorage.setItem('dsh-props-log', JSON.stringify(existing.slice(-30)))
  } catch {
    // logging must never break property delivery
  }
}

export function installWallpaperPropertyListener(
  target: WallpaperPropertyTarget,
  settings: WallpaperSettingsTarget,
): () => void {
  if (typeof window === 'undefined') return () => {}
  const win = window as WallpaperWindow
  const listener = (win.wallpaperPropertyListener ??= {})
  const previousUser = listener.applyUserProperties
  const previousGeneral = listener.applyGeneralProperties

  const applyUserProperties = (properties?: Record<string, unknown>) => {
    logWallpaperProperties('user', properties)
    applyWallpaperProperties(target, settings, properties)
    if (typeof previousUser === 'function') previousUser(properties)
  }
  const applyGeneralProperties = (properties?: Record<string, unknown>) => {
    logWallpaperProperties('general', properties)
    if (typeof previousGeneral === 'function') previousGeneral(properties)
  }

  listener.applyUserProperties = applyUserProperties
  listener.applyGeneralProperties = applyGeneralProperties
  if (typeof listener.setPaused !== 'function') listener.setPaused = () => {}

  return () => {
    if (listener.applyUserProperties === applyUserProperties) listener.applyUserProperties = previousUser
    if (listener.applyGeneralProperties === applyGeneralProperties) listener.applyGeneralProperties = previousGeneral
  }
}

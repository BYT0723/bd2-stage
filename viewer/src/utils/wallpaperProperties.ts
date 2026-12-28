import {
  normalizeFpsMode,
  normalizeReflectionFps,
  normalizeWallpaperColor,
  type FpsMode,
  type WallpaperPrefs,
} from './wallpaperPrefs'

import { normalizeStageThemePreference } from './wallpaperStage'

export type WallpaperPropertyTarget = WallpaperPrefs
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
  panelOpacity: 'panelOpacity',
}

const RAW_NUMBER_PROPERTY_MAP: Record<string, keyof WallpaperPropertyTarget> = {
  roleOffsetX: 'roleOffsetX',
  roleOffsetY: 'roleOffsetY',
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

export function applyWallpaperProperty(
  target: WallpaperPropertyTarget,
  settings: WallpaperSettingsTarget,
  name: string,
  rawValue: unknown,
): boolean {
  const value = rawValue && typeof rawValue === 'object' && 'value' in rawValue
    ? (rawValue as { value: unknown }).value
    : rawValue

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

  if (name === 'hud' || name === 'petals' || name === 'compactPanel') {
    const toggle = parseToggle(value)
    if (toggle === null) return false
    if (name === 'hud') target.hudVisible = toggle
    else if (name === 'petals') target.petalsEnabled = toggle
    else target.compactPanelEnabled = toggle
    return true
  }

  if (name === 'reflectionFps') {
    const fps = normalizeReflectionFps(value)
    if (fps === null) return false
    target.reflectionFps = fps
    return true
  }

  if (name === 'stageTheme') {
    const stageTheme = normalizeStageThemePreference(value)
    if (stageTheme === null) return false
    target.stageTheme = stageTheme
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
    else if (name === 'panelOpacity') target.panelOpacity = clamp(fraction, 0.3, 1)
    else writable[PERCENT_PROPERTY_MAP[name]] = fraction
    return true
  }

  const rawKey = RAW_NUMBER_PROPERTY_MAP[name]
  if (rawKey) {
    const n = finitePropertyValue(value)
    if (n === null) return false
    writable[rawKey] = clamp(n, -50, 50)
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
    applyWallpaperProperties(target, settings, properties)
    if (typeof previousUser === 'function') previousUser(properties)
  }
  const applyGeneralProperties = (properties?: Record<string, unknown>) => {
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

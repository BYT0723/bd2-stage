export type NameLanguage = 'zh' | 'ja' | 'en'
export type FpsMode = 30 | 60 | 'refresh'

export const WALLPAPER_PREFS_KEY = 'bd2-wallpaper-prefs'
export const DEFAULT_BACKGROUND_LIGHT = './backgrounds/bd2-parchment-2560x1440.jpg'
export const DEFAULT_BACKGROUND_DARK = './backgrounds/bd2-starlit-vault-2560x1440.jpg'

export type WallpaperPrefs = {
  wallpaperMode: boolean
  roleScale: number
  roleOffsetX: number
  roleOffsetY: number
  backgroundColor: string
  customBackgroundImage: string | null
  customBackgroundVideo: string | null
  customForegroundImage: string | null
  customForegroundVideo: string | null
  volume: number
  selectedCharacterId: string
  logoVisible: boolean
  logoScale: number
  logoOffsetX: number
  logoOffsetY: number
  ballAutoHide: boolean
  nameLang: NameLanguage
  bgOpacity: number
  panelOpacity: number
  uiAccent: string
  uiButtonBg: string
  uiButtonDot: string
  uiPanelBg: string
  uiPanelText: string
  shadowOffsetX: number
  shadowOffsetY: number
  shadowScale: number
  foregroundOpacity: number
  fps: FpsMode
  fpsIdle: FpsMode
  hudVisible: boolean
  petalsEnabled: boolean
  reflectionFps: 15 | 30 | 60
}

export const WALLPAPER_DEFAULTS: WallpaperPrefs = {
  wallpaperMode: true,
  roleScale: 1,
  roleOffsetX: 0,
  roleOffsetY: 0,
  backgroundColor: '#ffffff',
  customBackgroundImage: null,
  customBackgroundVideo: null,
  customForegroundImage: null,
  customForegroundVideo: null,
  volume: 0.35,
  selectedCharacterId: '004302',
  logoVisible: false,
  logoScale: 2.3,
  logoOffsetX: -34,
  logoOffsetY: -40,
  ballAutoHide: true,
  nameLang: 'zh',
  bgOpacity: 1,
  panelOpacity: 0.9,
  uiAccent: '#d9b26a',
  uiButtonBg: '#1c1710',
  uiButtonDot: '#d9b26a',
  uiPanelBg: '#12100b',
  uiPanelText: '#f2ead8',
  shadowOffsetX: 0,
  shadowOffsetY: 0,
  shadowScale: 100,
  foregroundOpacity: 0.45,
  fps: 'refresh',
  fpsIdle: 30,
  hudVisible: false,
  petalsEnabled: false,
  reflectionFps: 30,
}

const HEX_COLOR = /^#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?$/
const VIDEO_PATH = /\.(webm|mp4)(\?.*)?$/i
const IMAGE_PATH = /\.(avif|bmp|gif|jpe?g|png|svg|webp)(\?.*)?$/i
const HTTP_URL = /^https?:\/\//i
export type MediaKind = 'video' | 'image' | 'unknown'
const mediaKindCache = new Map<string, MediaKind>
const STORED_KEYS: Array<keyof WallpaperPrefs> = [
  'wallpaperMode', 'roleScale', 'roleOffsetX', 'roleOffsetY', 'backgroundColor',
  'customBackgroundImage', 'customBackgroundVideo', 'customForegroundImage',
  'customForegroundVideo', 'volume', 'selectedCharacterId', 'logoVisible',
  'logoScale', 'logoOffsetX', 'logoOffsetY', 'ballAutoHide', 'nameLang',
  'bgOpacity', 'panelOpacity', 'uiAccent', 'uiButtonBg', 'uiButtonDot',
  'uiPanelBg', 'uiPanelText', 'shadowOffsetX', 'shadowOffsetY', 'shadowScale',
  'foregroundOpacity', 'fps', 'fpsIdle', 'hudVisible', 'petalsEnabled',
  'reflectionFps',
]

export function isVideoPath(value: string | null | undefined): boolean {
  return !!value && VIDEO_PATH.test(value)
}

export function needsMediaTypeProbe(value: string | null | undefined): boolean {
  const src = (value || '').trim()
  return HTTP_URL.test(src) && !VIDEO_PATH.test(src) && !IMAGE_PATH.test(src)
}

export function cachedMediaKind(value: string): MediaKind | null {
  return mediaKindCache.get(value) ?? null
}

export async function probeMediaKind(value: string): Promise<MediaKind> {
  const cached = mediaKindCache.get(value)
  if (cached) return cached
  try {
    const response = await fetch(value, { method: 'HEAD' })
    const type = (response.headers.get('content-type') || '').toLowerCase()
    const kind: MediaKind = type.startsWith('video/')
      ? 'video'
      : type.startsWith('image/') ? 'image' : 'unknown'
    if (kind !== 'unknown') mediaKindCache.set(value, kind)
    return kind
  } catch {
    return 'unknown'
  }
}

function finiteNumber(value: unknown): number | null {
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value))
}

export function normalizeNameLang(value: unknown): NameLanguage | null {
  return value === 'zh' || value === 'ja' || value === 'en' ? value : null
}

export function normalizeFpsMode(value: unknown): FpsMode | null {
  const raw = String(value ?? '').trim().toLowerCase()
  if (raw === '30' || raw === '60') return Number(raw) as 30 | 60
  if (raw === 'refresh' || raw === 'auto' || raw === 'monitor' || raw === 'display' || raw === '跟随' || raw === '跟随刷新率') {
    return 'refresh'
  }
  return null
}

export function normalizeReflectionFps(value: unknown): 15 | 30 | 60 | null {
  const n = Number(value)
  return n === 15 || n === 30 || n === 60 ? n : null
}

export function normalizeWallpaperColor(value: unknown): string | null {
  const raw = String(value ?? '').trim()
  if (HEX_COLOR.test(raw)) return raw
  const parts = raw.split(/\s+/).map(Number)
  if (parts.length < 3 || parts.some(part => !Number.isFinite(part))) return null
  const channel = (n: number) => clamp(Math.round(n * 255), 0, 255).toString(16).padStart(2, '0')
  return `#${channel(parts[0])}${channel(parts[1])}${channel(parts[2])}`
}

export function normalizeWallpaperPath(value: unknown): string {
  const raw = String(value ?? '').trim()
  if (!raw) return ''
  if (/^[a-zA-Z]:[\\/]/.test(raw)) return `file:///${raw.replace(/\\/g, '/')}`
  return raw
}

export function hexToRgba(color: string, alpha: number): string {
  const normalized = normalizeWallpaperColor(color)
  if (!normalized) return `rgba(255, 255, 255, ${alpha})`
  let hex = normalized.slice(1)
  if (hex.length === 3) hex = hex.split('').map(ch => ch + ch).join('')
  const value = Number.parseInt(hex, 16)
  return `rgba(${(value >> 16) & 255}, ${(value >> 8) & 255}, ${value & 255}, ${alpha})`
}

export function createWallpaperPrefsSnapshot(state: WallpaperPrefs): WallpaperPrefs {
  return {
    wallpaperMode: state.wallpaperMode,
    roleScale: state.roleScale,
    roleOffsetX: state.roleOffsetX,
    roleOffsetY: state.roleOffsetY,
    backgroundColor: state.backgroundColor,
    customBackgroundImage: state.customBackgroundImage,
    customBackgroundVideo: state.customBackgroundVideo,
    customForegroundImage: state.customForegroundImage,
    customForegroundVideo: state.customForegroundVideo,
    volume: state.volume,
    selectedCharacterId: state.selectedCharacterId,
    logoVisible: state.logoVisible,
    logoScale: state.logoScale,
    logoOffsetX: state.logoOffsetX,
    logoOffsetY: state.logoOffsetY,
    ballAutoHide: state.ballAutoHide,
    nameLang: state.nameLang,
    bgOpacity: state.bgOpacity,
    panelOpacity: state.panelOpacity,
    uiAccent: state.uiAccent,
    uiButtonBg: state.uiButtonBg,
    uiButtonDot: state.uiButtonDot,
    uiPanelBg: state.uiPanelBg,
    uiPanelText: state.uiPanelText,
    shadowOffsetX: state.shadowOffsetX,
    shadowOffsetY: state.shadowOffsetY,
    shadowScale: state.shadowScale,
    foregroundOpacity: state.foregroundOpacity,
    fps: state.fps,
    fpsIdle: state.fpsIdle,
    hudVisible: state.hudVisible,
    petalsEnabled: state.petalsEnabled,
    reflectionFps: state.reflectionFps,
  }
}

export function loadWallpaperPrefs(
  validCharacterIds?: Iterable<string>,
  storage: Pick<Storage, 'getItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): WallpaperPrefs {
  const result: WallpaperPrefs = { ...WALLPAPER_DEFAULTS }
  const valid = validCharacterIds ? new Set(validCharacterIds) : null
  if (valid && !valid.has(result.selectedCharacterId)) result.selectedCharacterId = ''
  if (!storage) return result

  let raw: Record<string, unknown> | null = null
  try {
    const stored = storage.getItem(WALLPAPER_PREFS_KEY)
    if (stored) raw = JSON.parse(stored) as Record<string, unknown>
  } catch {
    return result
  }
  if (!raw || typeof raw !== 'object') return result

  if (typeof raw.wallpaperMode === 'boolean') result.wallpaperMode = raw.wallpaperMode
  if (typeof raw.logoVisible === 'boolean') result.logoVisible = raw.logoVisible
  if (typeof raw.ballAutoHide === 'boolean') result.ballAutoHide = raw.ballAutoHide
  if (typeof raw.hudVisible === 'boolean') result.hudVisible = raw.hudVisible
  if (typeof raw.petalsEnabled === 'boolean') result.petalsEnabled = raw.petalsEnabled

  const nameLang = normalizeNameLang(raw.nameLang)
  if (nameLang) result.nameLang = nameLang

  if (typeof raw.backgroundColor === 'string') {
    const color = normalizeWallpaperColor(raw.backgroundColor)
    if (color) result.backgroundColor = color
  }
  for (const key of ['uiAccent', 'uiButtonBg', 'uiButtonDot', 'uiPanelBg', 'uiPanelText'] as const) {
    const color = normalizeWallpaperColor(raw[key])
    if (color) result[key] = color
  }

  for (const key of ['customBackgroundImage', 'customBackgroundVideo', 'customForegroundImage', 'customForegroundVideo'] as const) {
    if (raw[key] === null || raw[key] === undefined) result[key] = null
    else if (typeof raw[key] === 'string') result[key] = normalizeWallpaperPath(raw[key]) || null
  }

  const roleScale = finiteNumber(raw.roleScale)
  if (roleScale !== null) result.roleScale = roleScale
  for (const key of ['roleOffsetX', 'roleOffsetY', 'shadowOffsetX', 'shadowOffsetY'] as const) {
    const n = finiteNumber(raw[key])
    if (n !== null) result[key] = clamp(n, -50, 50)
  }
  const volume = finiteNumber(raw.volume)
  if (volume !== null) result.volume = clamp(volume, 0, 1)
  const logoScale = finiteNumber(raw.logoScale)
  if (logoScale !== null) result.logoScale = logoScale
  for (const key of ['logoOffsetX', 'logoOffsetY'] as const) {
    const n = finiteNumber(raw[key])
    if (n !== null) result[key] = n
  }
  const bgOpacity = finiteNumber(raw.bgOpacity)
  if (bgOpacity !== null) result.bgOpacity = clamp(bgOpacity, 0.05, 1)
  const panelOpacity = finiteNumber(raw.panelOpacity)
  if (panelOpacity !== null) result.panelOpacity = clamp(panelOpacity, 0.3, 1)
  const shadowScale = finiteNumber(raw.shadowScale)
  if (shadowScale !== null) result.shadowScale = clamp(shadowScale, 0, 200)
  const foregroundOpacity = finiteNumber(raw.foregroundOpacity)
  if (foregroundOpacity !== null) result.foregroundOpacity = clamp(foregroundOpacity, 0, 1)

  const fps = normalizeFpsMode(raw.fps)
  if (fps !== null) result.fps = fps
  const fpsIdle = normalizeFpsMode(raw.fpsIdle)
  if (fpsIdle !== null) result.fpsIdle = fpsIdle
  const reflectionFps = normalizeReflectionFps(raw.reflectionFps)
  if (reflectionFps !== null) result.reflectionFps = reflectionFps

  if (typeof raw.selectedCharacterId === 'string') {
    if (!valid || valid.has(raw.selectedCharacterId)) result.selectedCharacterId = raw.selectedCharacterId
  }
  return result
}

export function persistWallpaperPrefs(
  state: WallpaperPrefs,
  storage: Pick<Storage, 'setItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): boolean {
  if (!storage) return false
  const snapshot = createWallpaperPrefsSnapshot(state)
  try {
    storage.setItem(WALLPAPER_PREFS_KEY, JSON.stringify(snapshot))
    return true
  } catch {
    try {
      storage.setItem(WALLPAPER_PREFS_KEY, JSON.stringify({ ...snapshot, customBackgroundImage: null }))
      return true
    } catch {
      return false
    }
  }
}

export function pickStoredPrefsKeys(): Array<keyof WallpaperPrefs> {
  return [...STORED_KEYS]
}

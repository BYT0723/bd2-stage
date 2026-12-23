import {
  DEFAULT_BACKGROUND_DARK,
  DEFAULT_BACKGROUND_LIGHT,
  isVideoPath,
  normalizeWallpaperPath,
  type WallpaperPrefs,
} from '@/utils/wallpaperPrefs'

export const SYSTEM_BACKGROUNDS = [DEFAULT_BACKGROUND_LIGHT, DEFAULT_BACKGROUND_DARK] as const

export type BackgroundThemeTarget = WallpaperPrefs & {
  backgroundLight?: string | null
  backgroundDark?: string | null
  customBackgroundImage: string | null
  customBackgroundVideo: string | null
  customForegroundImage: string | null
  customForegroundVideo: string | null
}

export interface BackgroundThemeController {
  isDark: boolean
  refresh(): void
  destroy(): void
}

type MediaQueryListLike = {
  matches: boolean
  addEventListener?: (type: 'change', listener: () => void) => void
  removeEventListener?: (type: 'change', listener: () => void) => void
  addListener?: (listener: () => void) => void
  removeListener?: (listener: () => void) => void
}

type ThemeWindowLike = {
  matchMedia?: (query: string) => MediaQueryListLike
}

type ThemeDocumentLike = {
  documentElement?: {
    classList?: { toggle?: (name: string, force?: boolean) => boolean }
  }
}

export function isSystemBackground(path: string | null | undefined): boolean {
  return !path || (SYSTEM_BACKGROUNDS as readonly string[]).includes(path)
}

export function isManualBackground(path: string | null | undefined): boolean {
  return !!path && !isVideoPath(path) && !isSystemBackground(path)
}

export function preferredBackgroundForScheme(isDark: boolean): string {
  return isDark ? DEFAULT_BACKGROUND_DARK : DEFAULT_BACKGROUND_LIGHT
}

export function resolveThemeBackground(options: {
  isDark: boolean
  currentImage: string | null | undefined
  backgroundLight?: string | null
  backgroundDark?: string | null
}): string | null {
  const { isDark, currentImage, backgroundLight, backgroundDark } = options
  if (backgroundLight || backgroundDark) {
    return isDark
      ? (backgroundDark || backgroundLight || null)
      : (backgroundLight || backgroundDark || null)
  }
  if (isManualBackground(currentImage)) return currentImage ?? null
  return preferredBackgroundForScheme(isDark)
}

export function applyBackgroundToSlots(target: BackgroundThemeTarget, path: string | null | undefined): void {
  const normalized = normalizeWallpaperPath(path)
  if (isVideoPath(normalized)) {
    target.customBackgroundVideo = normalized
    target.customBackgroundImage = null
  } else {
    target.customBackgroundImage = normalized || null
    target.customBackgroundVideo = null
  }
}

export function sanitizeBackgroundSlots(target: BackgroundThemeTarget): boolean {
  let dirty = false
  if (isVideoPath(target.customBackgroundImage)) {
    target.customBackgroundVideo = target.customBackgroundImage
    target.customBackgroundImage = null
    dirty = true
  }
  if (isVideoPath(target.customForegroundImage)) {
    target.customForegroundVideo = target.customForegroundImage
    target.customForegroundImage = null
    dirty = true
  }
  return dirty
}

export function isDarkScheme(win: ThemeWindowLike | undefined = typeof window === 'undefined' ? undefined : window): boolean {
  try {
    return !!win?.matchMedia?.('(prefers-color-scheme: dark)').matches
  } catch {
    return false
  }
}

export function installBackgroundTheme(
  target: BackgroundThemeTarget,
  win: ThemeWindowLike | undefined = typeof window === 'undefined' ? undefined : window,
  doc: ThemeDocumentLike | undefined = typeof document === 'undefined' ? undefined : document,
): BackgroundThemeController {
  let dark = isDarkScheme(win)
  let mediaQuery: MediaQueryListLike | null = null
  try {
    mediaQuery = win?.matchMedia?.('(prefers-color-scheme: dark)') ?? null
  } catch {
    mediaQuery = null
  }

  function syncThemeClass() {
    try {
      doc?.documentElement?.classList?.toggle?.('bd2-paper-theme', !dark)
    } catch {
      // Class name is only a visual hint.
    }
  }

  function refresh() {
    dark = mediaQuery?.matches ?? isDarkScheme(win)
    syncThemeClass()
    sanitizeBackgroundSlots(target)
    if (!target.backgroundLight && !target.backgroundDark && target.customBackgroundVideo) return
    const preferred = resolveThemeBackground({
      isDark: dark,
      currentImage: target.customBackgroundImage,
      backgroundLight: target.backgroundLight,
      backgroundDark: target.backgroundDark,
    })
    if (preferred && preferred !== target.customBackgroundImage) {
      applyBackgroundToSlots(target, preferred)
    } else if (!preferred && !target.customBackgroundVideo) {
      target.customBackgroundImage = null
    }
  }

  const onChange = () => refresh()
  try {
    if (mediaQuery?.addEventListener) mediaQuery.addEventListener('change', onChange)
    else if (mediaQuery?.addListener) mediaQuery.addListener(onChange)
  } catch {
    // Older hosts may not expose change subscriptions; initial application still works.
  }

  refresh()

  return {
    get isDark() {
      return dark
    },
    refresh,
    destroy() {
      try {
        if (mediaQuery?.removeEventListener) mediaQuery.removeEventListener('change', onChange)
        else if (mediaQuery?.removeListener) mediaQuery.removeListener(onChange)
      } catch {
        // Ignore host cleanup errors.
      }
    },
  }
}

export type WallpaperPanelGroup = 'stage' | 'sound' | 'panel'

export const WALLPAPER_GROUPS_KEY = 'bd2-wallpaper-groups'

export const WALLPAPER_GROUPS: WallpaperPanelGroup[] = ['stage', 'sound', 'panel']

const DEFAULT_GROUPS: Record<WallpaperPanelGroup, boolean> = {
  stage: false,
  sound: false,
  panel: false,
}

export function loadWallpaperGroups(
  storage: Pick<Storage, 'getItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): Record<WallpaperPanelGroup, boolean> {
  const result = { ...DEFAULT_GROUPS }
  if (!storage) return result
  try {
    const raw = storage.getItem(WALLPAPER_GROUPS_KEY)
    if (!raw) return result
    const parsed = JSON.parse(raw) as Record<string, unknown>
    for (const group of WALLPAPER_GROUPS) {
      if (typeof parsed[group] === 'boolean') result[group] = parsed[group]
    }
  } catch {
    // Keep collapsed defaults.
  }
  return result
}

export function saveWallpaperGroups(
  groups: Record<WallpaperPanelGroup, boolean>,
  storage: Pick<Storage, 'setItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): void {
  if (!storage) return
  try {
    storage.setItem(WALLPAPER_GROUPS_KEY, JSON.stringify({
      stage: groups.stage,
      sound: groups.sound,
      panel: groups.panel,
    }))
  } catch {
    // Storage can be unavailable in sandboxed hosts.
  }
}

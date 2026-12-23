import type { NameLanguage } from '@/utils/wallpaperPrefs'
import { ELEMENT_ORDER, type CharacterElement } from '@/data/elementIcons'

export const FAVORITES_KEY = 'bd2-wallpaper-favs'
export const FAVORITE_ONLY_KEY = 'bd2-wallpaper-favonly'
export const TIMER_KEY = 'bd2-wallpaper-timer'
export const TIMER_SECS_KEY = 'bd2-wallpaper-timer-secs'
export const PICKER_PAGE_SIZE = 6
export const TIMER_STEPS = [300, 900, 3600] as const

export type TimerSeconds = (typeof TIMER_STEPS)[number]

export const ELEMENT_LABELS: Record<NameLanguage, Record<CharacterElement, string>> = {
  zh: { fire: '火', water: '水', wind: '风', light: '光', dark: '暗', none: '无属性' },
  ja: { fire: '火', water: '水', wind: '風', light: '光', dark: '闇', none: '属性なし' },
  en: { fire: 'Fire', water: 'Water', wind: 'Wind', light: 'Light', dark: 'Dark', none: 'None' },
}

export type MessageKey =
  | 'timerOff' | 'timerWait' | 'timerCount' | 'durSec' | 'durMin' | 'durHour' | 'durMinSec'
  | 'favEmpty' | 'pageInfo' | 'pageShort' | 'lp' | 'rp' | 'emptyFav' | 'emptyList'
  | 'picked' | 'locateFail' | 'panelTitle' | 'closeLabel' | 'randomLabel' | 'secsAria'
  | 'favTab' | 'favAria' | 'groupStage' | 'groupSound' | 'groupPanel'
  | 'expandLabel' | 'collapseLabel' | 'langGroup' | 'elemGroup' | 'prevLabel' | 'nextLabel'
  | 'numLabel'

const I18N: Record<NameLanguage, Record<MessageKey, string>> = {
  zh: {
    timerOff: '⏱ 定时随机', timerWait: '⏱ 面板关闭后计时', timerCount: '⏱ {n} 秒后换',
    durSec: '{n} 秒', durMin: '{n} 分', durHour: '1 小时', durMinSec: '{m} 分 {s} 秒',
    favEmpty: '还没有收藏，给喜欢的角色点颗❤吧',
    pageInfo: '第 {a}/{b} 页 · 共 {n} 个', pageShort: '第 {a}/{b} 页', lp: '（', rp: '）',
    emptyFav: '收藏夹是空的', emptyList: '当前列表是空的',
    picked: '随机：', locateFail: '定位失败',
    panelTitle: '舞台设置', closeLabel: '关闭设置', randomLabel: '随机选一个角色',
    secsAria: '切换随机间隔（当前 {s}）', favTab: '收藏夹', favAria: '收藏 {name}',
    groupStage: '舞台', groupSound: '声音与帧率', groupPanel: '面板',
    expandLabel: '展开{group}', collapseLabel: '折叠{group}',
    langGroup: '角色名语言', elemGroup: '属性筛选',
    prevLabel: '上一页', nextLabel: '下一页', numLabel: '{label} 数值',
  },
  ja: {
    timerOff: '⏱ 定期ランダム', timerWait: '⏱ パネルを閉じたら開始', timerCount: '⏱ あと{n}秒で切替',
    durSec: '{n} 秒', durMin: '{n} 分', durHour: '1 時間', durMinSec: '{m} 分 {s} 秒',
    favEmpty: 'お気に入りはまだありません、好きなキャラに❤をつけてね',
    pageInfo: '{a}/{b} ページ · 計 {n} 件', pageShort: '{a}/{b} ページ', lp: '（', rp: '）',
    emptyFav: 'お気に入りが空です', emptyList: 'このリストは空です',
    picked: 'ランダム：', locateFail: '移動に失敗',
    panelTitle: 'ステージ設定', closeLabel: '設定を閉じる', randomLabel: 'ランダムに1人选ぶ',
    secsAria: 'ランダム間隔を切り替え（現在 {s}）', favTab: 'お気に入り', favAria: '{name}をお気に入り',
    groupStage: 'ステージ', groupSound: 'サウンドとフレームレート', groupPanel: 'パネル',
    expandLabel: '{group}を展開', collapseLabel: '{group}を折りたたむ',
    langGroup: 'キャラクター名の言語', elemGroup: '属性フィルター',
    prevLabel: '前のページ', nextLabel: '次のページ', numLabel: '{label} の値',
  },
  en: {
    timerOff: '⏱ Auto shuffle', timerWait: '⏱ Starts when panel closed', timerCount: '⏱ Next in {n}s',
    durSec: '{n}s', durMin: '{n}m', durHour: '1h', durMinSec: '{m}m {s}s',
    favEmpty: 'No favorites yet — tap ❤ on characters you like',
    pageInfo: 'Page {a}/{b} · {n} total', pageShort: 'Page {a}/{b}', lp: '(', rp: ')',
    emptyFav: 'Favorites list is empty', emptyList: 'This list is empty',
    picked: 'Shuffled: ', locateFail: "Couldn't locate",
    panelTitle: 'Stage Settings', closeLabel: 'Close settings', randomLabel: 'Pick a random character',
    secsAria: 'Change shuffle interval (now {s})', favTab: 'Favorites', favAria: 'Favorite {name}',
    groupStage: 'Stage', groupSound: 'Sound & frame rate', groupPanel: 'Panel',
    expandLabel: 'Expand {group}', collapseLabel: 'Collapse {group}',
    langGroup: 'Character name language', elemGroup: 'Element filter',
    prevLabel: 'Previous page', nextLabel: 'Next page', numLabel: '{label} value',
  },
}

export function translate(lang: NameLanguage, key: MessageKey, vars?: Record<string, string | number>): string {
  let text = I18N[lang]?.[key] ?? I18N.zh[key] ?? key
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.split(`{${name}}`).join(String(value))
    }
  }
  return text
}

export function elementLabel(lang: NameLanguage, element: CharacterElement): string {
  return ELEMENT_LABELS[lang]?.[element] ?? ELEMENT_LABELS.zh[element]
}

export function normalizeTimerSeconds(value: unknown): TimerSeconds {
  const n = Number(value)
  return (TIMER_STEPS as readonly number[]).includes(n) ? (n as TimerSeconds) : TIMER_STEPS[0]
}

export interface WallpaperPickerState {
  favorites: string[]
  favoriteOnly: boolean
  timerOn: boolean
  timerSecs: TimerSeconds
}

export function loadWallpaperPickerState(
  storage: Pick<Storage, 'getItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): WallpaperPickerState {
  const result: WallpaperPickerState = {
    favorites: [],
    favoriteOnly: false,
    timerOn: false,
    timerSecs: TIMER_STEPS[0],
  }
  if (!storage) return result
  try {
    const rawFavs = storage.getItem(FAVORITES_KEY)
    if (rawFavs) {
      const parsed = JSON.parse(rawFavs)
      if (Array.isArray(parsed)) {
        result.favorites = [...new Set(parsed.filter((id): id is string => typeof id === 'string' && id.length > 0))]
      }
    }
    result.favoriteOnly = storage.getItem(FAVORITE_ONLY_KEY) === '1'
    result.timerOn = storage.getItem(TIMER_KEY) === '1'
    result.timerSecs = normalizeTimerSeconds(storage.getItem(TIMER_SECS_KEY))
  } catch {
    // Invalid storage falls back to defaults.
  }
  return result
}

export function saveWallpaperPickerState(
  state: WallpaperPickerState,
  storage: Pick<Storage, 'setItem'> | undefined = typeof window === 'undefined' ? undefined : window.localStorage,
): void {
  if (!storage) return
  try {
    storage.setItem(FAVORITES_KEY, JSON.stringify([...new Set(state.favorites)]))
    storage.setItem(FAVORITE_ONLY_KEY, state.favoriteOnly ? '1' : '')
    storage.setItem(TIMER_KEY, state.timerOn ? '1' : '')
    storage.setItem(TIMER_SECS_KEY, String(state.timerSecs))
  } catch {
    // Storage can be unavailable in sandboxed hosts.
  }
}

export function filterCharacterIds(
  ids: string[],
  elementByCharacter: Record<string, string>,
  activeElement: CharacterElement | null,
): string[] {
  if (!activeElement) return [...ids]
  return ids.filter(id => elementByCharacter[id] === activeElement)
}

export function favoriteIdsInOrder(orderedIds: string[], favorites: Set<string>): string[] {
  return orderedIds.filter(id => favorites.has(id))
}

export function pageCount(totalItems: number, pageSize = PICKER_PAGE_SIZE): number {
  return Math.max(1, Math.ceil(totalItems / pageSize))
}

export function clampPage(page: number, totalItems: number, pageSize = PICKER_PAGE_SIZE): number {
  return Math.max(1, Math.min(pageCount(totalItems, pageSize), Number.isFinite(page) ? Math.floor(page) : 1))
}

export function pageSlice<T>(items: T[], page: number, pageSize = PICKER_PAGE_SIZE): T[] {
  const safePage = Math.max(1, Math.floor(page) || 1)
  return items.slice((safePage - 1) * pageSize, safePage * pageSize)
}

export function cleanDisplayName(name: string): string {
  let text = name.replace(/[❤️♡]/g, '').trim()
  for (const tag of ['（本地）', '（ローカル）', ' (local)']) {
    if (text.endsWith(tag)) text = text.slice(0, -tag.length).trim()
  }
  return text
}

export function shuffleItems<T>(items: T[], random: () => number = Math.random): T[] {
  const result = [...items]
  for (let i = result.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1))
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

export interface ShuffleBag<T> {
  bag: T[]
  key: string
  lastPick: T | undefined
}

export function createShuffleBag<T>(): ShuffleBag<T> {
  return { bag: [], key: '', lastPick: undefined }
}

export function drawFromShuffleBag<T>(
  state: ShuffleBag<T>,
  items: T[],
  random: () => number = Math.random,
): T | undefined {
  const key = items.join('|')
  if (key !== state.key) {
    state.key = key
    state.bag = shuffleItems(items, random)
    state.lastPick = undefined
  }
  if (state.bag.length === 0) {
    state.bag = shuffleItems(items, random)
    if (state.bag.length > 1 && state.bag[state.bag.length - 1] === state.lastPick) {
      const swapIndex = Math.floor(random() * (state.bag.length - 1))
      const last = state.bag.length - 1
      ;[state.bag[last], state.bag[swapIndex]] = [state.bag[swapIndex], state.bag[last]]
    }
  }
  state.lastPick = state.bag.pop()
  return state.lastPick
}

export function formatDurationLabel(lang: NameLanguage, seconds: TimerSeconds): string {
  if (seconds < 60) return translate(lang, 'durSec', { n: seconds })
  if (seconds % 60 === 0 && seconds < 3600) return translate(lang, 'durMin', { n: seconds / 60 })
  if (seconds === 3600) return translate(lang, 'durHour')
  return translate(lang, 'durMinSec', { m: Math.floor(seconds / 60), s: seconds % 60 })
}

export function nextTimerSeconds(current: TimerSeconds): TimerSeconds {
  const index = (TIMER_STEPS as readonly number[]).indexOf(current)
  return TIMER_STEPS[(index + 1) % TIMER_STEPS.length]
}

export const PICKER_ELEMENT_ORDER = ELEMENT_ORDER

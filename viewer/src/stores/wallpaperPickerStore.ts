import { defineStore } from 'pinia'
import { useCharacterStore } from '@/stores/characterStore'
import type { CharacterElement } from '@/data/elementIcons'
import {
  FAVORITE_ONLY_KEY,
  PICKER_PAGE_SIZE,
  TIMER_KEY,
  TIMER_SECS_KEY,
  createShuffleBag,
  drawFromShuffleBag,
  favoriteIdsInOrder,
  filterCharacterIds,
  formatDurationLabel,
  loadWallpaperPickerState,
  nextTimerSeconds,
  pageCount,
  saveWallpaperPickerState,
  translate,
  type TimerSeconds,
  type WallpaperPickerState,
} from '@/utils/wallpaperPicker'

export interface RandomJump {
  id: string
  page: number
}

let timerHandle: ReturnType<typeof setTimeout> | null = null
let timerUiHandle: ReturnType<typeof setInterval> | null = null
let toastHandle: ReturnType<typeof setTimeout> | null = null
let visibilityHandler: (() => void) | null = null
const shuffleBag = createShuffleBag<string>()

function initialPickerState() {
  const loaded = loadWallpaperPickerState()
  return {
    favorites: loaded.favorites,
    favoriteOnly: loaded.favoriteOnly,
    timerOn: loaded.timerOn,
    timerSecs: loaded.timerSecs,
    timerNextAt: 0,
    now: typeof Date === 'undefined' ? 0 : Date.now(),
    activeElement: null as CharacterElement | null,
    listPage: 1,
    favPage: 1,
    toast: '',
    lastJump: null as RandomJump | null,
  }
}

export const useWallpaperPickerStore = defineStore('wallpaperPickerStore', {
  state: initialPickerState,
  actions: {
    snapshot(): WallpaperPickerState {
      return {
        favorites: [...this.favorites],
        favoriteOnly: this.favoriteOnly,
        timerOn: this.timerOn,
        timerSecs: this.timerSecs,
      }
    },
    persist() {
      saveWallpaperPickerState(this.snapshot())
    },
    showToast(message: string) {
      this.toast = message
      if (toastHandle) clearTimeout(toastHandle)
      toastHandle = setTimeout(() => {
        this.toast = ''
        toastHandle = null
      }, 1800)
    },
    isFavorite(id: string) {
      return this.favorites.includes(id)
    },
    toggleFavorite(id: string) {
      const index = this.favorites.indexOf(id)
      if (index >= 0) this.favorites.splice(index, 1)
      else this.favorites.push(id)
      this.persist()
    },
    setActiveElement(element: CharacterElement) {
      if (this.activeElement === element) {
        this.activeElement = null
      } else {
        this.activeElement = element
        if (this.favoriteOnly) this.favoriteOnly = false
      }
      this.listPage = 1
      this.persist()
    },
    toggleFavoritesMode() {
      if (!this.favoriteOnly) {
        this.favoriteOnly = true
        this.activeElement = null
        this.favPage = 1
      } else {
        this.favoriteOnly = false
      }
      this.persist()
    },
    setListPage(page: number) {
      this.listPage = page
    },
    setFavPage(page: number) {
      this.favPage = page
    },
    setCharacter(id: string) {
      const characterStore = useCharacterStore()
      if (characterStore.selectedCharacterId !== id) {
        characterStore.selectedCharacterId = id
        characterStore.animationCategory = 'character'
        characterStore.selectedAnimation = 'idle'
        characterStore.selectedSkin = 'default'
      }
    },
    timerText(): string {
      const characterStore = useCharacterStore()
      let text = ''
      if (!this.timerOn) text = translate(characterStore.nameLang, 'timerOff')
      else if (characterStore.controlsPanelOpen) text = translate(characterStore.nameLang, 'timerWait')
      else {
        const remaining = Math.max(0, Math.ceil((this.timerNextAt - this.now) / 1000))
        text = translate(characterStore.nameLang, 'timerCount', { n: remaining })
      }
      return text.replace(/^⏱\s*/, '')
    },
    stopTimer() {
      if (timerHandle) {
        clearTimeout(timerHandle)
        timerHandle = null
      }
      if (timerUiHandle) {
        clearInterval(timerUiHandle)
        timerUiHandle = null
      }
      this.timerNextAt = 0
    },
    startTimer(remainingMs?: number) {
      this.stopTimer()
      if (!this.timerOn) return
      const delay = typeof remainingMs === 'number' && Number.isFinite(remainingMs)
        ? Math.max(0, remainingMs)
        : this.timerSecs * 1000
      this.now = Date.now()
      this.timerNextAt = this.now + delay
      timerHandle = setTimeout(() => this.timerFire(), delay)
      timerUiHandle = setInterval(() => {
        this.now = Date.now()
      }, 500)
    },
    resumeTimer() {
      if (!this.timerOn) return
      const remaining = this.timerNextAt > 0 ? this.timerNextAt - Date.now() : this.timerSecs * 1000
      this.startTimer(remaining)
    },
    timerFire() {
      timerHandle = null
      if (!this.timerOn) return
      const characterStore = useCharacterStore()
      if (characterStore.controlsPanelOpen) {
        this.timerNextAt = Date.now() + 1000
        timerHandle = setTimeout(() => this.timerFire(), 1000)
        return
      }
      void this.randomPick(true).then(() => {
        if (this.timerOn) this.startTimer()
      })
    },
    toggleTimer() {
      this.timerOn = !this.timerOn
      this.persist()
      if (this.timerOn) this.startTimer()
      else this.stopTimer()
    },
    cycleTimerSeconds() {
      this.timerSecs = nextTimerSeconds(this.timerSecs)
      if (!this.timerOn) this.timerOn = true
      this.persist()
      this.startTimer()
    },
    candidateIds(): string[] {
      const characterStore = useCharacterStore()
      const orderedIds = characterStore.characters.map(character => character.id)
      if (this.favoriteOnly) return favoriteIdsInOrder(orderedIds, new Set(this.favorites))
      const elements: Record<string, string> = {}
      for (const character of characterStore.characters) elements[character.id] = character.elem
      return filterCharacterIds(orderedIds, elements, this.activeElement)
    },
    async randomPick(quiet = false) {
      const characterStore = useCharacterStore()
      const ids = this.candidateIds()
      if (!ids.length) {
        this.showToast(translate(characterStore.nameLang, this.favoriteOnly ? 'emptyFav' : 'emptyList'))
        return
      }
      let id = drawFromShuffleBag(shuffleBag, ids) ?? ids[0]
      if (ids.length > 1 && id === characterStore.selectedCharacterId) {
        id = drawFromShuffleBag(shuffleBag, ids) ?? ids[0]
      }
      this.setCharacter(id)
      const pageNow = Math.floor(ids.indexOf(id) / PICKER_PAGE_SIZE) + 1
      const pageTotal = pageCount(ids.length)
      if (this.favoriteOnly) this.favPage = Math.min(Math.max(1, pageNow), pageTotal)
      else this.listPage = Math.min(Math.max(1, pageNow), pageTotal)
      this.lastJump = {
        id,
        page: this.favoriteOnly ? this.favPage : this.listPage,
      }
      this.persist()
      if (quiet) return
      const character = characterStore.characters.find(item => item.id === id)
      const name = character?.names?.[characterStore.nameLang] || character?.names?.en || id
      const page = this.favoriteOnly ? this.favPage : this.listPage
      const where = translate(characterStore.nameLang, 'lp')
        + translate(characterStore.nameLang, 'pageShort', { a: page, b: pageTotal })
        + translate(characterStore.nameLang, 'rp')
      this.showToast(translate(characterStore.nameLang, 'picked') + name + where)
    },
    installLifecycle() {
      if (visibilityHandler) window.removeEventListener('visibilitychange', visibilityHandler)
      visibilityHandler = () => {
        if (this.timerOn && !document.hidden) this.resumeTimer()
      }
      window.addEventListener('visibilitychange', visibilityHandler)
      const store = this
      ;(window as unknown as { __bd2fav?: unknown }).__bd2fav = {
        version: 35,
        build: 'jump-2',
        get lastJump() {
          return store.lastJump
        },
        favCount: () => store.favorites.length,
        timer: () => ({ on: store.timerOn, secs: store.timerSecs }),
      }
      if (this.timerOn) this.startTimer()
    },
    teardownLifecycle() {
      if (visibilityHandler) {
        window.removeEventListener('visibilitychange', visibilityHandler)
        visibilityHandler = null
      }
      this.stopTimer()
    },
  },
})

export function pickerStorageKeys() {
  return {
    favorites: 'bd2-wallpaper-favs',
    favoriteOnly: FAVORITE_ONLY_KEY,
    timer: TIMER_KEY,
    timerSecs: TIMER_SECS_KEY,
  }
}

export function timerDurationLabel(lang: Parameters<typeof formatDurationLabel>[0], secs: TimerSeconds) {
  return formatDurationLabel(lang, secs)
}

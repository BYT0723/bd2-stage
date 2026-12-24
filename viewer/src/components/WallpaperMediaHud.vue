<template>
  <div
    v-if="hasMediaApi"
    class="bd2-now-playing"
    :style="cardStyle"
    role="status"
    aria-live="polite"
  >
    <div class="bd2-now-playing-cover">
      <img
        class="bd2-now-playing-art"
        :src="coverSrc || undefined"
        alt=""
        :style="{ display: coverSrc ? 'block' : 'none' }"
      />
      <span class="bd2-now-playing-fallback" :style="{ display: coverSrc ? 'none' : '' }">♫</span>
    </div>
    <div class="bd2-now-playing-copy">
      <div class="bd2-now-playing-title">{{ title }}</div>
      <div class="bd2-now-playing-details">{{ details }}</div>
    </div>
    <WallpaperAudioSpectrum :palette="palette" :paper-theme="paperTheme" :visible="hudVisible && hasMedia" />
  </div>

  <div
    class="bd2-clock"
    role="timer"
    aria-label="Local clock"
    :style="{ display: hudVisible ? 'block' : 'none' }"
  >
    <div class="bd2-clock-rule" aria-hidden="true"></div>
    <div class="bd2-clock-time">{{ clock.time }}</div>
    <div class="bd2-clock-date">{{ clock.date }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { installOwnAudioGate } from '@/composables/useOwnAudioGate'
import WallpaperAudioSpectrum from '@/components/WallpaperAudioSpectrum.vue'
import {
  formatClock,
  isOwnMediaEvent,
  paletteCssVariables,
  paletteFromPixels,
  parseMediaEvent,
  safeThumbnail,
  type HudPalette,
} from '@/utils/mediaHud'

type MediaProperties = Record<string, unknown>
type ValueOrEvent = MediaProperties | Record<string, unknown> | undefined

type WallpaperMediaWindow = Window & {
  wallpaperRegisterMediaPropertiesListener?: (callback: (event: MediaProperties) => void) => void
  wallpaperRegisterMediaThumbnailListener?: (callback: (event: MediaProperties) => void) => void
  __bd2PaperTheme?: boolean
  __bd2HudPalette?: HudPalette | null
  __bd2HudPaletteFromPixels?: typeof paletteFromPixels
}

const store = useCharacterStore()
const hasMediaApi = ref(false)
const title = ref('')
const details = ref('')
const hasMedia = ref(false)
const coverSrc = ref('')
const palette = shallowRef<HudPalette | null>(null)
const paperTheme = ref(false)
const clockNow = ref(new Date())
const destroyed = ref(false)

let mediaPropertiesCallback: ((event: ValueOrEvent) => void) | null = null
let mediaThumbnailCallback: ((event: ValueOrEvent) => void) | null = null
let clockTimer: ReturnType<typeof setInterval> | null = null
let paletteToken = 0
let selfMedia = false
let mediaQuery: MediaQueryList | null = null

const hudVisible = computed(() => store.hudVisible)
const clock = computed(() => formatClock(clockNow.value))
const cardStyle = computed(() => ({
  display: hudVisible.value && hasMedia.value ? 'grid' : 'none',
  ...paletteCssVariables(palette.value),
}))

function clearCover() {
  paletteToken++
  palette.value = null
  coverSrc.value = ''
}

function computePaperTheme(): boolean {
  const hasLive = !!(store.backgroundLight || store.backgroundDark || (window as unknown as { __bd2BgLive?: boolean }).__bd2BgLive)
  const hint = `${store.customBackgroundImage || ''} ${store.customBackgroundVideo || ''}`
  if (hasLive && hint) return /parchment/i.test(hint)
  try {
    return typeof window.matchMedia === 'function'
      && window.matchMedia('(prefers-color-scheme: light)').matches
  } catch {
    return false
  }
}

function syncPaperTheme() {
  const paper = computePaperTheme()
  paperTheme.value = paper
  ;(window as unknown as WallpaperMediaWindow).__bd2PaperTheme = paper
  try {
    const root = document.documentElement
    root.classList.toggle('bd2-paper-theme', paper)
    root.classList.toggle('bd2-ink-theme', !paper)
  } catch {
    // Class names are only visual hints.
  }
}

function applyCoverPalette(src: string) {
  const token = ++paletteToken
  palette.value = null
  if (!src || typeof document === 'undefined') return
  try {
    const img = document.createElement('img')
    img.onload = () => {
      if (token !== paletteToken) return
      try {
        const canvas = document.createElement('canvas')
        canvas.width = 24
        canvas.height = 24
        const ctx = canvas.getContext('2d', { willReadFrequently: true })
        if (!ctx) return
        ctx.drawImage(img, 0, 0, 24, 24)
        const next = paletteFromPixels(ctx.getImageData(0, 0, 24, 24).data, 24, 24)
        if (token === paletteToken && next) palette.value = next
      } catch {
        if (token === paletteToken) palette.value = null
      }
    }
    img.onerror = () => {
      if (token === paletteToken) palette.value = null
    }
    img.src = src
  } catch {
    if (token === paletteToken) palette.value = null
  }
}

function onProperties(event: ValueOrEvent) {
  if (destroyed.value || !event || typeof event !== 'object') return
  const record = event as MediaProperties
  if (isOwnMediaEvent(record, {
    ownAudioActive: !!(window as unknown as { __bd2OwnAudioActive?: boolean }).__bd2OwnAudioActive,
    documentTitle: document.title,
  })) {
    selfMedia = true
    return
  }
  selfMedia = false
  const parsed = parseMediaEvent(record)
  hasMedia.value = parsed.hasMedia
  if (!parsed.hasMedia) {
    title.value = ''
    details.value = ''
    clearCover()
    syncPaperTheme()
    return
  }
  title.value = parsed.title
  details.value = parsed.details
  syncPaperTheme()
}

function onThumbnail(event: ValueOrEvent) {
  if (destroyed.value || !event || typeof event !== 'object' || selfMedia) return
  const record = event as MediaProperties
  const src = safeThumbnail(record.thumbnail)
  if (!src) {
    clearCover()
    return
  }
  coverSrc.value = src
  applyCoverPalette(src)
}

function onThemeMediaChange() {
  syncPaperTheme()
}

watch(palette, value => {
  ;(window as unknown as WallpaperMediaWindow).__bd2HudPalette = value
})

watch(
  () => [store.backgroundLight, store.backgroundDark, store.customBackgroundImage, store.customBackgroundVideo] as const,
  () => syncPaperTheme(),
)

onMounted(() => {
  const win = window as unknown as WallpaperMediaWindow
  installOwnAudioGate()
  win.__bd2HudPaletteFromPixels = paletteFromPixels
  syncPaperTheme()
  try {
    mediaQuery = window.matchMedia?.('(prefers-color-scheme: light)') ?? null
    if (mediaQuery?.addEventListener) mediaQuery.addEventListener('change', onThemeMediaChange)
    else mediaQuery?.addListener?.(onThemeMediaChange)
  } catch {
    mediaQuery = null
  }

  const propertiesApi = win.wallpaperRegisterMediaPropertiesListener
  const thumbnailApi = win.wallpaperRegisterMediaThumbnailListener
  hasMediaApi.value = typeof propertiesApi === 'function'
  if (typeof propertiesApi === 'function') {
    mediaPropertiesCallback = onProperties
    try {
      propertiesApi(mediaPropertiesCallback)
    } catch {
      // Missing host API must not break the wallpaper.
    }
  }
  if (typeof thumbnailApi === 'function') {
    mediaThumbnailCallback = onThumbnail
    try {
      thumbnailApi(mediaThumbnailCallback)
    } catch {
      // Missing thumbnail API is optional.
    }
  }

  clockNow.value = new Date()
  clockTimer = setInterval(() => {
    clockNow.value = new Date()
  }, 1000)
})

onBeforeUnmount(() => {
  destroyed.value = true
  mediaPropertiesCallback = null
  mediaThumbnailCallback = null
  if (clockTimer) {
    clearInterval(clockTimer)
    clockTimer = null
  }
  try {
    if (mediaQuery?.removeEventListener) mediaQuery.removeEventListener('change', onThemeMediaChange)
    else mediaQuery?.removeListener?.(onThemeMediaChange)
  } catch {
    // Ignore host cleanup errors.
  }
})
</script>

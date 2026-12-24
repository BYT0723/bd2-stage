<template>
  <div
    ref="host"
    class="bd2-audio-spectrum-slot"
    :style="{ display: active && props.visible ? 'block' : 'none' }"
    aria-hidden="true"
  >
    <canvas ref="canvas" class="bd2-audio-spectrum" aria-hidden="true"></canvas>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { isOwnAudioActive } from '@/composables/useOwnAudioGate'
import type { HudPalette } from '@/utils/mediaHud'
import {
  SPECTRUM_BAND_COUNT,
  SPECTRUM_DECAY,
  SPECTRUM_DEFAULT_HEIGHT,
  SPECTRUM_MAX_WIDTH,
  isValidAudioSamples,
  spectrumColors,
  updateSpectrumLevels,
} from '@/utils/audioSpectrum'

const props = defineProps<{ palette?: HudPalette | null; paperTheme?: boolean; visible?: boolean }>()

const BAND_COUNT = SPECTRUM_BAND_COUNT
const MAX_WIDTH = SPECTRUM_MAX_WIDTH
const DEFAULT_HEIGHT = SPECTRUM_DEFAULT_HEIGHT

const host = ref<HTMLDivElement | null>(null)
const canvas = ref<HTMLCanvasElement | null>(null)
const active = ref(false)
const levels = new Array<number>(BAND_COUNT).fill(0)

let ctx: CanvasRenderingContext2D | null = null
let width = 0
let height = DEFAULT_HEIGHT
let pixelRatio = 1
let destroyed = false
let registered = false
let resizeObserver: ResizeObserver | null = null

function isLight(): boolean {
  if (typeof props.paperTheme === 'boolean') return props.paperTheme
  if (typeof window !== 'undefined' && typeof (window as unknown as { __bd2PaperTheme?: boolean }).__bd2PaperTheme === 'boolean') {
    return !!(window as unknown as { __bd2PaperTheme?: boolean }).__bd2PaperTheme
  }
  try {
    return typeof window !== 'undefined'
      && typeof window.matchMedia === 'function'
      && window.matchMedia('(prefers-color-scheme: light)').matches
  } catch {
    return false
  }
}

function drawBars(boxHeight?: number) {
  if (!props.visible) return
  const el = canvas.value
  if (!ctx || !el || !width) return
  const h = boxHeight || el.height / pixelRatio || DEFAULT_HEIGHT
  const baseline = h * 0.9
  const left = width * 0.035
  const span = width - left * 2
  const step = span / BAND_COUNT
  const barWidth = Math.max(2, step * 0.48)
  const light = isLight()
  const { bars, line, glow } = spectrumColors(light, props.palette?.spectrum ?? null)

  ctx.clearRect(0, 0, width, h)
  ctx.beginPath()
  ctx.moveTo(left, baseline + 1)
  ctx.lineTo(width - left, baseline + 1)
  ctx.strokeStyle = line
  ctx.lineWidth = 1
  ctx.stroke()
  const fillBars = (alpha: number, color: string, pad: number) => {
    ctx!.globalAlpha = alpha
    ctx!.fillStyle = color
    const width = barWidth + pad * 2
    if (typeof ctx!.roundRect === 'function') {
      ctx!.beginPath()
      for (let i = 0; i < BAND_COUNT; i++) {
        const barHeight = 2 + levels[i] * h * 0.78
        const x = left + i * step + (step - barWidth) / 2 - pad
        ctx!.roundRect(x, baseline - barHeight - pad, width, barHeight + pad, width / 2)
      }
      ctx!.fill()
    } else {
      for (let i = 0; i < BAND_COUNT; i++) {
        const barHeight = 2 + levels[i] * h * 0.78
        const x = left + i * step + (step - barWidth) / 2 - pad
        ctx!.fillRect(x, baseline - barHeight - pad, width, barHeight + pad)
      }
    }
  }
  // Two flat passes replace per-bar canvas shadows: a soft halo, then crisp bars.
  fillBars(0.22, glow, 2)
  fillBars(1, bars, 0)
  ctx.globalAlpha = 1
}

function resize() {
  const slot = host.value
  const el = canvas.value
  if (!slot || !el) return
  if (!ctx) ctx = el.getContext('2d')
  if (!ctx) return
  const rect = slot.getBoundingClientRect?.()
  const fallbackWidth = Math.max(1, Math.min(MAX_WIDTH, (Number(window.innerWidth) || MAX_WIDTH) - 36))
  width = Math.max(1, Math.min(MAX_WIDTH, rect?.width || slot.clientWidth || fallbackWidth))
  height = Math.max(1, rect?.height || slot.clientHeight || DEFAULT_HEIGHT)
  pixelRatio = Math.min(Number(window.devicePixelRatio) || 1, 1.25, MAX_WIDTH / width)
  pixelRatio = Math.max(0.5, pixelRatio)
  const backingWidth = Math.round(width * pixelRatio)
  const backingHeight = Math.round(height * pixelRatio)
  if (el.width !== backingWidth || el.height !== backingHeight) {
    el.width = backingWidth
    el.height = backingHeight
    ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0)
  }
  drawBars(height)
}

function onAudio(samples: unknown) {
  if (destroyed || !props.visible || !isValidAudioSamples(samples)) return
  active.value = true
  updateSpectrumLevels(levels, samples, isOwnAudioActive(), SPECTRUM_DECAY)
  drawBars()
}

function onResize() {
  resize()
}

function registerAudio() {
  if (registered || destroyed || typeof window === 'undefined') return
  const registration = window as unknown as {
    wallpaperRegisterAudioListener?: (callback: (samples: unknown) => void) => void
  }
  if (typeof registration.wallpaperRegisterAudioListener !== 'function') return
  registered = true
  resize()
  if (typeof ResizeObserver !== 'undefined' && host.value) {
    resizeObserver = new ResizeObserver(() => resize())
    resizeObserver.observe(host.value)
  }
  window.addEventListener('resize', onResize)
  try {
    registration.wallpaperRegisterAudioListener(onAudio)
  } catch {
    // Missing audio host must not break the wallpaper.
  }
}

watch(() => props.palette, () => drawBars(), { deep: true })
watch(() => props.paperTheme, () => drawBars())
watch(() => props.visible, visible => {
  if (visible) registerAudio()
  else active.value = false
})

onMounted(() => {
  if (props.visible) registerAudio()
})

onBeforeUnmount(() => {
  destroyed = true
  window.removeEventListener('resize', onResize)
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<style scoped>
.bd2-audio-spectrum {
  position: relative;
  display: block;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
</style>

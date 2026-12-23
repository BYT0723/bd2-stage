<template>
  <canvas
    v-if="!reducedMotion"
    ref="canvasRef"
    class="bd2-stage-reflection"
    aria-hidden="true"
    :style="canvasStyle"
  ></canvas>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { useReducedMotion } from '@/composables/useReducedMotion'
import {
  REFLECTION_MAX_WIDTH,
  REFLECTION_RETRIES,
  REFLECTION_RETRY_DELAY,
  REFLECTION_STRIP,
  REFLECTION_DELAY,
  REFLECTION_FPS_TOLERANCE,
  findFootRowFromAlpha,
  reflectionLiveCadence,
  reflectionSampleSize,
} from '@/utils/wallpaperReflection'

const store = useCharacterStore()
const reducedMotion = useReducedMotion()
const canvasRef = ref<HTMLCanvasElement | null>(null)
const visible = ref(true)
const canvasStyle = reactive<Record<string, string>>({
  left: '0px',
  top: '0px',
  width: '0px',
  height: '0px',
  display: 'block',
})

let sample: HTMLCanvasElement | null = null
let sampleContext: CanvasRenderingContext2D | null = null
let reflectionTimer: ReturnType<typeof setTimeout> | null = null
let reflectionAttempts = 0
let reflectionFailed = false
let lastSource: HTMLCanvasElement | null = null
let liveSource: HTMLCanvasElement | null = null
let liveFootNorm = 0
let liveStripNorm = 0
let liveRafId: number | null = null
let lastLiveAt = 0
let observer: MutationObserver | null = null
let reflectionInterval = 1000 / (store.reflectionFps || 30)
let destroyed = false

function wrapper(): HTMLElement | null {
  return canvasRef.value?.parentElement ?? null
}

function findSource(): HTMLCanvasElement | null {
  const host = wrapper()
  if (!host) return null
  const canvas = host.querySelector<HTMLCanvasElement>('canvas.spine-player-canvas')
  return canvas && canvas.width > 0 && canvas.height > 0 ? canvas : null
}

function clearTimer() {
  if (reflectionTimer !== null) {
    clearTimeout(reflectionTimer)
    reflectionTimer = null
  }
}

function stopLive() {
  if (liveRafId !== null && typeof cancelAnimationFrame === 'function') {
    cancelAnimationFrame(liveRafId)
  }
  liveRafId = null
}

function hideReflection() {
  visible.value = false
  canvasStyle.display = 'none'
  liveSource = null
  stopLive()
}

function showReflection() {
  visible.value = true
  canvasStyle.display = 'block'
}

function releaseSample() {
  if (sample) {
    sample.width = 0
    sample.height = 0
  }
  sample = null
  sampleContext = null
}

function ensureSample(width: number, height: number): boolean {
  if (!sample) {
    sample = document.createElement('canvas')
    sampleContext = sample.getContext('2d', { willReadFrequently: true })
    if (!sampleContext) {
      sample = null
      return false
    }
  }
  if (sample.width !== width || sample.height !== height) {
    sample.width = width
    sample.height = height
  }
  return true
}

function findFootRow(context: CanvasRenderingContext2D, width: number, height: number): number {
  try {
    const data = context.getImageData(0, 0, width, height).data
    return findFootRowFromAlpha(data, width, height)
  } catch {
    return Math.max(1, Math.min(height, Math.round(height * 0.945)))
  }
}

function failReflection() {
  liveSource = null
  stopLive()
  if (reflectionAttempts < REFLECTION_RETRIES) {
    retryReflection()
    return
  }
  reflectionFailed = true
  hideReflection()
}

function drawLiveReflection() {
  const canvas = canvasRef.value
  const source = liveSource
  if (!source || !canvas || !canvas.width || !canvas.height) return
  if (findSource() !== source) return
  const context = canvas.getContext('2d')
  if (!context) {
    failReflection()
    return
  }
  const sourceHeight = source.height
  const foot = liveFootNorm * sourceHeight
  const strip = liveStripNorm * sourceHeight
  const sourceY = Math.max(0, foot - strip)
  const sourceH = Math.min(sourceHeight - sourceY, strip)
  if (sourceH <= 0) return
  try {
    context.clearRect(0, 0, canvas.width, canvas.height)
    context.drawImage(
      source,
      0, sourceY, source.width, sourceH,
      0, 0, canvas.width, canvas.height,
    )
  } catch {
    failReflection()
  }
}

function liveAllowed() {
  return !destroyed && !reducedMotion.value && visible.value && !!liveSource && !reflectionFailed
}

function liveTick(t: number) {
  liveRafId = null
  if (!liveAllowed()) return
  if (!document.visibilityState || document.visibilityState !== 'hidden') {
    if (!lastLiveAt || t - lastLiveAt > 1000) lastLiveAt = t
    const cadence = reflectionLiveCadence({
      elapsed: t - lastLiveAt,
      interval: reflectionInterval,
      tolerance: REFLECTION_FPS_TOLERANCE,
    })
    if (cadence.due) {
      lastLiveAt += cadence.advance
      drawLiveReflection()
    }
  }
  if (liveAllowed()) startLive()
}

function startLive() {
  if (liveRafId !== null || !liveAllowed() || document.visibilityState === 'hidden' || typeof requestAnimationFrame !== 'function') return
  liveRafId = requestAnimationFrame(liveTick)
}

function onVisibilityChange() {
  if (destroyed) return
  if (document.visibilityState === 'hidden') {
    stopLive()
  } else {
    lastLiveAt = 0
    startLive()
  }
}

function retryReflection() {
  liveSource = null
  stopLive()
  if (reflectionAttempts >= REFLECTION_RETRIES) {
    reflectionFailed = true
    hideReflection()
    return
  }
  reflectionAttempts++
  clearTimer()
  reflectionTimer = setTimeout(captureReflection, REFLECTION_RETRY_DELAY)
}

function captureReflection() {
  reflectionTimer = null
  const canvas = canvasRef.value
  if (destroyed || reducedMotion.value || reflectionFailed || !canvas || !wrapper()) return
  const source = findSource()
  if (!source || !source.width || !source.height) {
    retryReflection()
    return
  }
  const host = wrapper()!
  const size = reflectionSampleSize(source.width, source.height)
  const sampleWidth = size.width
  const sampleHeight = size.height
  if (!ensureSample(sampleWidth, sampleHeight) || !sampleContext) {
    failReflection()
    return
  }
  const wrapperRect = host.getBoundingClientRect?.()
  const displayWidth = Math.max(1, source.offsetWidth
    || host.offsetWidth
    || wrapperRect?.width
    || sampleWidth)
  const displayHeight = Math.max(1, source.offsetHeight
    || host.offsetHeight
    || wrapperRect?.height
    || sampleHeight)
  const sourceLeft = source.offsetLeft || 0
  const sourceTop = source.offsetTop || 0
  try {
    sampleContext.clearRect(0, 0, sampleWidth, sampleHeight)
    sampleContext.drawImage(source, 0, 0, sampleWidth, sampleHeight)
  } catch {
    failReflection()
    return
  }
  const foot = findFootRow(sampleContext, sampleWidth, sampleHeight)
  if (!foot) {
    retryReflection()
    return
  }
  const stripHeight = Math.max(1, Math.min(foot, Math.round(sampleHeight * REFLECTION_STRIP)))
  if (canvas.width !== sampleWidth || canvas.height !== stripHeight) {
    canvas.width = sampleWidth
    canvas.height = stripHeight
  }
  const context = canvas.getContext('2d')
  if (!context) {
    failReflection()
    return
  }
  try {
    context.clearRect(0, 0, sampleWidth, stripHeight)
    context.drawImage(
      sample!,
      0, foot - stripHeight, sampleWidth, stripHeight,
      0, 0, sampleWidth, stripHeight,
    )
  } catch {
    failReflection()
    return
  }
  const footNorm = foot / sampleHeight
  const stripNorm = stripHeight / sampleHeight
  showReflection()
  canvasStyle.left = `${sourceLeft}px`
  canvasStyle.width = `${displayWidth}px`
  canvasStyle.height = `${displayHeight * stripNorm}px`
  canvasStyle.top = `${sourceTop + displayHeight * (footNorm - stripNorm)}px`
  liveSource = source
  liveFootNorm = footNorm
  liveStripNorm = stripNorm
  reflectionAttempts = 0
  startLive()
}

function scheduleReflection() {
  if (destroyed || reducedMotion.value || !canvasRef.value || !wrapper()) return
  const source = findSource()
  if (!source) {
    liveSource = null
    stopLive()
    return
  }
  liveSource = null
  stopLive()
  clearTimer()
  reflectionAttempts = 0
  reflectionFailed = false
  reflectionTimer = setTimeout(captureReflection, REFLECTION_DELAY)
}

function checkSource() {
  if (destroyed || reducedMotion.value) return
  if (!canvasRef.value || !wrapper()) return
  const source = findSource()
  if (source && source !== lastSource) {
    lastSource = source
    scheduleReflection()
  }
}

function applyReflectionFps() {
  const fps = store.reflectionFps === 15 || store.reflectionFps === 30 || store.reflectionFps === 60
    ? store.reflectionFps
    : 30
  reflectionInterval = 1000 / fps
  lastLiveAt = 0
}

function handleResize() {
  scheduleReflection()
}

watch(reducedMotion, reduced => {
  if (reduced) {
    clearTimer()
    stopLive()
    liveSource = null
    lastSource = null
  } else {
    lastSource = null
    void nextTick(() => {
      if (typeof MutationObserver !== 'undefined' && wrapper()) {
        observer?.disconnect()
        observer = new MutationObserver(checkSource)
        observer.observe(wrapper()!, { childList: true, subtree: true })
      }
      checkSource()
    })
  }
})

watch(() => store.reflectionFps, applyReflectionFps)
watch(
  () => [store.selectedCharacterId, store.stageEntryToken] as const,
  () => {
    lastSource = null
    liveSource = null
    stopLive()
    scheduleReflection()
  },
)

onMounted(() => {
  if (reducedMotion.value) return
  applyReflectionFps()
  lastSource = null
  checkSource()
  if (typeof MutationObserver !== 'undefined' && wrapper()) {
    observer = new MutationObserver(checkSource)
    observer.observe(wrapper()!, { childList: true, subtree: true })
  }
  window.addEventListener('resize', handleResize)
  document.addEventListener('visibilitychange', onVisibilityChange)
})

onBeforeUnmount(() => {
  destroyed = true
  clearTimer()
  stopLive()
  releaseSample()
  observer?.disconnect()
  observer = null
  window.removeEventListener('resize', handleResize)
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

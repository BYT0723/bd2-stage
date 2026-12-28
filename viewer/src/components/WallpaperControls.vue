<template>
  <div class="wc-root" :style="rootStyle">
    <div
      ref="ballRef"
      class="wc-btn"
      :class="{ 'wc-btn--open': store.controlsPanelOpen, 'wc-btn--dragging': dragging }"
      :style="ballStyle"
      role="button"
      tabindex="0"
      :aria-label="store.controlsPanelOpen ? t('closeLabel') : t('panelTitle')"
      :aria-expanded="store.controlsPanelOpen"
      @pointerdown="onBallPointerDown"
      @pointermove="onBallPointerMove"
      @pointerup="onBallPointerUp"
      @pointercancel="onBallPointerCancel"
      @mouseenter="hovered = true"
      @mouseleave="hovered = false"
      @keydown.enter.prevent="togglePanel"
      @keydown.space.prevent="togglePanel"
    >
      <span class="wc-btn__ring"><span class="wc-btn__dot"></span></span>
    </div>

    <div
      v-if="store.controlsPanelOpen"
      ref="panelRef"
      class="wc-panel"
      :class="{ 'wc-panel--enter': panelReady }"
      :style="panelStyle"
      role="dialog"
      aria-modal="false"
      :aria-label="t('panelTitle')"
    >
      <button class="wc-pageslab" type="button" aria-label="滚动到顶部" @click="scrollPanelTo(-1)">
        <span class="wc-tri wc-tri--up"></span>
      </button>
      <div class="wc-panel__header">
        <span>{{ t('panelTitle') }}</span>
        <div class="wc-panel__tools">
          <button class="wc-panel__close" type="button" :aria-label="t('closeLabel')" @click="store.controlsPanelOpen = false">×</button>
        </div>
      </div>

      <WallpaperCharacterPicker />

      <button
        type="button"
        class="bd2-group-toggle"
        data-bd2-group-toggle="stage"
        :aria-controls="groupControls.stage"
        :aria-expanded="groups.stage"
        :aria-label="groupAriaLabel('stage')"
        @click="toggleGroup('stage')"
      >
        <span class="bd2-group-toggle__label">{{ groupLabel('stage') }}</span>
        <span class="bd2-toggle-chevron" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" /></svg>
        </span>
      </button>
      <div
        id="bd2-group-stage-0"
        class="wc-row wc-row--slider bd2-group-start"
        data-bd2-group="stage"
        data-bd2-group-member="stage"
        role="group"
        :aria-label="groupLabel('stage')"
      >
        <div class="wc-row__label">
          <span>角色缩放</span>
          <span class="wc-numwrap">
            <input
              class="wc-num"
              type="text"
              inputmode="decimal"
              :value="formatFractionPercent(store.roleScale)"
              aria-label="角色缩放 数值"
              @change="onRoleScaleText"
            />
            <span class="wc-num__unit">%</span>
          </span>
        </div>
        <input
          type="range"
          min="0.5"
          max="2"
          step="0.05"
          :value="store.roleScale"
          aria-label="角色缩放"
          @input="store.roleScale = clampNumber(Number(($event.target as HTMLInputElement).value), 0.5, 2)"
        />
      </div>
      <div id="bd2-group-stage-1" class="wc-row wc-row--slider" data-bd2-group-member="stage">
        <div class="wc-row__label">
          <span>水平位置</span>
          <span class="wc-numwrap">
            <input
              class="wc-num"
              type="text"
              inputmode="decimal"
              :value="formatOffsetPercent(store.roleOffsetX)"
              aria-label="水平位置 数值"
              @change="onOffsetText('roleOffsetX', $event)"
            />
            <span class="wc-num__unit">%</span>
          </span>
        </div>
        <input
          type="range"
          min="-50"
          max="50"
          step="1"
          :value="store.roleOffsetX"
          aria-label="水平位置"
          @input="store.roleOffsetX = parseOffsetPercent(($event.target as HTMLInputElement).value) ?? 0"
        />
      </div>
      <div id="bd2-group-stage-2" class="wc-row wc-row--slider" data-bd2-group-member="stage">
        <div class="wc-row__label">
          <span>垂直位置</span>
          <span class="wc-numwrap">
            <input
              class="wc-num"
              type="text"
              inputmode="decimal"
              :value="formatOffsetPercent(store.roleOffsetY)"
              aria-label="垂直位置 数值"
              @change="onOffsetText('roleOffsetY', $event)"
            />
            <span class="wc-num__unit">%</span>
          </span>
        </div>
        <input
          type="range"
          min="-50"
          max="50"
          step="1"
          :value="store.roleOffsetY"
          aria-label="垂直位置"
          @input="store.roleOffsetY = parseOffsetPercent(($event.target as HTMLInputElement).value) ?? 0"
        />
      </div>
      <div id="bd2-group-stage-3" class="wc-row wc-row--seg" data-bd2-group-member="stage">
        <div class="wc-row__label"><span>舞台主题 (Stage Theme)</span></div>
        <div class="wc-seg bd2-stage-theme-seg" role="group" aria-label="舞台主题">
          <button
            v-for="option in stageThemeOptions"
            :key="option.value"
            type="button"
            class="wc-seg__btn"
            :class="{ 'wc-seg__btn--active': store.stageTheme === option.value }"
            :data-stage-theme-option="option.value"
            :aria-pressed="store.stageTheme === option.value"
            :aria-label="option.label"
            @click="store.stageTheme = option.value"
          >{{ store.compactPanelEnabled ? option.compactLabel : option.label }}</button>
        </div>
      </div>

      <button
        type="button"
        class="bd2-group-toggle"
        data-bd2-group-toggle="sound"
        :aria-controls="groupControls.sound"
        :aria-expanded="groups.sound"
        :aria-label="groupAriaLabel('sound')"
        @click="toggleGroup('sound')"
      >
        <span class="bd2-group-toggle__label">{{ groupLabel('sound') }}</span>
        <span class="bd2-toggle-chevron" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" /></svg>
        </span>
      </button>
      <div
        id="bd2-group-sound-0"
        class="wc-row wc-row--slider bd2-group-start"
        data-bd2-group="sound"
        data-bd2-group-member="sound"
        role="group"
        :aria-label="groupLabel('sound')"
      >
        <div class="wc-row__label">
          <span>语音音量</span>
          <span class="wc-numwrap">
            <input
              class="wc-num"
              type="text"
              inputmode="decimal"
              :value="formatFractionPercent(store.volume)"
              aria-label="语音音量 数值"
              @change="onVolumeText"
            />
            <span class="wc-num__unit">%</span>
          </span>
        </div>
        <input
          type="range"
          min="0"
          max="1"
          step="0.05"
          :value="store.volume"
          aria-label="语音音量"
          @input="store.volume = clampNumber(Number(($event.target as HTMLInputElement).value), 0, 1)"
        />
      </div>
      <div id="bd2-group-sound-1" class="wc-row wc-row--seg" data-bd2-group-member="sound">
        <div class="wc-row__label"><span>语音 (Voice)</span></div>
        <div class="wc-seg bd2-voice-seg" role="group" aria-label="voice language">
          <button
            v-for="option in voiceOptions"
            :key="option.value"
            type="button"
            class="wc-seg__btn"
            :class="{ 'wc-seg__btn--active': settingsStore.audioLanguage === option.value }"
            :aria-pressed="settingsStore.audioLanguage === option.value"
            @click="settingsStore.setAudioLanguage(option.value)"
          >{{ option.label }}</button>
        </div>
      </div>
      <div id="bd2-group-sound-2" class="wc-row wc-row--seg bd2-fps-row" data-bd2-fps="active" data-bd2-group-member="sound">
        <div class="wc-row__label"><span>活动帧率 (FPS)</span></div>
        <div class="wc-seg bd2-fps-seg" role="group" aria-label="fps active">
          <button
            v-for="option in fpsOptions"
            :key="option.value"
            type="button"
            class="wc-seg__btn"
            :class="{ 'wc-seg__btn--active': store.fps === option.value }"
            :data-fps="option.value"
            :aria-pressed="store.fps === option.value"
            @click="store.fps = option.value"
          >{{ option.label }}</button>
        </div>
      </div>
      <div id="bd2-group-sound-3" class="wc-row wc-row--seg bd2-fps-row" data-bd2-fps="idle" data-bd2-group-member="sound">
        <div class="wc-row__label"><span>静止帧率 (Idle FPS)</span></div>
        <div class="wc-seg bd2-fps-seg" role="group" aria-label="fps idle">
          <button
            v-for="option in fpsOptions"
            :key="option.value"
            type="button"
            class="wc-seg__btn"
            :class="{ 'wc-seg__btn--active': store.fpsIdle === option.value }"
            :data-fps="option.value"
            :aria-pressed="store.fpsIdle === option.value"
            @click="store.fpsIdle = option.value"
          >{{ option.label }}</button>
        </div>
      </div>

      <button
        type="button"
        class="bd2-group-toggle"
        data-bd2-group-toggle="panel"
        :aria-controls="groupControls.panel"
        :aria-expanded="groups.panel"
        :aria-label="groupAriaLabel('panel')"
        @click="toggleGroup('panel')"
      >
        <span class="bd2-group-toggle__label">{{ groupLabel('panel') }}</span>
        <span class="bd2-toggle-chevron" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" /></svg>
        </span>
      </button>
      <div
        id="bd2-group-panel-0"
        class="wc-row wc-row--slider bd2-group-start"
        data-bd2-group="panel"
        data-bd2-group-member="panel"
        role="group"
        :aria-label="groupLabel('panel')"
      >
        <div class="wc-row__label">
          <span>面板不透明度</span>
          <span class="wc-numwrap">
            <input
              class="wc-num"
              type="text"
              inputmode="decimal"
              :value="formatFractionPercent(store.panelOpacity, 1)"
              aria-label="面板不透明度 数值"
              @change="onOpacityText($event)"
            />
            <span class="wc-num__unit">%</span>
          </span>
        </div>
        <input
          type="range"
          min="0.3"
          max="1"
          step="0.05"
          :value="store.panelOpacity"
          aria-label="面板不透明度"
          @input="store.panelOpacity = clampNumber(Number(($event.target as HTMLInputElement).value), 0.3, 1)"
        />
      </div>
      <div id="bd2-group-panel-1" class="wc-row wc-row--inline" data-bd2-group-member="panel">
        <span class="wc-row__title">PixiJS 舞台效果</span>
        <label class="wc-switch">
          <input v-model="store.pixiStageEnabled" type="checkbox" aria-label="PixiJS 舞台效果" />
          <span>{{ store.pixiStageEnabled ? '已开启' : '已关闭' }}</span>
        </label>
      </div>
      <div id="bd2-group-panel-2" class="wc-sep" data-bd2-group-member="panel"></div>
      <div id="bd2-group-panel-3" class="wc-foldrow" data-bd2-group-member="panel">
        <button type="button" class="wc-foldbtn" @click="store.logoVisible = !store.logoVisible">
          {{ store.logoVisible ? '隐藏 Logo' : '显示 Logo' }}
        </button>
      </div>
      <div id="bd2-group-panel-4" class="wc-sep" data-bd2-group-member="panel"></div>
      <div id="bd2-group-panel-5" class="wc-row wc-row--inline" data-bd2-group-member="panel">
        <span class="wc-row__title">悬浮按钮自动缩进</span>
        <label class="wc-switch">
          <input v-model="store.ballAutoHide" type="checkbox" />
          <span>{{ store.ballAutoHide ? '已开启' : '已关闭' }}</span>
        </label>
      </div>
      <button id="bd2-group-panel-6" class="wc-reset wc-reset--ghost" type="button" data-bd2-group-member="panel" @click="resetBallPosition">
        重置悬浮按钮位置
      </button>
      <button class="wc-pageslab wc-pageslab--bottom" type="button" aria-label="滚动到底部" @click="scrollPanelTo(1)">
        <span class="wc-tri wc-tri--down"></span>
      </button>
      <div id="bd2-group-panel-7" class="wc-footer" data-bd2-group-member="panel">
        <p>壁纸作者：本人</p>
        <p>感谢 GitHub 作者 <a href="https://github.com/Jelosus2/BD2-L2D-Viewer" target="_blank" rel="noopener noreferrer">Jelosus2/BD2-L2D-Viewer</a></p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { useSettingsStore, type AudioLanguage } from '@/stores/settingsStore'
import WallpaperCharacterPicker from '@/components/WallpaperCharacterPicker.vue'
import { hexToRgba } from '@/utils/wallpaperPrefs'
import type { StageThemePreference } from '@/utils/wallpaperStage'
import { loadWallpaperGroups, saveWallpaperGroups, type WallpaperPanelGroup } from '@/utils/wallpaperGroups'
import { translate, type MessageKey } from '@/utils/wallpaperPicker'
import {
  BALL_DOCK_VISIBLE_WIDTH,
  BALL_HOVER_WIDTH,
  BALL_SIZE,
  clampBallPosition as clampBallToViewport,
  clampOffsetPercent,
  defaultBallPosition,
  formatOffsetPercent,
  parseOffsetPercent,
  positionPanelNearBall,
} from '@/utils/wallpaperControls'

const store = useCharacterStore()
const settingsStore = useSettingsStore()

function t(key: MessageKey, vars?: Record<string, string | number>) {
  return translate(store.nameLang, key, vars)
}

const voiceOptions: Array<{ value: AudioLanguage; label: string }> = [
  { value: 'JP', label: '日本語' },
  { value: 'KR', label: '한국어' },
]
const fpsOptions: Array<{ value: 'refresh' | 30 | 60; label: string }> = [
  { value: 30, label: '30' },
  { value: 60, label: '60' },
  { value: 'refresh', label: '跟随' },
]
const stageThemeOptions: Array<{ value: StageThemePreference; label: string; compactLabel: string }> = [
  { value: 'auto', label: '跟随系统', compactLabel: '跟随' },
  { value: 'ink', label: '深色墨金', compactLabel: '墨金' },
  { value: 'paper', label: '浅色纸签', compactLabel: '纸签' },
]

const groups = reactive(loadWallpaperGroups())
const groupControls: Record<WallpaperPanelGroup, string> = {
  stage: 'bd2-group-stage-0 bd2-group-stage-1 bd2-group-stage-2 bd2-group-stage-3',
  sound: 'bd2-group-sound-0 bd2-group-sound-1 bd2-group-sound-2 bd2-group-sound-3',
  panel: 'bd2-group-panel-0 bd2-group-panel-1 bd2-group-panel-2 bd2-group-panel-3 bd2-group-panel-4 bd2-group-panel-5 bd2-group-panel-6 bd2-group-panel-7',
}
const groupKeys: Record<WallpaperPanelGroup, MessageKey> = {
  stage: 'groupStage',
  sound: 'groupSound',
  panel: 'groupPanel',
}

function groupLabel(group: WallpaperPanelGroup) {
  return t(groupKeys[group])
}

function toggleGroup(group: WallpaperPanelGroup) {
  groups[group] = !groups[group]
  saveWallpaperGroups(groups)
}

function groupAriaLabel(group: WallpaperPanelGroup) {
  return t(groups[group] ? 'collapseLabel' : 'expandLabel', { group: groupLabel(group) })
}

const rootStyle = computed(() => ({
  '--wc-accent': store.uiAccent,
  '--wc-btn-bg': store.uiButtonBg,
  '--wc-btn-dot': store.uiButtonDot,
  '--wc-panel-bg': hexToRgba(store.uiPanelBg, store.panelOpacity),
  '--wc-panel-text': store.uiPanelText,
}))

const innerWidth = ref(typeof window === 'undefined' ? 1440 : window.innerWidth)
const innerHeight = ref(typeof window === 'undefined' ? 900 : window.innerHeight)
const initialBall = defaultBallPosition(innerWidth.value, innerHeight.value, store.ballAutoHide)
const ballPos = reactive<{ x: number; y: number; side: 'left' | 'right' }>({
  x: initialBall.x,
  y: initialBall.y,
  side: initialBall.side,
})
const dragging = ref(false)
const hovered = ref(false)
const ballRef = ref<HTMLDivElement | null>(null)
const panelRef = ref<HTMLDivElement | null>(null)
const panelSize = reactive({ width: 0, height: 0 })
const panelReady = ref(false)
const panelPlaced = ref(false)
let panelObserver: ResizeObserver | null = null
let panelPlacedFrame: number | null = null
let dragPointerId: number | null = null
let dragStart = { pointerX: 0, pointerY: 0, x: 0, y: 0 }
let dragMoved = false

function clampBallPosition(x: number, y: number) {
  return clampBallToViewport(x, y, innerWidth.value, innerHeight.value, store.ballAutoHide)
}

function resetBallPosition() {
  const next = defaultBallPosition(innerWidth.value, innerHeight.value, store.ballAutoHide)
  ballPos.x = next.x
  ballPos.y = next.y
  ballPos.side = next.side
}

function dockDefaultPosition() {
  resetBallPosition()
}

const ballRect = computed(() => {
  let x = ballPos.x
  let y = ballPos.y
  if (store.ballAutoHide && !dragging.value) {
    const visible = hovered.value ? BALL_HOVER_WIDTH : BALL_DOCK_VISIBLE_WIDTH
    if (ballPos.side === 'right') x = innerWidth.value - visible
    else x = -(BALL_SIZE - visible)
  } else if (!dragging.value) {
    x = Math.min(Math.max(ballPos.x, 0), Math.max(0, innerWidth.value - BALL_SIZE))
    y = Math.min(Math.max(ballPos.y, 0), Math.max(0, innerHeight.value - BALL_SIZE))
  }
  return { x, y }
})

const ballStyle = computed(() => ({
  width: `${BALL_SIZE}px`,
  height: `${BALL_SIZE}px`,
  transform: `translate3d(${ballRect.value.x}px, ${ballRect.value.y}px, 0)`,
  transition: dragging.value ? 'none' : 'transform 0.18s ease, opacity 0.2s ease, box-shadow 0.2s ease',
}))

const panelStyle = computed(() => {
  const measured = panelSize.width > 0
  const width = measured
    ? panelSize.width
    : store.compactPanelEnabled
      ? Math.min(340, Math.max(300, innerWidth.value * 0.16), Math.max(0, innerWidth.value - 24))
      : Math.min(380, Math.max(304, innerWidth.value * 0.19), Math.max(0, innerWidth.value - 24))
  const height = measured ? panelSize.height : 0
  const panelOnRight = store.ballAutoHide && !dragging.value
    ? ballPos.side === 'left'
    : ballRect.value.x + BALL_SIZE / 2 < innerWidth.value / 2
  const pos = positionPanelNearBall(
    ballRect.value.x,
    ballRect.value.y,
    width,
    height,
    innerWidth.value,
    innerHeight.value,
    panelOnRight,
  )
  return {
    left: `${pos.left}px`,
    top: `${pos.top}px`,
    transformOrigin: panelOnRight ? 'left center' : 'right center',
    visibility: (panelReady.value ? 'visible' : 'hidden') as 'visible' | 'hidden',
    // Keep the measure-driven first placement instant; only follow later ball moves smoothly.
    transition: dragging.value || !panelPlaced.value ? 'none' : 'left 0.18s ease, top 0.18s ease',
  }
})

function cancelPanelPlacedFrame() {
  if (panelPlacedFrame === null) return
  cancelAnimationFrame(panelPlacedFrame)
  panelPlacedFrame = null
}

watch(() => store.controlsPanelOpen, (open) => {
  panelObserver?.disconnect()
  panelObserver = null
  cancelPanelPlacedFrame()
  panelReady.value = false
  panelPlaced.value = false
  panelSize.width = 0
  panelSize.height = 0
  if (!open) return
  const el = panelRef.value
  if (!el) return
  const measure = () => {
    panelSize.width = el.offsetWidth
    panelSize.height = el.offsetHeight
    panelReady.value = true
  }
  measure()
  panelPlacedFrame = requestAnimationFrame(() => {
    panelPlacedFrame = null
    panelPlaced.value = true
  })
  if (typeof ResizeObserver !== 'undefined') {
    panelObserver = new ResizeObserver(measure)
    panelObserver.observe(el)
  }
}, { flush: 'post' })

function togglePanel() {
  if (!dragMoved) store.controlsPanelOpen = !store.controlsPanelOpen
}

function onBallPointerDown(event: PointerEvent) {
  if (event.button !== 0) return
  // Docked ball renders at the edge; start the drag from where it is drawn, not the last release point.
  const rect = ballRect.value
  ballPos.x = rect.x
  ballPos.y = rect.y
  dragPointerId = event.pointerId
  dragMoved = false
  dragStart = { pointerX: event.clientX, pointerY: event.clientY, x: rect.x, y: rect.y }
  dragging.value = true
  hovered.value = true
  ;(event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId)
}

function onBallPointerMove(event: PointerEvent) {
  if (!dragging.value || event.pointerId !== dragPointerId) return
  const dx = event.clientX - dragStart.pointerX
  const dy = event.clientY - dragStart.pointerY
  if (!dragMoved && Math.hypot(dx, dy) < 4) return
  dragMoved = true
  const next = clampBallPosition(dragStart.x + dx, dragStart.y + dy)
  ballPos.x = next.x
  ballPos.y = next.y
}

function finishDrag(event: PointerEvent, cancel: boolean) {
  if (event.pointerId !== dragPointerId) return
  if (!cancel && dragMoved) {
    ballPos.side = ballPos.x + BALL_SIZE / 2 < innerWidth.value / 2 ? 'left' : 'right'
    if (!store.ballAutoHide) {
      const next = clampBallPosition(ballPos.x, ballPos.y)
      ballPos.x = next.x
      ballPos.y = next.y
    }
  }
  dragging.value = false
  dragPointerId = null
  const moved = dragMoved
  dragMoved = false
  if (!moved && !cancel) store.controlsPanelOpen = !store.controlsPanelOpen
}

function onBallPointerUp(event: PointerEvent) {
  finishDrag(event, false)
}

function onBallPointerCancel(event: PointerEvent) {
  finishDrag(event, true)
}

function formatFractionPercent(value: number, digits = 0) {
  const n = Math.round((Number(value) || 0) * 1000) / 10
  return Number.isInteger(n) ? String(n) : n.toFixed(digits || 1)
}

function parsePercentInput(input: string) {
  const value = Number.parseFloat(input.replace(/[^0-9.-]/g, ''))
  if (!Number.isFinite(value)) return null
  return value / 100
}

function clampNumber(value: number, min: number, max: number) {
  if (!Number.isFinite(value)) return min
  return Math.max(min, Math.min(max, value))
}

function onRoleScaleText(event: Event) {
  const input = event.target as HTMLInputElement
  const parsed = parsePercentInput(input.value)
  if (parsed === null) {
    input.value = formatFractionPercent(store.roleScale)
    return
  }
  store.roleScale = clampNumber(parsed, 0.5, 2)
  input.value = formatFractionPercent(store.roleScale)
}

function onVolumeText(event: Event) {
  const input = event.target as HTMLInputElement
  const parsed = parsePercentInput(input.value)
  if (parsed === null) {
    input.value = formatFractionPercent(store.volume)
    return
  }
  store.volume = clampNumber(parsed, 0, 1)
  input.value = formatFractionPercent(store.volume)
}

function onOpacityText(event: Event) {
  const input = event.target as HTMLInputElement
  const parsed = parsePercentInput(input.value)
  if (parsed === null) {
    input.value = formatFractionPercent(store.panelOpacity, 1)
    return
  }
  store.panelOpacity = clampNumber(parsed, 0.3, 1)
  input.value = formatFractionPercent(store.panelOpacity, 1)
}

function onOffsetText(key: 'roleOffsetX' | 'roleOffsetY', event: Event) {
  const input = event.target as HTMLInputElement
  const parsed = parseOffsetPercent(input.value)
  if (parsed === null) {
    input.value = formatOffsetPercent(store[key])
    return
  }
  store[key] = parsed
  input.value = formatOffsetPercent(store[key])
}

function scrollPanelTo(direction: 1 | -1) {
  const panel = document.querySelector('.wc-panel')
  panel?.scrollBy({ top: direction * Math.max(120, (panel.clientHeight || 400) * 0.8), behavior: 'smooth' })
}

function onResize() {
  innerWidth.value = window.innerWidth
  innerHeight.value = window.innerHeight
  const next = clampBallPosition(ballPos.x, ballPos.y)
  ballPos.x = next.x
  ballPos.y = next.y
}

function onKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape' && store.controlsPanelOpen) store.controlsPanelOpen = false
}

function onOutsidePointerDown(event: PointerEvent) {
  if (!store.controlsPanelOpen) return
  const target = event.target as Node | null
  if (!target) return
  if (panelRef.value?.contains(target) || ballRef.value?.contains(target)) return
  store.controlsPanelOpen = false
}

watch(() => store.ballAutoHide, () => {
  if (!store.ballAutoHide) {
    const next = clampBallPosition(ballPos.x, ballPos.y)
    ballPos.x = next.x
    ballPos.y = next.y
  }
})

onMounted(() => {
  dockDefaultPosition()
  window.addEventListener('resize', onResize)
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('pointerdown', onOutsidePointerDown)
})

onBeforeUnmount(() => {
  panelObserver?.disconnect()
  cancelPanelPlacedFrame()
  window.removeEventListener('resize', onResize)
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('pointerdown', onOutsidePointerDown)
})
</script>

<style scoped>
.wc-panel--enter {
  animation: wc-panel-enter 140ms ease-out;
}
@keyframes wc-panel-enter {
  from {
    opacity: 0;
    transform: scale(0.96);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}
@media (prefers-reduced-motion: reduce) {
  .wc-panel--enter {
    animation: none;
  }
}
</style>

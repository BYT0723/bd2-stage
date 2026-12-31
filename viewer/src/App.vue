<template>
  <div class="wallpaper-root fixed inset-0 overflow-hidden pointer-events-none" :data-stage-theme="stageTheme" :data-compact-panel="store.compactPanelEnabled ? 'on' : 'off'">
    <SpineViewer :mobile-overlay-active="store.controlsPanelOpen" :inspect-mode="false" />
    <WallpaperControls />
    <WallpaperMediaHud />
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import SpineViewer from '@/components/SpineViewer.vue'
import WallpaperControls from '@/components/WallpaperControls.vue'
import WallpaperMediaHud from '@/components/WallpaperMediaHud.vue'
import { useCharacterStore } from '@/stores/characterStore'
import { useWallpaperPickerStore } from '@/stores/wallpaperPickerStore'
import { useResolvedStageTheme } from '@/composables/useStageTheme'

const store = useCharacterStore()
const picker = useWallpaperPickerStore()
const stageTheme = useResolvedStageTheme()

onMounted(() => {
  picker.installLifecycle()
})

onBeforeUnmount(() => {
  picker.teardownLifecycle()
})
</script>

import { computed, onBeforeUnmount, onMounted, ref, type ComputedRef } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { resolveStageTheme, type StageTheme } from '@/utils/wallpaperStage'

export function useResolvedStageTheme(): ComputedRef<StageTheme> {
  const store = useCharacterStore()
  const prefersLight = ref(false)
  let query: MediaQueryList | null = null

  const update = () => {
    try {
      prefersLight.value = !!(query?.matches ?? window.matchMedia?.('(prefers-color-scheme: light)').matches)
    } catch {
      prefersLight.value = false
    }
  }

  onMounted(() => {
    try {
      query = window.matchMedia?.('(prefers-color-scheme: light)') ?? null
      update()
      if (query?.addEventListener) query.addEventListener('change', update)
      else query?.addListener?.(update)
    } catch {
      query = null
      prefersLight.value = false
    }
  })

  onBeforeUnmount(() => {
    try {
      if (query?.removeEventListener) query.removeEventListener('change', update)
      else query?.removeListener?.(update)
    } catch {
      // Ignore host cleanup errors.
    }
    query = null
  })

  return computed(() => resolveStageTheme(store.stageTheme, prefersLight.value))
}

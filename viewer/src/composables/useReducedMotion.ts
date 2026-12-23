import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

export function useReducedMotion(): Ref<boolean> {
  const reduced = ref(false)
  let query: MediaQueryList | null = null

  const update = () => {
    try {
      reduced.value = !!(query?.matches ?? window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)
    } catch {
      reduced.value = false
    }
  }

  onMounted(() => {
    try {
      query = window.matchMedia?.('(prefers-reduced-motion: reduce)') ?? null
      update()
      if (query?.addEventListener) query.addEventListener('change', update)
      else query?.addListener?.(update)
    } catch {
      query = null
      reduced.value = false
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

  return reduced
}

<template>
  <div
    v-if="visible"
    class="bd2-stage-petals"
    :data-bd2-element="element"
    aria-hidden="true"
  >
    <span
      v-for="petal in petals"
      :key="petal.index"
      class="bd2-stage-petal"
      aria-hidden="true"
      :style="petal.style"
    ></span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { useReducedMotion } from '@/composables/useReducedMotion'

const PETAL_COUNT = 16
const PETAL_ELEMENTS = ['fire', 'water', 'wind', 'light', 'dark', 'none'] as const

const store = useCharacterStore()
const reducedMotion = useReducedMotion()

const element = computed(() => {
  const selected = store.characters.find(character => character.id === store.selectedCharacterId)
  const elem = selected?.elem || 'none'
  return (PETAL_ELEMENTS as readonly string[]).includes(elem) ? elem : 'none'
})

const visible = computed(() => store.petalsEnabled && !reducedMotion.value)

const petals = Array.from({ length: PETAL_COUNT }, (_, i) => {
  const duration = 13 + (i % 5) * 2.7
  const delay = -i * 1.9
  const drift = (i % 2 ? 1 : -1) * (4 + (i % 7))
  return {
    index: i,
    style: {
      left: `${6 + ((i * 37) % 88)}%`,
      animationDelay: `${delay}s`,
      animationDuration: `${duration}s`,
      '--bd2-duration': `${duration}s`,
      '--bd2-delay': `${delay}s`,
      '--bd2-drift': `${drift}vw`,
      '--bd2-drift-half': `${drift / 2}vw`,
    } as Record<string, string>,
  }
})
</script>

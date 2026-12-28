<template>
  <div class="wc-row bd2-pick-row">
    <div class="wc-row__label">
      <span>{{ t('panelTitle') === 'Stage Settings' ? 'Character' : (store.nameLang === 'ja' ? 'キャラクター' : '角色选择') }}</span>
      <em>本地素材</em>
    </div>
    <div class="wc-seg" role="group" :aria-label="translate(store.nameLang, 'langGroup')">
      <span class="wc-seg__thumb" :style="{ transform: `translateX(${languageIndex * 100}%)` }"></span>
      <button
        v-for="option in languageOptions"
        :key="option.value"
        type="button"
        class="wc-seg__btn"
        :class="{ 'wc-seg__btn--active': store.nameLang === option.value }"
        :aria-pressed="store.nameLang === option.value"
        :aria-label="option.label"
        @click="store.nameLang = option.value"
      >{{ store.compactPanelEnabled ? option.compactLabel : option.label }}</button>
    </div>
    <div class="wc-elems">
      <button
        v-for="element in PICKER_ELEMENT_ORDER"
        :key="element"
        type="button"
        class="wc-elem"
        :class="{ 'wc-elem--active': picker.activeElement === element }"
        :aria-label="`${translate(store.nameLang, 'elemGroup')}: ${elementLabel(store.nameLang, element)}`"
        :aria-pressed="picker.activeElement === element"
        @click="picker.setActiveElement(element)"
      >
        <img class="wc-elem__img" :src="ELEMENT_ICONS[element]" :alt="`${elementLabel(store.nameLang, element)}属性`" />
      </button>
      <button
        type="button"
        class="wc-elem bd2-fav"
        :class="{ on: picker.favoriteOnly, 'wc-elem--active': picker.favoriteOnly }"
        :aria-label="translate(store.nameLang, 'favTab')"
        :aria-pressed="picker.favoriteOnly"
        @click="picker.toggleFavoritesMode()"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 20.4 4.6 13a4.6 4.6 0 0 1 6.5-6.5l.9.9.9-.9A4.6 4.6 0 0 1 19.4 13z" />
        </svg>
      </button>
    </div>
  </div>

  <div class="bd2-tools">
    <button
      type="button"
      class="bd2-random"
      :aria-label="translate(store.nameLang, 'randomLabel')"
      @click="picker.randomPick(false)"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M16 3h5v5" />
        <path d="M4 20 21 3" />
        <path d="M21 16v5h-5" />
        <path d="m15 15 6 6" />
        <path d="m4 4 5 5" />
      </svg>
    </button>
    <button
      type="button"
      class="bd2-timer-toggle"
      :class="{ on: picker.timerOn }"
      :aria-pressed="picker.timerOn"
      @click="picker.toggleTimer()"
    >
      <span class="bd2-timer-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z" />
          <path d="M12 7v5l3 2" />
        </svg>
      </span>
      <span class="bd2-timer-text">{{ picker.timerText() }}</span>
    </button>
    <button
      type="button"
      class="bd2-timer-secs"
      :aria-label="translate(store.nameLang, 'secsAria', { s: timerSecsLabel })"
      @click="picker.cycleTimerSeconds()"
    >{{ timerSecsLabel }}</button>
  </div>

  <div v-show="!picker.favoriteOnly" class="wc-list">
    <button
      v-for="character in pagedCharacters"
      :key="character.id"
      type="button"
      class="wc-list__item"
      :class="{ 'wc-list__item--active': character.id === store.selectedCharacterId }"
      :aria-current="character.id === store.selectedCharacterId ? 'true' : undefined"
      @click="picker.setCharacter(character.id)"
    >
      <img
        class="wc-list__elem"
        :src="ELEMENT_ICONS[elementOf(character)]"
        :alt="elementLabel(store.nameLang, elementOf(character))"
      />
      <span class="wc-list__name">{{ displayName(character) }}</span>
      <span
        class="bd2-heart"
        :class="{ on: picker.isFavorite(character.id) }"
        role="button"
        :aria-label="translate(store.nameLang, 'favAria', { name: cleanDisplayName(displayName(character)) })"
        @pointerdown.stop
        @click.stop.prevent="picker.toggleFavorite(character.id)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 20.4 4.6 13a4.6 4.6 0 0 1 6.5-6.5l.9.9.9-.9A4.6 4.6 0 0 1 19.4 13z" />
        </svg>
      </span>
    </button>
    <div v-if="!pagedCharacters.length" class="bd2-empty">{{ translate(store.nameLang, 'emptyList') }}</div>
  </div>
  <div v-show="!picker.favoriteOnly" class="wc-listnav">
    <span class="wc-hint wc-hint--tight">匹配 {{ listIds.length }} 个角色（每页 {{ PICKER_PAGE_SIZE }} 个）</span>
    <span class="wc-listnav__page">{{ translate(store.nameLang, 'pageShort', { a: safeListPage, b: listPageTotal }) }}</span>
    <button class="wc-listnav__btn" type="button" :aria-label="translate(store.nameLang, 'prevLabel')" @click="changePage(-1)">
      <span class="wc-tri wc-tri--left"></span>
    </button>
    <button class="wc-listnav__btn" type="button" :aria-label="translate(store.nameLang, 'nextLabel')" @click="changePage(1)">
      <span class="wc-tri wc-tri--right"></span>
    </button>
  </div>

  <div v-if="picker.favoriteOnly" class="wc-list">
    <div v-if="!pagedFavorites.length" class="bd2-empty">{{ translate(store.nameLang, 'favEmpty') }}</div>
    <button
      v-for="character in pagedFavorites"
      :key="character.id"
      type="button"
      class="wc-list__item"
      :class="{ 'wc-list__item--active': character.id === store.selectedCharacterId }"
      @click="picker.setCharacter(character.id)"
    >
      <img
        class="wc-list__elem"
        :src="ELEMENT_ICONS[elementOf(character)]"
        :alt="elementLabel(store.nameLang, elementOf(character))"
      />
      <span class="wc-list__name">{{ displayName(character) }}</span>
      <span
        class="bd2-heart on"
        role="button"
        :aria-label="translate(store.nameLang, 'favAria', { name: cleanDisplayName(displayName(character)) })"
        @pointerdown.stop
        @click.stop.prevent="picker.toggleFavorite(character.id)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 20.4 4.6 13a4.6 4.6 0 0 1 6.5-6.5l.9.9.9-.9A4.6 4.6 0 0 1 19.4 13z" />
        </svg>
      </span>
    </button>
  </div>
  <div v-if="picker.favoriteOnly" class="bd2-fnav">
    <span>{{ translate(store.nameLang, 'pageInfo', { a: safeFavPage, b: favPageTotal, n: favoriteIds.length }) }}</span>
    <button type="button" :aria-label="translate(store.nameLang, 'prevLabel')" @click="changeFavPage(-1)">
      <span class="bd2-tri bd2-tri--left"></span>
    </button>
    <button type="button" :aria-label="translate(store.nameLang, 'nextLabel')" @click="changeFavPage(1)">
      <span class="bd2-tri bd2-tri--right"></span>
    </button>
  </div>

  <Teleport to="body">
    <div v-if="picker.toast" class="bd2-toast">{{ picker.toast }}</div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, watch } from 'vue'
import { useCharacterStore } from '@/stores/characterStore'
import { useWallpaperPickerStore } from '@/stores/wallpaperPickerStore'
import { ELEMENT_ICONS, type CharacterElement } from '@/data/elementIcons'
import {
  PICKER_ELEMENT_ORDER,
  PICKER_PAGE_SIZE,
  cleanDisplayName,
  clampPage,
  elementLabel,
  favoriteIdsInOrder,
  filterCharacterIds,
  formatDurationLabel,
  pageCount,
  pageSlice,
  translate,
} from '@/utils/wallpaperPicker'

const store = useCharacterStore()
const picker = useWallpaperPickerStore()

function t(key: Parameters<typeof translate>[1]) {
  return translate(store.nameLang, key)
}

const languageOptions = [
  { value: 'zh' as const, label: '中文', compactLabel: '中' },
  { value: 'ja' as const, label: '日本語', compactLabel: '日' },
  { value: 'en' as const, label: 'English', compactLabel: 'EN' },
]
const languageIndex = computed(() => Math.max(0, languageOptions.findIndex(option => option.value === store.nameLang)))

const allIds = computed(() => store.characters.map(character => character.id))
const characterById = computed(() => new Map(store.characters.map(character => [character.id, character])))
const listIds = computed(() => {
  const elements: Record<string, string> = {}
  for (const character of store.characters) elements[character.id] = character.elem
  return filterCharacterIds(allIds.value, elements, picker.activeElement)
})
const favoriteIds = computed(() => favoriteIdsInOrder(allIds.value, new Set(picker.favorites)))
const listPageTotal = computed(() => pageCount(listIds.value.length))
const favPageTotal = computed(() => pageCount(favoriteIds.value.length))
const safeListPage = computed(() => clampPage(picker.listPage, listIds.value.length))
const safeFavPage = computed(() => clampPage(picker.favPage, favoriteIds.value.length))
const pagedCharacters = computed(() => pageSlice(listIds.value, safeListPage.value).map(id => characterById.value.get(id)).filter((character): character is NonNullable<typeof character> => !!character))
const pagedFavorites = computed(() => pageSlice(favoriteIds.value, safeFavPage.value).map(id => characterById.value.get(id)).filter((character): character is NonNullable<typeof character> => !!character))

const timerSecsLabel = computed(() => formatDurationLabel(store.nameLang, picker.timerSecs))

function elementOf(character: { elem: string }): CharacterElement {
  return (PICKER_ELEMENT_ORDER as readonly string[]).includes(character.elem)
    ? (character.elem as CharacterElement)
    : 'none'
}

function displayName(character: { names: { zh: string; ja: string; en: string }; id: string }) {
  return character.names?.[store.nameLang] || character.names?.en || character.id
}

function changePage(direction: 1 | -1) {
  const total = listPageTotal.value
  const current = safeListPage.value
  picker.setListPage(Math.max(1, Math.min(total, current + direction)))
}

function changeFavPage(direction: 1 | -1) {
  const total = favPageTotal.value
  const current = safeFavPage.value
  picker.setFavPage(Math.max(1, Math.min(total, current + direction)))
}

watch(() => picker.listPage, page => {
  const safe = clampPage(page, listIds.value.length)
  if (safe !== page) picker.listPage = safe
})
watch(() => picker.favPage, page => {
  const safe = clampPage(page, favoriteIds.value.length)
  if (safe !== page) picker.favPage = safe
})
watch(() => listIds.value.length, () => {
  const safe = clampPage(picker.listPage, listIds.value.length)
  if (safe !== picker.listPage) picker.listPage = safe
})
watch(() => favoriteIds.value.length, () => {
  const safe = clampPage(picker.favPage, favoriteIds.value.length)
  if (safe !== picker.favPage) picker.favPage = safe
})
</script>

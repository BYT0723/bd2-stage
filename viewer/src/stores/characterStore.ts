import { defineStore } from 'pinia'
import character_list from '@/utils/character_list'
import { characterExtras, characterOrder, type CharacterExtra } from '@/data/characterExtras'
import { loadWallpaperPrefs } from '@/utils/wallpaperPrefs'

type AnimationCategory = 'character' | 'ultimate' | 'dating'
export type CharacterDisplayMode = 'new' | 'updated'
export interface Character {
  id: string
  charName: string
  costumeName: string
  spine: string
  cutscene: string
  dating: string
  audio: string
  icon: string
  displayMode?: CharacterDisplayMode
  datingUsesTracks?: boolean
  elem: string
  names: CharacterExtra['names']
  customFiles?: {
    skel?: string
    json?: string
    atlas: string
    images: Record<string, string>
  }
}

const baseCharacters = Object.entries(character_list).map(([id, char]) => ({
  id,
  datingUsesTracks: false,
  icon: id,
  ...char,
}))

const characterById = new Map(baseCharacters.map(character => [character.id, character]))
const orderedCharacters: Character[] = [
  ...characterOrder.map(id => characterById.get(id)).filter((character): character is (typeof baseCharacters)[number] => !!character),
  ...baseCharacters.filter(character => !characterOrder.includes(character.id)),
].map(character => {
  const extra = characterExtras[character.id]
  return {
    ...character,
    elem: extra?.elem ?? 'none',
    names: extra?.names ?? {
      en: `${character.charName} · ${character.costumeName}`,
      zh: `${character.charName} · ${character.costumeName}`,
      ja: `${character.charName} · ${character.costumeName}`,
    },
  }
})

export const useCharacterStore = defineStore('characterStore', {
  state: () => {
    const prefs = loadWallpaperPrefs(orderedCharacters.map(character => character.id))
    return {
      characters: orderedCharacters as Character[],
      ...prefs,
      selectedAnimation: 'idle',
      selectedSkin: 'default',
      animationCategory: 'character' as AnimationCategory,
      playing: true,
      animationSpeed: 1,
      useCurrentCamera: false,
      layerNames: [] as string[],
      layerVisibility: {} as Record<string, boolean>,
      layerSelectionEnabled: false as boolean,
      selectedLayerName: null as string | null,
      hiddenLayerStack: [] as string[],
      loadError: null as string | null,
      reloadToken: 0,
      controlsPanelOpen: false as boolean,
      backgroundLight: null as string | null,
      backgroundDark: null as string | null,
      stageEntryToken: 0,
    }
  },
})

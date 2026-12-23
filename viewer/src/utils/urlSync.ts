import { useCharacterStore } from '@/stores/characterStore'

export function applyUrlParams(store: ReturnType<typeof useCharacterStore>, search: string): void {
  const params = new URLSearchParams(search)
  const charParam = params.get('char')
  let character = store.characters.find(c => c.id === store.selectedCharacterId)
  if (charParam && store.characters.some(c => c.id === charParam)) {
    store.selectedCharacterId = charParam
    character = store.characters.find(c => c.id === charParam)
  }
  const anim = params.get('anim')
  if (anim) {
    store.selectedAnimation = anim
  }
  const skin = params.get('skin')
  if (skin) {
    store.selectedSkin = skin
  }
  const type = params.get('type')
  if (type === 'ultimate' && character?.cutscene) {
    store.animationCategory = 'ultimate'
  } else if (type === 'dating' && character?.dating) {
    store.animationCategory = 'dating'
  } else {
    store.animationCategory = 'character'
  }

  const wallpaper = params.get('wallpaper')
  if (wallpaper === '0' || wallpaper === 'false') store.wallpaperMode = false
  if (wallpaper === '1' || wallpaper === 'true') store.wallpaperMode = true

  const scale = params.get('scale')
  if (scale !== null && Number.isFinite(Number(scale))) store.roleScale = Number(scale)
  const ox = params.get('ox')
  if (ox !== null && Number.isFinite(Number(ox))) store.roleOffsetX = Number(ox)
  const oy = params.get('oy')
  if (oy !== null && Number.isFinite(Number(oy))) store.roleOffsetY = Number(oy)
  const bg = params.get('bg')
  if (bg) store.backgroundColor = bg.startsWith('#') ? bg : `#${bg}`
  const logo = params.get('logo')
  if (logo === '0' || logo === 'false') store.logoVisible = false
  if (logo === '1' || logo === 'true') store.logoVisible = true
  const logoScale = params.get('logoScale')
  if (logoScale !== null && Number.isFinite(Number(logoScale))) store.logoScale = Number(logoScale)
  const lox = params.get('lox')
  if (lox !== null && Number.isFinite(Number(lox))) store.logoOffsetX = Number(lox)
  const loy = params.get('loy')
  if (loy !== null && Number.isFinite(Number(loy))) store.logoOffsetY = Number(loy)

  store.playing = true
}

export function buildUrl(store: ReturnType<typeof useCharacterStore>): string {
  const params = new URLSearchParams()
  if (store.selectedCharacterId) params.set('char', store.selectedCharacterId)
  if (store.selectedAnimation) params.set('anim', store.selectedAnimation)
  if (store.selectedSkin) params.set('skin', store.selectedSkin)
  if (store.animationCategory) params.set('type', store.animationCategory)
  if (store.wallpaperMode) {
    params.set('wallpaper', '1')
    params.set('scale', String(store.roleScale))
    params.set('ox', String(store.roleOffsetX))
    params.set('oy', String(store.roleOffsetY))
    params.set('bg', store.backgroundColor)
    params.set('logo', store.logoVisible ? '1' : '0')
    if (store.logoVisible) {
      params.set('logoScale', String(store.logoScale))
      params.set('lox', String(store.logoOffsetX))
      params.set('loy', String(store.logoOffsetY))
    }
  }
  return params.toString()
}

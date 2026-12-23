import './assets/main.css'
import './assets/legacy.css'

import { createApp, watch } from 'vue'
import { createPinia } from 'pinia'
import { useCharacterStore } from '@/stores/characterStore'
import { useSettingsStore } from '@/stores/settingsStore'
import { applyUrlParams } from '@/utils/urlSync'
import { installWallpaperPropertyListener } from '@/utils/wallpaperProperties'
import { persistWallpaperPrefs } from '@/utils/wallpaperPrefs'
import { installBackgroundTheme } from '@/utils/wallpaperTheme'
import { installWallpaperFps } from '@/composables/useFpsScheduler'
import App from './App.vue'

const pinia = createPinia()
const store = useCharacterStore(pinia)
const settingsStore = useSettingsStore(pinia)
applyUrlParams(store, window.location.search)
installBackgroundTheme(store)
persistWallpaperPrefs(store)
store.$subscribe((_mutation, state) => {
  persistWallpaperPrefs(state)
})
installWallpaperPropertyListener(store, settingsStore)

const fpsScheduler = installWallpaperFps()
const syncFps = () => {
  fpsScheduler.set(
    store.fps === 'refresh' ? 0 : store.fps,
    store.fpsIdle === 'refresh' ? 0 : store.fpsIdle,
  )
}
syncFps()
watch(() => [store.fps, store.fpsIdle] as const, syncFps)

const app = createApp(App)
app.use(pinia)
app.mount('#app')

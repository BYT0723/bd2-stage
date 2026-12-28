"""Favorites, shuffle, timer, and character picker source contracts (Task 7)."""
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"

NODE_SCRIPT = r"""
import assert from 'node:assert/strict'
import { createServer } from 'vite'

const server = await createServer({
  root: process.cwd(),
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'silent',
})
try {
  const picker = await server.ssrLoadModule('/src/utils/wallpaperPicker.ts')
  const icons = await server.ssrLoadModule('/src/data/elementIcons.ts')
  const { createPinia, setActivePinia } = await import('pinia')
  const storeModule = await server.ssrLoadModule('/src/stores/wallpaperPickerStore.ts')
  const charModule = await server.ssrLoadModule('/src/stores/characterStore.ts')

  assert.equal(icons.ELEMENT_ORDER.length, 6)
  assert.deepEqual([...icons.ELEMENT_ORDER], ['fire', 'water', 'wind', 'light', 'dark', 'none'])
  for (const element of icons.ELEMENT_ORDER) {
    assert.ok(icons.ELEMENT_ICONS[element].startsWith('data:image/webp;base64,'))
  }

  // i18n labels and localized element names.
  assert.equal(picker.translate('zh', 'panelTitle'), '舞台设置')
  assert.equal(picker.translate('ja', 'panelTitle'), 'ステージ設定')
  assert.equal(picker.translate('en', 'panelTitle'), 'Stage Settings')
  assert.equal(picker.translate('zh', 'favAria', { name: '甲' }), '收藏 甲')
  assert.equal(picker.elementLabel('zh', 'none'), '无属性')
  assert.equal(picker.elementLabel('en', 'dark'), 'Dark')
  assert.equal(picker.formatDurationLabel('zh', 300), '5 分')
  assert.equal(picker.formatDurationLabel('zh', 3600), '1 小时')
  assert.deepEqual(picker.nextTimerSeconds(300), 900)
  assert.deepEqual(picker.nextTimerSeconds(900), 3600)
  assert.deepEqual(picker.nextTimerSeconds(3600), 300)
  assert.equal(picker.normalizeTimerSeconds('900'), 900)
  assert.equal(picker.normalizeTimerSeconds('bogus'), 300)

  // LocalStorage compatibility for favorites, favorite-only, timer, and interval.
  const memory = new Map()
  const storage = {
    getItem: key => memory.has(key) ? memory.get(key) : null,
    setItem: (key, value) => memory.set(key, String(value)),
  }
  const defaults = picker.loadWallpaperPickerState(storage)
  assert.deepEqual(defaults, { favorites: [], favoriteOnly: false, timerOn: false, timerSecs: 300 })
  picker.saveWallpaperPickerState({ favorites: ['100101', '100101', '100102'], favoriteOnly: true, timerOn: true, timerSecs: 900 }, storage)
  assert.equal(memory.get(picker.FAVORITES_KEY), '["100101","100102"]')
  assert.equal(memory.get(picker.FAVORITE_ONLY_KEY), '1')
  assert.equal(memory.get(picker.TIMER_KEY), '1')
  assert.equal(memory.get(picker.TIMER_SECS_KEY), '900')
  assert.deepEqual(picker.loadWallpaperPickerState(storage), {
    favorites: ['100101', '100102'], favoriteOnly: true, timerOn: true, timerSecs: 900,
  })

  // Filtering, favorite ordering, pagination and shuffle bag.
  const ids = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
  const elems = { a: 'fire', b: 'water', c: 'fire', d: 'dark', e: 'light', f: 'wind', g: 'none', h: 'fire' }
  assert.deepEqual(picker.filterCharacterIds(ids, elems, 'fire'), ['a', 'c', 'h'])
  assert.deepEqual(picker.filterCharacterIds(ids, elems, null), ids)
  assert.deepEqual(picker.favoriteIdsInOrder(ids, new Set(['h', 'c'])), ['c', 'h'])
  assert.equal(picker.pageCount(0), 1)
  assert.equal(picker.pageCount(7), 2)
  assert.equal(picker.clampPage(5, 7), 2)
  assert.equal(picker.clampPage(0, 0), 1)
  assert.deepEqual(picker.pageSlice([1, 2, 3, 4, 5, 6, 7], 2), [7])
  assert.equal(picker.cleanDisplayName('甲 · 乙（本地）'), '甲 · 乙')
  assert.equal(picker.cleanDisplayName('甲 · 乙 (local)'), '甲 · 乙')

  const bag = picker.createShuffleBag()
  const firstRound = []
  for (let i = 0; i < 4; i++) firstRound.push(picker.drawFromShuffleBag(bag, ['a', 'b', 'c', 'd']))
  assert.deepEqual([...firstRound].sort(), ['a', 'b', 'c', 'd'])
  assert.notEqual(firstRound[3], firstRound[0])

  // Pinia store integration: favorites, filters, random selection, last jump, timer text.
  setActivePinia(createPinia())
  const charStore = charModule.useCharacterStore()
  const pickerStore = storeModule.useWallpaperPickerStore()
  pickerStore.toggleFavorite('100101')
  assert.equal(pickerStore.isFavorite('100101'), true)
  pickerStore.toggleFavoritesMode()
  assert.equal(pickerStore.favoriteOnly, true)
  await pickerStore.randomPick(true)
  assert.equal(charStore.selectedCharacterId, '100101')
  assert.equal(pickerStore.lastJump.id, '100101')
  assert.equal(pickerStore.lastJump.page, 1)
  assert.equal(pickerStore.lastJump.jumped, undefined)
  pickerStore.toggleFavoritesMode()
  pickerStore.favoriteOnly = false
  pickerStore.setActiveElement('fire')
  const fires = charStore.characters.filter(character => character.elem === 'fire').map(character => character.id)
  assert.ok(fires.length > 0)
  await pickerStore.randomPick(true)
  assert.ok(fires.includes(charStore.selectedCharacterId))
  const page = pickerStore.lastJump.page
  assert.equal(page, Math.floor(fires.indexOf(charStore.selectedCharacterId) / 6) + 1)
  assert.equal(charStore.animationCategory, 'character')
  pickerStore.toggleTimer()
  assert.equal(pickerStore.timerOn, true)
  assert.match(pickerStore.timerText(), /秒后换/)
  charStore.controlsPanelOpen = true
  assert.equal(pickerStore.timerText(), '面板关闭后计时')
  charStore.controlsPanelOpen = false
  pickerStore.timerNextAt = Date.now() + 5000
  pickerStore.resumeTimer()
  assert.match(pickerStore.timerText(), /^5 秒后换$/, 'resuming must keep the remaining delay')
  pickerStore.stopTimer()
  pickerStore.timerOn = false
  assert.equal(pickerStore.timerText(), '定时随机')
  console.log('wallpaper picker PASS')
} finally {
  await server.close()
}
"""


def test_wallpaper_picker_behavior():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "wallpaper picker PASS" in result.stdout


def test_wallpaper_picker_contracts():
    component = (VIEWER / "src" / "components" / "WallpaperCharacterPicker.vue").read_text()
    store = (VIEWER / "src" / "stores" / "wallpaperPickerStore.ts").read_text()
    utils = (VIEWER / "src" / "utils" / "wallpaperPicker.ts").read_text()
    controls = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    app = (VIEWER / "src" / "App.vue").read_text()

    for token in [
        'class="wc-row bd2-pick-row"', 'class="wc-elems"', 'class="wc-elem bd2-fav"',
        'class="bd2-tools"', 'class="bd2-random"', 'class="bd2-timer-toggle"',
        'class="bd2-timer-secs"', 'class="wc-list"', 'class="wc-list__item"',
        'class="bd2-heart"', 'class="wc-listnav"',
        'class="bd2-fnav"', 'class="bd2-toast"', 'class="bd2-tri bd2-tri--left"',
        'class="bd2-tri bd2-tri--right"', 'PICKER_ELEMENT_ORDER', 'ELEMENT_ICONS',
        'toggleFavorite', 'randomPick(false)', 'toggleTimer', 'cycleTimerSeconds',
        'favoriteIdsInOrder', 'filterCharacterIds', 'formatDurationLabel',
        "translate(store.nameLang, 'favAria'",
    ]:
        assert token in component, f"missing picker component token: {token}"
    assert "<WallpaperCharacterPicker" in controls
    assert "translate(store.nameLang" in controls or "translate(store.nameLang" in controls
    assert "picker.installLifecycle()" in app and "picker.teardownLifecycle()" in app
    assert "window" in store and "__bd2fav" in store and "version: 35" in store and "jump-2" in store
    for key in ['bd2-wallpaper-favs', 'bd2-wallpaper-favonly', 'bd2-wallpaper-timer', 'bd2-wallpaper-timer-secs']:
        assert key in utils
    assert 'TIMER_STEPS = [300, 900, 3600]' in utils
    assert 'PICKER_PAGE_SIZE = 6' in utils
    assert 'fetch(' not in utils and 'fetch(' not in store and 'http://' not in utils
    assert 'MutationObserver' not in utils and 'MutationObserver' not in store
    assert 'locateFail' not in utils and 'locateFail' not in store
    assert 'jumped' not in store
    assert 'this.resumeTimer()' in store


def test_timer_toggle_active_contrast():
    css = (VIEWER / "src" / "assets" / "legacy.css").read_text()
    base = re.search(r"\.bd2-tools \.bd2-timer-toggle\{[^}]*background:rgba\(0,0,0,\.26\)!important", css)
    assert base, "missing dark tool-button timer rule"
    active = [
        match for match in re.finditer(r"\.bd2-tools \.bd2-timer-toggle\.on\{([^}]*)\}", css)
        if "background:#d9b26a!important" in match.group(1) and "color:#1c1710" in match.group(1)
    ]
    assert active, "active timer toggle needs gold background and dark text with !important"
    assert active[-1].start() > base.start(), "active timer rule must come after the dark tool-button override"


def test_favorite_list_matches_character_list_style():
    component = (VIEWER / "src" / "components" / "WallpaperCharacterPicker.vue").read_text()
    start_marker = '<div v-if="picker.favoriteOnly" class="wc-list">'
    end_marker = '<div v-if="picker.favoriteOnly" class="bd2-fnav">'
    assert start_marker in component, "favorites list must reuse the shared character-list container style"
    favorites = component[component.index(start_marker):component.index(end_marker)]
    for token in [
        'class="wc-list__item"',
        'class="wc-list__elem"',
        'class="wc-list__name"',
        'ELEMENT_ICONS[elementOf(character)]',
        "'wc-list__item--active': character.id === store.selectedCharacterId",
    ]:
        assert token in favorites, f"favorite list item must reuse shared character-list styling: {token}"


def test_favorite_mode_hides_list_pagination():
    component = (VIEWER / "src" / "components" / "WallpaperCharacterPicker.vue").read_text()
    css = (VIEWER / "src" / "assets" / "legacy.css").read_text()
    assert 'v-show="!picker.favoriteOnly" class="wc-listnav"' in component
    rule = re.search(r"\.wc-panel \.wc-listnav\{([^}]*)\}", css)
    assert rule, "missing panel list-nav rule"
    assert "display:grid" in rule.group(1), "list pagination needs its grid layout in all-character mode"
    assert "display:grid!important" not in rule.group(1), "display !important overrides v-show and leaves list pagination visible in favorites mode"

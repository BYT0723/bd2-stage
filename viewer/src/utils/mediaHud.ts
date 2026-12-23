export const MAX_THUMBNAIL_CHARS = 4 * 1024 * 1024
export const HUD_PAPER_TITLE = 'Brown Dust 2 · Gilded Stage'

export interface RgbColor {
  0: number
  1: number
  2: number
  length: number
}

export interface HudPalette {
  dark: string
  paper: string
  darkRgb: [number, number, number]
  paperRgb: [number, number, number]
  spectrum: {
    darkBar: string
    darkBaseline: string
    darkShadow: string
    paperBar: string
    paperBaseline: string
    paperShadow: string
  }
}

export function safeMediaText(value: unknown): string {
  return typeof value === 'string' ? value.trim().slice(0, 160) : ''
}

export function safeThumbnail(value: unknown): string {
  if (typeof value !== 'string') return ''
  const src = value.trim()
  if (!src || src.length > MAX_THUMBNAIL_CHARS) return ''
  if (/^data:image\/(?:png|jpe?g|webp|gif);base64,/i.test(src)) {
    if (!/^data:image\/(?:png|jpe?g|webp|gif);base64,[a-z0-9+/=\s]+$/i.test(src)) return ''
    return src.replace(/\s+/g, '')
  }
  const base64 = src.replace(/\s+/g, '')
  if (base64.length >= 64 && /^[a-z0-9+/]+={0,2}$/i.test(base64)) {
    return `data:image/png;base64,${base64}`
  }
  return ''
}

export function parseHudToggle(prop: unknown): boolean {
  const value = prop && typeof prop === 'object' && 'value' in prop
    ? (prop as { value: unknown }).value
    : prop
  if (value === true) return true
  const text = String(value ?? '').trim().toLowerCase()
  return text === 'on' || text === 'true' || text === '1' || text === 'show'
}

export function isOwnMediaEvent(
  event: Record<string, unknown>,
  options: { ownAudioActive?: boolean; documentTitle?: string } = {},
): boolean {
  const track = safeMediaText(event.title)
  if (!track) return false
  const docTitle = safeMediaText(options.documentTitle)
  const selfTitle = track === docTitle
    || track === 'Brown Dust 2 L2D Viewer'
    || track === HUD_PAPER_TITLE
  if (!selfTitle) return false
  if (options.ownAudioActive) return true
  return !(
    safeMediaText(event.artist)
    || safeMediaText(event.albumArtist)
    || safeMediaText(event.albumTitle)
    || safeMediaText(event.subTitle)
    || safeMediaText(event.genres)
  )
}

export function parseMediaEvent(event: Record<string, unknown>): {
  hasMedia: boolean
  title: string
  details: string
} {
  const track = safeMediaText(event.title)
  const artist = safeMediaText(event.artist) || safeMediaText(event.albumArtist)
  const album = safeMediaText(event.albumTitle)
  const subTitle = safeMediaText(event.subTitle)
  const genre = safeMediaText(event.genres)
  const hasMedia = !!(track || artist || album || subTitle)
  if (!hasMedia) return { hasMedia: false, title: '', details: '' }
  return {
    hasMedia: true,
    title: track || 'Untitled',
    details: [artist, album || subTitle || genre].filter(Boolean).join(' · '),
  }
}

function pad2(value: number): string {
  return value < 10 ? `0${value}` : String(value)
}

export function formatClock(date: Date): { time: string; date: string } {
  return {
    time: `${pad2(date.getHours())}:${pad2(date.getMinutes())}`,
    date: `${date.getFullYear()}.${pad2(date.getMonth() + 1)}.${pad2(date.getDate())} `
      + ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][date.getDay()],
  }
}

function clamp(value: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, value))
}

function rgbToHsl(r: number, g: number, b: number): [number, number, number] {
  r /= 255
  g /= 255
  b /= 255
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  let h = 0
  let s = 0
  const l = (max + min) / 2
  if (max !== min) {
    const d = max - min
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min)
    if (max === r) h = (g - b) / d + (g < b ? 6 : 0)
    else if (max === g) h = (b - r) / d + 2
    else h = (r - g) / d + 4
    h /= 6
  }
  return [h, s, l]
}

function hslToRgb(h: number, s: number, l: number): [number, number, number] {
  if (!s) {
    const gray = Math.round(l * 255)
    return [gray, gray, gray]
  }
  const hue = (p: number, q: number, t: number) => {
    let v = t
    if (v < 0) v += 1
    if (v > 1) v -= 1
    if (v < 1 / 6) return p + (q - p) * 6 * v
    if (v < 1 / 2) return q
    if (v < 2 / 3) return p + (q - p) * (2 / 3 - v) * 6
    return p
  }
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s
  const p = 2 * l - q
  return [
    Math.round(hue(p, q, h + 1 / 3) * 255),
    Math.round(hue(p, q, h) * 255),
    Math.round(hue(p, q, h - 1 / 3) * 255),
  ]
}

function hexPart(value: number): string {
  const s = clamp(Math.round(value), 0, 255).toString(16)
  return s.length < 2 ? `0${s}` : s
}

function rgbHex(rgb: [number, number, number]): string {
  return `#${hexPart(rgb[0])}${hexPart(rgb[1])}${hexPart(rgb[2])}`
}

function rgbCss(rgb: [number, number, number], alpha: number): string {
  return `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, ${alpha})`
}

function makePalette(h: number, s: number, l: number): HudPalette {
  const darkRgb = hslToRgb(h, clamp(s, 0.5, 0.8), clamp(l, 0.56, 0.68))
  const paperRgb = hslToRgb(h, clamp(s * 0.82, 0.4, 0.68), clamp(l * 0.68, 0.3, 0.42))
  const dark = rgbHex(darkRgb)
  const paper = rgbHex(paperRgb)
  return {
    dark,
    paper,
    darkRgb,
    paperRgb,
    spectrum: {
      darkBar: dark,
      darkBaseline: rgbCss(darkRgb, 0.4),
      darkShadow: rgbCss(darkRgb, 0.55),
      paperBar: paper,
      paperBaseline: rgbCss(paperRgb, 0.42),
      paperShadow: rgbCss(paperRgb, 0.22),
    },
  }
}

export function paletteFromPixels(
  data: ArrayLike<number> | null | undefined,
  width: number,
  height: number,
): HudPalette | null {
  if (!data || !width || !height || data.length < width * height * 4) return null
  const buckets: Record<number, { w: number; r: number; g: number; b: number; score: number }> = {}
  let valid = 0
  let chroma = 0
  const len = width * height * 4
  for (let i = 0; i < len; i += 4) {
    if (data[i + 3] < 128) continue
    const r = data[i]
    const g = data[i + 1]
    const b = data[i + 2]
    const mx = Math.max(r, g, b)
    const mn = Math.min(r, g, b)
    const sat = mx > 0 ? (mx - mn) / mx : 0
    const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    if (lum < 0.06 || lum > 0.96) continue
    const weight = (0.08 + sat) * (1 - Math.min(0.8, Math.abs(lum - 0.5)))
    const key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4)
    const bucket = buckets[key] || (buckets[key] = { w: 0, r: 0, g: 0, b: 0, score: 0 })
    bucket.w += weight
    bucket.score += weight * (0.3 + sat)
    bucket.r += r * weight
    bucket.g += g * weight
    bucket.b += b * weight
    valid++
    chroma += sat
  }
  if (!valid || chroma / valid < 0.12) return null
  let best: { w: number; r: number; g: number; b: number; score: number } | null = null
  for (const key of Object.keys(buckets)) {
    const bucket = buckets[Number(key)]
    if (!best || bucket.score > best.score) best = bucket
  }
  if (!best || !best.w) return null
  const hsl = rgbToHsl(best.r / best.w, best.g / best.w, best.b / best.w)
  if (hsl[1] < 0.14) return null
  return makePalette(hsl[0], hsl[1], hsl[2])
}

export const HUD_PALETTE_VARS = [
  '--bd2-hud-accent',
  '--bd2-hud-accent-soft',
  '--bd2-hud-tint',
  '--bd2-hud-accent-paper',
  '--bd2-hud-accent-paper-soft',
  '--bd2-hud-tint-paper',
] as const

export function paletteCssVariables(palette: HudPalette | null): Record<string, string> {
  if (!palette) return Object.fromEntries(HUD_PALETTE_VARS.map(key => [key, '']))
  return {
    '--bd2-hud-accent': palette.dark,
    '--bd2-hud-accent-soft': rgbCss(palette.darkRgb, 0.55),
    '--bd2-hud-tint': rgbCss(palette.darkRgb, 0.16),
    '--bd2-hud-accent-paper': palette.paper,
    '--bd2-hud-accent-paper-soft': rgbCss(palette.paperRgb, 0.5),
    '--bd2-hud-tint-paper': rgbCss(palette.paperRgb, 0.12),
  }
}

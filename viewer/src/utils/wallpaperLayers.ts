import { hexToRgba, isVideoPath } from './wallpaperPrefs'

export type WallpaperLayerSource = {
  customBackgroundImage: string | null
  customBackgroundVideo: string | null
  customForegroundImage: string | null
  customForegroundVideo: string | null
  backgroundColor: string
  bgOpacity: number
  roleScale: number
  roleOffsetX: number
  roleOffsetY: number
  shadowOffsetX: number
  shadowOffsetY: number
  shadowScale: number
  foregroundOpacity: number
}

export type LayerStyle = Record<string, string | number>

export function backgroundVideoSource(state: WallpaperLayerSource): string {
  if (state.customBackgroundVideo) return state.customBackgroundVideo
  return isVideoPath(state.customBackgroundImage) ? state.customBackgroundImage ?? '' : ''
}

export function backgroundImageSource(state: WallpaperLayerSource): string | null {
  const src = state.customBackgroundImage
  return src && !isVideoPath(src) ? src : null
}

export function foregroundVideoSource(state: WallpaperLayerSource): string {
  if (state.customForegroundVideo) return state.customForegroundVideo
  return isVideoPath(state.customForegroundImage) ? state.customForegroundImage ?? '' : ''
}

export function foregroundImageSource(state: WallpaperLayerSource): string | null {
  const src = state.customForegroundImage
  return src && !isVideoPath(src) ? src : null
}

export function normalizeAudioVolume(value: number): number {
  if (!Number.isFinite(value)) return 0
  return Math.max(0, Math.min(1, value))
}

export function computeShadowGeometry(state: Pick<
  WallpaperLayerSource,
  'roleScale' | 'roleOffsetX' | 'roleOffsetY' | 'shadowOffsetX' | 'shadowOffsetY' | 'shadowScale'
>) {
  const roleScale = Number.isFinite(state.roleScale) && state.roleScale > 0 ? state.roleScale : 1
  const roleOffsetX = Number.isFinite(state.roleOffsetX) ? state.roleOffsetX : 0
  const roleOffsetY = Number.isFinite(state.roleOffsetY) ? state.roleOffsetY : 0
  const shadowOffsetX = Number.isFinite(state.shadowOffsetX) ? state.shadowOffsetX : 0
  const shadowOffsetY = Number.isFinite(state.shadowOffsetY) ? state.shadowOffsetY : 0
  const rawScale = Number.isFinite(state.shadowScale) ? state.shadowScale : 100
  const shadowScale = Math.max(0, Math.min(2, rawScale / 100))
  const cx = (0.5 + 0.02 * roleScale - roleOffsetX / 100 + shadowOffsetX / 100) * 100
  const cy = (0.945 + shadowOffsetY / 100) * 100
  const width = 0.235 * roleScale * shadowScale * 100
  const height = 0.062 * roleScale * shadowScale * 100
  return { cx, cy, width, height }
}

export function createBackgroundLayerStyle(state: WallpaperLayerSource): LayerStyle {
  const color = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(state.backgroundColor)
    ? state.backgroundColor
    : '#ffffff'
  return {
    backgroundColor: hexToRgba(color, Math.max(0, Math.min(1, state.bgOpacity))),
  }
}

export function createShadowStyle(state: WallpaperLayerSource): LayerStyle {
  const { cx, cy, width, height } = computeShadowGeometry(state)
  return {
    position: 'absolute',
    zIndex: 5,
    pointerEvents: 'none',
    background: 'radial-gradient(closest-side,rgba(0,0,0,.75),rgba(0,0,0,.40) 40%,rgba(0,0,0,0) 86%)',
    left: `${cx - width / 2}%`,
    top: `${cy - height / 2}%`,
    width: `${width}%`,
    height: `${height}%`,
  }
}

export function createForegroundLightStyle(state: WallpaperLayerSource, imageSrc: string | null): LayerStyle {
  const rawOpacity = Number.isFinite(state.foregroundOpacity) ? state.foregroundOpacity : 0.45
  const opacity = Math.max(0, Math.min(1, rawOpacity))
  const { cx, cy, width, height } = computeShadowGeometry(state)
  const mask = `radial-gradient(ellipse ${width}% ${height}% at ${cx}% ${cy}%,rgba(0,0,0,0) 0%,rgba(0,0,0,.40) 40%,#000 86%)`
  return {
    position: 'absolute',
    inset: 0,
    zIndex: 20,
    pointerEvents: 'none',
    mixBlendMode: 'screen',
    overflow: 'hidden',
    opacity: opacity.toFixed(2),
    backgroundImage: imageSrc ? `url("${imageSrc}")` : 'none',
    backgroundSize: 'cover',
    backgroundPosition: 'center',
    maskImage: mask,
    webkitMaskImage: mask,
  }
}

export const SPECTRUM_BAND_COUNT = 64
export const SPECTRUM_DECAY = 0.82
export const SPECTRUM_MAX_WIDTH = 320
export const SPECTRUM_DEFAULT_HEIGHT = 30

export function isValidAudioSamples(samples: unknown): samples is ArrayLike<unknown> {
  return !!samples && typeof (samples as ArrayLike<unknown>).length === 'number'
    && (samples as ArrayLike<unknown>).length >= 128
}

export function updateSpectrumLevels(
  levels: number[],
  samples: ArrayLike<unknown>,
  ownAudioActive: boolean,
  decay = SPECTRUM_DECAY,
): void {
  if (!isValidAudioSamples(samples)) return
  if (ownAudioActive) {
    for (let i = 0; i < levels.length; i++) levels[i] *= decay
    return
  }
  for (let i = 0; i < SPECTRUM_BAND_COUNT; i++) {
    let left = Number(samples[i])
    let right = Number(samples[i + SPECTRUM_BAND_COUNT])
    if (!Number.isFinite(left)) left = 0
    if (!Number.isFinite(right)) right = 0
    const raw = Math.max(0, Math.min(1, Math.max(left, right)))
    levels[i] = Math.max(raw, levels[i] * decay)
  }
}

export interface SpectrumPalette {
  darkBar: string
  darkBaseline: string
  darkShadow: string
  paperBar: string
  paperBaseline: string
  paperShadow: string
}

export function spectrumColors(
  light: boolean,
  palette?: SpectrumPalette | null,
): { bars: string; line: string; glow: string } {
  let bars = light ? '#9c6b4f' : '#e7bf8f'
  let line = light ? 'rgba(132, 96, 46, 0.42)' : 'rgba(217, 178, 106, 0.40)'
  let glow = light ? 'rgba(156, 107, 79, 0.22)' : 'rgba(217, 150, 96, 0.55)'
  if (palette) {
    bars = (light ? palette.paperBar : palette.darkBar) || bars
    line = (light ? palette.paperBaseline : palette.darkBaseline) || line
    glow = (light ? palette.paperShadow : palette.darkShadow) || glow
  }
  return { bars, line, glow }
}

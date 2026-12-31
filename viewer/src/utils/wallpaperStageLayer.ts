type SharedGL = WebGLRenderingContext | WebGL2RenderingContext

export type SharedStageContext = {
  gl: SharedGL
  canvas: HTMLCanvasElement
}

export type StageFrame = {
  texture: WebGLTexture
}

type ContextListener = (context: SharedStageContext) => void

let sharedContext: SharedStageContext | null = null
let stageProvider: (() => StageFrame | null) | null = null
const listeners = new Set<ContextListener>()

/** Expose the single Spine WebGL context so the Pixi stage can render into it. */
export function registerSharedStageContext(gl: SharedGL, canvas: HTMLCanvasElement): void {
  if (sharedContext && sharedContext.gl === gl && sharedContext.canvas === canvas) return
  sharedContext = { gl, canvas }
  for (const listener of [...listeners]) listener(sharedContext)
}

export function onSharedStageContext(listener: ContextListener): () => void {
  listeners.add(listener)
  if (sharedContext) listener(sharedContext)
  return () => {
    listeners.delete(listener)
  }
}

export function setStageFrameProvider(provider: (() => StageFrame | null) | null): () => void {
  stageProvider = provider
  return () => {
    if (stageProvider === provider) stageProvider = null
  }
}

export function getStageFrame(): StageFrame | null {
  return stageProvider ? stageProvider() : null
}

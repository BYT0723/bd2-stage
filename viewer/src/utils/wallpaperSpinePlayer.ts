import { ManagedWebGLRenderingContext, SceneRenderer, LoadingScreen, AssetManager, SpinePlayer } from '@esotericsoftware/spine-player'

type WallpaperPlayer = {
  config: {
    alpha?: boolean
    preserveDrawingBuffer?: boolean
    backgroundColor?: string
    fullScreenBackgroundColor?: string
    showLoading?: boolean
    rawDataURIs?: Record<string, string>
    jsonUrl?: string
    binaryUrl?: string
    atlasUrl?: string
    skeleton?: string
    atlas?: string
    scale?: number
    backgroundImage?: { url?: string }
    downloader?: unknown
  }
  dom: HTMLElement
  canvas: HTMLCanvasElement | null
  context: ManagedWebGLRenderingContext | null
  sceneRenderer: SceneRenderer | null
  loadingScreen: LoadingScreen | null
  assetManager: AssetManager | null
  bg: { setFromString(value: string): void }
  bgFullscreen: { setFromString(value: string): void }
  showError(message: string, error?: unknown): void
}

let installed = false

/**
 * Keep one WebGL canvas/context across SpinePlayer instances and skip MSAA/depth
 * buffers that the 2D wallpaper renderer never uses. The upstream player creates a
 * fresh context for every character, which leaks GPU memory on long sessions.
 */
export function installWallpaperSpinePlayer(): void {
  if (installed || typeof window === 'undefined') return
  installed = true

  const proto = SpinePlayer.prototype as unknown as { initialize(this: WallpaperPlayer): void }
  proto.initialize = function initializeWallpaper(this: WallpaperPlayer): void {
    const config = this.config
    const dom = this.dom

    if (!config.alpha) {
      const hex = config.backgroundColor ?? '000000'
      this.dom.style.backgroundColor = (hex.charAt(0) === '#' ? hex : `#${hex}`).slice(0, 7)
    }

    try {
      let canvas = dom.querySelector('canvas.spine-player-canvas') as HTMLCanvasElement | null
      if (!canvas) throw new Error('Spine player canvas not found')
      const holder = window as unknown as { __bd2SpineCanvas?: HTMLCanvasElement }
      const shared = holder.__bd2SpineCanvas
      if (shared && shared !== canvas) {
        shared.className = canvas.className
        shared.setAttribute('style', canvas.getAttribute('style') || 'display:block;width:100%;height:100%')
        canvas.replaceWith(shared)
        canvas = shared
      } else if (!shared) {
        holder.__bd2SpineCanvas = canvas
      }

      this.canvas = canvas
      this.context = new ManagedWebGLRenderingContext(canvas, {
        alpha: config.alpha,
        preserveDrawingBuffer: config.preserveDrawingBuffer,
        antialias: false,
        depth: false,
      })
      this.sceneRenderer = new SceneRenderer(canvas, this.context, true)
      if (config.showLoading) {
        this.loadingScreen = new LoadingScreen(this.sceneRenderer)
      }
    } catch (error) {
      this.showError(
        'Sorry, your browser does not support WebGL. Please use the latest version of Firefox, Chrome, Edge, or Safari.',
        error,
      )
      return
    }

    this.assetManager = new AssetManager(this.context, '', config.downloader as ConstructorParameters<typeof AssetManager>[2])
    if (config.rawDataURIs) {
      for (const path in config.rawDataURIs) {
        this.assetManager.setRawDataURI(path, config.rawDataURIs[path])
      }
    }
    if (config.jsonUrl) {
      this.assetManager.loadJson(config.jsonUrl)
    } else if (config.binaryUrl) {
      this.assetManager.loadBinary(config.binaryUrl)
    }
    if (config.atlasUrl) {
      this.assetManager.loadTextureAtlas(config.atlasUrl)
    }
    if (config.backgroundImage?.url) {
      this.assetManager.loadTexture(config.backgroundImage.url)
    }

    this.bg.setFromString(config.backgroundColor ?? '000000')
    this.bgFullscreen.setFromString(config.fullScreenBackgroundColor ?? config.backgroundColor ?? '000000')
  }
}

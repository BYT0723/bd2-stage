import { ManagedWebGLRenderingContext, SceneRenderer, LoadingScreen, AssetManager, SpinePlayer } from '@esotericsoftware/spine-player'
import { WallpaperCompositor } from '@/utils/wallpaperCompositor'
import { registerSharedStageContext } from '@/utils/wallpaperStageLayer'
import { isCarouselTransitionActive } from '@/utils/wallpaperCarouselLayer'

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
  skeleton?: unknown
  disposed?: boolean
  error?: boolean
  showError(message: string, error?: unknown): void
}

type WallpaperPlayerPrototype = {
  initialize(this: WallpaperPlayer): void
  drawFrame(this: WallpaperPlayer, requestNextFrame?: boolean): void
  dispose(this: WallpaperPlayer): void
}

let installed = false
const compositors = new WeakMap<object, WallpaperCompositor>()

/**
 * Keep one WebGL canvas/context across SpinePlayer instances and skip MSAA/depth
 * buffers that the 2D wallpaper renderer never uses. The upstream player creates a
 * fresh context for every character, which leaks GPU memory on long sessions.
 */
export function captureWallpaperCarouselScene(player: unknown): void {
  if (!player) return
  compositors.get(player as object)?.captureCarouselScene()
}

export function installWallpaperSpinePlayer(): void {
  if (installed || typeof window === 'undefined') return
  installed = true

  const proto = SpinePlayer.prototype as unknown as WallpaperPlayerPrototype
  const originalDrawFrame = proto.drawFrame
  const originalDispose = proto.dispose

  proto.drawFrame = function drawFrameWallpaper(this: WallpaperPlayer, requestNextFrame?: boolean): void {
    const context = this.context
    const renderer = this.sceneRenderer
    if (this.disposed || this.error || (!this.skeleton && !isCarouselTransitionActive()) || !context || !renderer || !this.canvas) {
      originalDrawFrame.call(this, requestNextFrame)
      return
    }
    const key = this as unknown as object
    let compositor = compositors.get(key)
    if (!compositor) {
      try {
        compositor = new WallpaperCompositor(
          context.gl as WebGLRenderingContext | WebGL2RenderingContext,
          this.canvas,
        )
        compositors.set(key, compositor)
      } catch (error) {
        console.warn('[bd2-stage] WebGL reflection compositor unavailable', error)
        originalDrawFrame.call(this, requestNextFrame)
        return
      }
    }
    if (!compositor.beginFrame(renderer)) {
      originalDrawFrame.call(this, requestNextFrame)
      return
    }
    let finished = false
    try {
      originalDrawFrame.call(this, requestNextFrame)
      finished = true
    } finally {
      if (finished) compositor.endFrame()
      else compositor.abortFrame()
    }
  }

  proto.dispose = function disposeWallpaper(this: WallpaperPlayer): void {
    const key = this as unknown as object
    const compositor = compositors.get(key)
    if (compositor) {
      compositors.delete(key)
      compositor.dispose()
    }
    const canvas = this.canvas
    if (!canvas) {
      originalDispose.call(this)
      return
    }
    // Upstream dispose zeroes canvas.width/height, which wipes the shared
    // WebGL drawing buffer (stage included) during a character switch. Shadow
    // the attributes for this call so the backing store stays intact.
    const width = canvas.width
    const height = canvas.height
    Object.defineProperty(canvas, 'width', { configurable: true, writable: true, value: width })
    Object.defineProperty(canvas, 'height', { configurable: true, writable: true, value: height })
    try {
      originalDispose.call(this)
    } finally {
      delete (canvas as unknown as Record<string, unknown>).width
      delete (canvas as unknown as Record<string, unknown>).height
    }
  }

  proto.initialize = function initializeWallpaper(this: WallpaperPlayer): void {
    const config = this.config
    const dom = this.dom

    if (!config.alpha) {
      const hex = config.backgroundColor ?? '000000'
      this.dom.style.backgroundColor = (hex.charAt(0) === '#' ? hex : `#${hex}`).slice(0, 7)
    }

    try {
      const generated = dom.querySelector('canvas.spine-player-canvas') as HTMLCanvasElement | null
      if (!generated) throw new Error('Spine player canvas not found')
      const holder = window as unknown as { __bd2SpineCanvas?: HTMLCanvasElement }
      const shared = holder.__bd2SpineCanvas ?? generated
      holder.__bd2SpineCanvas = shared

      // Keep the shared canvas in a stable host outside the disposable player DOM,
      // so replacing a SpinePlayer never detaches it from the page and flashes.
      const containerEl = dom.parentElement
      const root = containerEl?.parentElement
      let host = root?.querySelector<HTMLElement>('[data-bd2-spine-host]') ?? null
      if (!host && root && containerEl) {
        host = document.createElement('div')
        host.setAttribute('data-bd2-spine-host', '')
        host.className = 'absolute inset-0 z-10 pointer-events-none'
        root.insertBefore(host, containerEl)
      }
      shared.className = generated.className || 'spine-player-canvas'
      shared.setAttribute('style', generated.getAttribute('style') || 'display:block;width:100%;height:100%')
      if (generated !== shared) generated.remove()
      if (host && shared.parentElement !== host) host.appendChild(shared)
      const canvas = shared

      this.canvas = canvas
      this.context = new ManagedWebGLRenderingContext(canvas, {
        alpha: config.alpha,
        preserveDrawingBuffer: config.preserveDrawingBuffer,
        antialias: false,
        depth: false,
        stencil: true,
      })
      registerSharedStageContext(
        this.context.gl as WebGLRenderingContext | WebGL2RenderingContext,
        canvas,
      )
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

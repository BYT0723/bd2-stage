import type { SceneRenderer } from '@esotericsoftware/spine-player'
import { useCharacterStore } from '@/stores/characterStore'
import { GLASS_HUD, GLASS_PANEL, glassRegionFromRect, type GlassRegion } from '@/utils/wallpaperGlass'
import { resolveStageTheme } from '@/utils/wallpaperStage'
import { getStageFrame } from '@/utils/wallpaperStageLayer'
import { CAROUSEL_IN_MS, carouselInCard, carouselOutCard } from '@/utils/wallpaperCarousel'
import {
  endCarouselTransition,
  getCarouselSnapshot,
  getCarouselTransition,
  isCarouselTransitionActive,
  releaseCarouselSnapshot,
  setCarouselSnapshot,
} from '@/utils/wallpaperCarouselLayer'
import {
  REFLECTION_DELAY,
  REFLECTION_FPS_TOLERANCE,
  REFLECTION_RETRIES,
  REFLECTION_RETRY_DELAY,
  REFLECTION_STRIP,
  findFootRowFromAlpha,
  reflectionGeometry,
  reflectionLiveCadence,
  reflectionSampleSize,
  reflectionThemeStyle,
} from '@/utils/wallpaperReflection'

type GL = WebGLRenderingContext | WebGL2RenderingContext

type Target = {
  framebuffer: WebGLFramebuffer
  texture: WebGLTexture
  width: number
  height: number
}

type UniformMap = Record<string, WebGLUniformLocation | null>

type ProgramInfo = {
  program: WebGLProgram
  attrib: number
  uniforms: UniformMap
}

const VERTEX_QUAD = new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1])

const STRIP_BODY = `
uniform sampler2D uScene;
uniform float uFootNorm;
uniform float uStripNorm;
void main() {
  vec2 sceneUv = vec2(vUv.x, (1.0 - uFootNorm) + vUv.y * uStripNorm);
  fragColor = texture2D(uScene, sceneUv);
}
`

const COMPOSITE_BODY = `
uniform sampler2D uScene;
uniform sampler2D uReflection;
uniform sampler2D uStage;
uniform float uReflectionEnabled;
uniform float uStageEnabled;
uniform float uFootNorm;
uniform float uStripNorm;
uniform float uOpacity;
uniform float uSaturate;
uniform float uCarouselActive;
uniform sampler2D uCarousel;
uniform vec3 uCarouselOldTransform;
uniform vec3 uCarouselNewTransform;
uniform vec4 uCarouselOldParams;
uniform vec4 uCarouselNewParams;
uniform vec2 uBlurUv;
uniform vec2 uViewportCss;
uniform vec4 uGlass0Rect;
uniform vec2 uGlass0Step;
uniform vec3 uGlass0Params;
uniform vec4 uGlass1Rect;
uniform vec2 uGlass1Step;
uniform vec3 uGlass1Params;

vec4 reflectionSample(vec2 uv) {
  vec2 stepUv = uBlurUv;
  vec2 lo = vec2(0.0);
  vec2 hi = vec2(1.0);
  vec4 color =
    texture2D(uReflection, clamp(uv + vec2(-stepUv.x, -stepUv.y), lo, hi)) +
    2.0 * texture2D(uReflection, clamp(uv + vec2(0.0, -stepUv.y), lo, hi)) +
    texture2D(uReflection, clamp(uv + vec2(stepUv.x, -stepUv.y), lo, hi)) +
    2.0 * texture2D(uReflection, clamp(uv + vec2(-stepUv.x, 0.0), lo, hi)) +
    4.0 * texture2D(uReflection, clamp(uv, lo, hi)) +
    2.0 * texture2D(uReflection, clamp(uv + vec2(stepUv.x, 0.0), lo, hi)) +
    texture2D(uReflection, clamp(uv + vec2(-stepUv.x, stepUv.y), lo, hi)) +
    2.0 * texture2D(uReflection, clamp(uv + vec2(0.0, stepUv.y), lo, hi)) +
    texture2D(uReflection, clamp(uv + vec2(stepUv.x, stepUv.y), lo, hi));
  return color * 0.0625;
}

vec4 carouselCard(sampler2D tex, vec3 transform, vec4 params, vec2 uv) {
  vec2 origin = vec2(0.52, 0.58);
  vec2 screen = vec2(uv.x, 1.0 - uv.y);
  vec2 source = origin + (screen - origin - transform.xy) / max(transform.z, 0.0001);
  if (source.x < 0.0 || source.x > 1.0 || source.y < 0.0 || source.y > 1.0) return vec4(0.0);
  vec4 card = texture2D(tex, vec2(source.x, 1.0 - source.y));
  return vec4(card.rgb * params.y * params.x, card.a * params.x);
}

vec4 overCard(vec4 top, vec4 bottom) {
  return vec4(
    top.rgb + bottom.rgb * (1.0 - top.a),
    top.a + bottom.a * (1.0 - top.a)
  );
}

vec4 composePixel(vec2 uv) {
  vec4 stage = uStageEnabled > 0.5 ? texture2D(uStage, vec2(uv.x, 1.0 - uv.y)) : vec4(0.0);
  if (uCarouselActive > 0.5) {
    vec4 base = stage;
    if (uCarouselNewParams.z > 0.5) {
      base = overCard(carouselCard(uScene, uCarouselNewTransform, uCarouselNewParams, uv), base);
    }
    if (uCarouselOldParams.z > 0.5) {
      base = overCard(carouselCard(uCarousel, uCarouselOldTransform, uCarouselOldParams, uv), base);
    }
    return base;
  }
  vec4 scene = texture2D(uScene, uv);
  vec4 reflection = vec4(0.0);
  float yTop = 1.0 - uv.y;
  if (uReflectionEnabled > 0.5 && yTop >= uFootNorm && yTop <= uFootNorm + uStripNorm) {
    float t = (yTop - uFootNorm) / max(uStripNorm, 0.00001);
    vec4 sampled = reflectionSample(vec2(uv.x, t));
    float alpha = sampled.a;
    vec3 color = alpha > 0.0001 ? sampled.rgb / alpha : vec3(0.0);
    float luma = dot(color, vec3(0.299, 0.587, 0.114));
    color = mix(vec3(luma), color, uSaturate);
    float fadedAlpha = alpha * uOpacity;
    reflection = vec4(color * fadedAlpha, fadedAlpha);
  }
  vec4 reflectionOverStage = vec4(
    reflection.rgb + stage.rgb * (1.0 - reflection.a),
    reflection.a + stage.a * (1.0 - reflection.a)
  );
  vec3 blended = scene.rgb + reflectionOverStage.rgb * (1.0 - scene.a);
  float alpha = scene.a + reflectionOverStage.a * (1.0 - scene.a);
  return vec4(blended, alpha);
}

vec4 blurComposite(vec2 uv, vec2 stepUv) {
  vec2 lo = vec2(0.0);
  vec2 hi = vec2(1.0);
  vec4 sum = composePixel(uv) * 4.0;
  sum += composePixel(clamp(uv + vec2(-stepUv.x, 0.0), lo, hi)) * 2.0;
  sum += composePixel(clamp(uv + vec2(stepUv.x, 0.0), lo, hi)) * 2.0;
  sum += composePixel(clamp(uv + vec2(0.0, -stepUv.y), lo, hi)) * 2.0;
  sum += composePixel(clamp(uv + vec2(0.0, stepUv.y), lo, hi)) * 2.0;
  sum += composePixel(clamp(uv + vec2(-stepUv.x, -stepUv.y), lo, hi));
  sum += composePixel(clamp(uv + vec2(stepUv.x, -stepUv.y), lo, hi));
  sum += composePixel(clamp(uv + vec2(-stepUv.x, stepUv.y), lo, hi));
  sum += composePixel(clamp(uv + vec2(stepUv.x, stepUv.y), lo, hi));
  return sum * 0.0625;
}

vec4 applySaturation(vec4 color, float amount) {
  float alpha = color.a;
  if (alpha <= 0.0001) return color;
  vec3 rgb = color.rgb / alpha;
  float luma = dot(rgb, vec3(0.299, 0.587, 0.114));
  rgb = mix(vec3(luma), rgb, amount);
  return vec4(rgb * alpha, alpha);
}

float roundedRectMask(vec2 p, vec4 rect, float radius) {
  vec2 center = 0.5 * (rect.xy + rect.zw);
  vec2 halfSize = 0.5 * (rect.zw - rect.xy);
  float clampedRadius = min(radius, min(halfSize.x, halfSize.y));
  vec2 q = abs(p - center) - halfSize + vec2(clampedRadius);
  float distance = min(max(q.x, q.y), 0.0) + length(max(q, vec2(0.0))) - clampedRadius;
  return 1.0 - smoothstep(-0.75, 0.75, distance);
}

vec4 applyGlass(vec4 base, vec2 uv, vec2 pixel, vec4 rect, vec2 stepUv, vec3 params) {
  if (params.z < 0.5) return base;
  float mask = roundedRectMask(pixel, rect, params.x);
  if (mask <= 0.0) return base;
  vec4 blurred = applySaturation(blurComposite(uv, stepUv), params.y);
  return mix(base, blurred, mask);
}

void main() {
  vec4 color = composePixel(vUv);
  vec2 pixel = vec2(vUv.x * uViewportCss.x, (1.0 - vUv.y) * uViewportCss.y);
  color = applyGlass(color, vUv, pixel, uGlass0Rect, uGlass0Step, uGlass0Params);
  color = applyGlass(color, vUv, pixel, uGlass1Rect, uGlass1Step, uGlass1Params);
  fragColor = color;
}
`

export class WallpaperCompositor {
  private readonly gl: GL
  private readonly canvas: HTMLCanvasElement
  private readonly isWebGL2: boolean
  private readonly prefersLightQuery: MediaQueryList | null
  private readonly reducedMotionQuery: MediaQueryList | null
  private readonly onContextRestored = () => {
    this.resourcesDirty = true
  }

  private quadBuffer: WebGLBuffer | null = null
  private stripProgram: ProgramInfo | null = null
  private compositeProgram: ProgramInfo | null = null
  private fallbackTexture: WebGLTexture | null = null
  private scene: Target | null = null
  private reflection: Target | null = null
  private width = 0
  private height = 0
  private geometryReady = false
  private geometryFailed = false
  private captureAttempts = 0
  private nextCaptureAt = 0
  private geometry: { footNorm: number; stripNorm: number; stripHeight: number } | null = null
  private reflectionHasFrame = false
  private reflectionFps = 0
  private lastReflectAt = 0
  private resourcesDirty = true
  private unavailable = false
  private warned = false
  private store: ReturnType<typeof useCharacterStore> | null = null
  private disposed = false

  constructor(gl: GL, canvas: HTMLCanvasElement) {
    this.gl = gl
    this.canvas = canvas
    this.isWebGL2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext
    this.prefersLightQuery = typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia('(prefers-color-scheme: light)')
      : null
    this.reducedMotionQuery = typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia('(prefers-reduced-motion: reduce)')
      : null
    try {
      canvas.setAttribute('data-bd2-reflection', 'webgl')
      canvas.addEventListener('webglcontextrestored', this.onContextRestored)
      this.ensureResources()
      this.syncTargets(performance.now())
    } catch (error) {
      this.unavailable = true
      this.warnOnce(error)
    }
  }

  beginFrame(renderer: SceneRenderer, now = performance.now()): boolean {
    const gl = this.gl
    if (this.disposed || this.unavailable || gl.isContextLost()) return false
    try {
      if (this.resourcesDirty) {
        this.recreateResources()
        if (this.unavailable) return false
      }
      renderer.resize(1)
      if (!this.ensureSceneTarget(now)) return false
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene!.framebuffer)
      gl.viewport(0, 0, this.width, this.height)
      return true
    } catch (error) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      this.warnOnce(error)
      return false
    }
  }

  endFrame(now = performance.now()): void {
    const gl = this.gl
    const scene = this.scene
    if (this.disposed || this.unavailable || !scene || gl.isContextLost()) return
    try {
      gl.bindFramebuffer(gl.FRAMEBUFFER, scene.framebuffer)
      if (!isCarouselTransitionActive()) {
        this.updateGeometry(now)
        this.updateReflection(now)
      }
      this.drawComposite(now)
    } catch (error) {
      this.warnOnce(error)
    } finally {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      gl.activeTexture(gl.TEXTURE0)
      gl.bindTexture(gl.TEXTURE_2D, null)
    }
  }

  abortFrame(): void {
    if (this.gl.isContextLost()) return
    this.gl.bindFramebuffer(this.gl.FRAMEBUFFER, null)
  }

  captureCarouselScene(): void {
    const gl = this.gl
    const strip = this.stripProgram
    const scene = this.scene
    if (!strip || !scene || this.disposed || this.unavailable || gl.isContextLost()) return
    if (!isCarouselTransitionActive()) return
    let target: Target | null = null
    let transferred = false
    try {
      target = this.createTarget(this.width, this.height)
      gl.bindFramebuffer(gl.FRAMEBUFFER, target.framebuffer)
      gl.viewport(0, 0, target.width, target.height)
      gl.disable(gl.BLEND)
      gl.disable(gl.DEPTH_TEST)
      gl.disable(gl.SCISSOR_TEST)
      gl.colorMask(true, true, true, true)
      gl.useProgram(strip.program)
      this.drawTarget(strip, scene.texture, 1, 1)
      setCarouselSnapshot({ gl, framebuffer: target.framebuffer, texture: target.texture })
      transferred = true
    } catch {
      // Keep the normal scene path if the snapshot cannot be allocated.
    } finally {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      gl.activeTexture(gl.TEXTURE0)
      gl.bindTexture(gl.TEXTURE_2D, null)
      if (target && !transferred) this.deleteTarget(target)
    }
  }

  dispose(): void {
    this.disposed = true
    this.canvas.removeEventListener('webglcontextrestored', this.onContextRestored)
    try {
      this.deleteTarget(this.reflection)
      this.reflection = null
      this.deleteTarget(this.scene)
      this.scene = null
      this.deleteProgram(this.stripProgram)
      this.deleteProgram(this.compositeProgram)
      this.stripProgram = null
      this.compositeProgram = null
      if (this.fallbackTexture) this.gl.deleteTexture(this.fallbackTexture)
      this.fallbackTexture = null
      if (this.quadBuffer) this.gl.deleteBuffer(this.quadBuffer)
      this.quadBuffer = null
    } catch {
      // Shared WebGL context may already be lost while tearing down.
    }
  }

  private ensureResources(): void {
    if (this.quadBuffer) return
    const gl = this.gl
    const quadBuffer = gl.createBuffer()
    if (!quadBuffer) throw new Error('Unable to create compositor vertex buffer')
    gl.bindBuffer(gl.ARRAY_BUFFER, quadBuffer)
    gl.bufferData(gl.ARRAY_BUFFER, VERTEX_QUAD, gl.STATIC_DRAW)
    gl.bindBuffer(gl.ARRAY_BUFFER, null)
    this.quadBuffer = quadBuffer
    this.stripProgram = this.createProgram(STRIP_BODY, ['uScene', 'uFootNorm', 'uStripNorm'])
    this.compositeProgram = this.createProgram(COMPOSITE_BODY, [
      'uScene',
      'uReflection',
      'uStage',
      'uReflectionEnabled',
      'uStageEnabled',
      'uFootNorm',
      'uStripNorm',
      'uOpacity',
      'uSaturate',
      'uCarouselActive',
      'uCarousel',
      'uCarouselOldTransform',
      'uCarouselNewTransform',
      'uCarouselOldParams',
      'uCarouselNewParams',
      'uBlurUv',
      'uViewportCss',
      'uGlass0Rect',
      'uGlass0Step',
      'uGlass0Params',
      'uGlass1Rect',
      'uGlass1Step',
      'uGlass1Params',
    ])
    this.fallbackTexture = this.createSolidTexture()
    this.resourcesDirty = false
  }

  private recreateResources(): void {
    releaseCarouselSnapshot()
    this.deleteTarget(this.reflection)
    this.reflection = null
    this.deleteTarget(this.scene)
    this.scene = null
    this.deleteProgram(this.stripProgram)
    this.deleteProgram(this.compositeProgram)
    this.stripProgram = null
    this.compositeProgram = null
    if (this.fallbackTexture) this.gl.deleteTexture(this.fallbackTexture)
    this.fallbackTexture = null
    if (this.quadBuffer) this.gl.deleteBuffer(this.quadBuffer)
    this.quadBuffer = null
    this.width = 0
    this.height = 0
    this.geometryReady = false
    this.geometryFailed = false
    this.geometry = null
    this.reflectionHasFrame = false
    this.resourcesDirty = false
    try {
      this.ensureResources()
    } catch (error) {
      this.unavailable = true
      this.warnOnce(error)
    }
  }

  private createProgram(fragmentBody: string, uniforms: string[]): ProgramInfo {
    const gl = this.gl
    const version = this.isWebGL2 ? '#version 300 es\n' : ''
    const fragmentHeader = this.isWebGL2
      ? 'precision mediump float;\nin vec2 vUv;\nout vec4 fragColor;\n#define texture2D texture\n'
      : 'precision mediump float;\nvarying vec2 vUv;\n#define fragColor gl_FragColor\n'
    const vertexSource = this.isWebGL2
      ? `${version}in vec2 aPos;\nout vec2 vUv;\nvoid main() {\n  vUv = aPos * 0.5 + 0.5;\n  gl_Position = vec4(aPos, 0.0, 1.0);\n}`
      : `attribute vec2 aPos;\nvarying vec2 vUv;\nvoid main() {\n  vUv = aPos * 0.5 + 0.5;\n  gl_Position = vec4(aPos, 0.0, 1.0);\n}`
    const fragmentSource = `${version}${fragmentHeader}${fragmentBody}`
    const vertexShader = this.compileShader(gl.VERTEX_SHADER, vertexSource)
    const fragmentShader = this.compileShader(gl.FRAGMENT_SHADER, fragmentSource)
    const program = gl.createProgram()
    if (!program) throw new Error('Unable to create compositor shader program')
    gl.attachShader(program, vertexShader)
    gl.attachShader(program, fragmentShader)
    gl.linkProgram(program)
    gl.deleteShader(vertexShader)
    gl.deleteShader(fragmentShader)
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      const log = gl.getProgramInfoLog(program) || 'unknown link error'
      gl.deleteProgram(program)
      throw new Error(`Compositor shader link failed: ${log}`)
    }
    const uniformMap: UniformMap = {}
    for (const name of uniforms) {
      uniformMap[name] = gl.getUniformLocation(program, name)
    }
    return {
      program,
      attrib: gl.getAttribLocation(program, 'aPos'),
      uniforms: uniformMap,
    }
  }

  private compileShader(type: number, source: string): WebGLShader {
    const gl = this.gl
    const shader = gl.createShader(type)
    if (!shader) throw new Error('Unable to create compositor shader')
    gl.shaderSource(shader, source)
    gl.compileShader(shader)
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const log = gl.getShaderInfoLog(shader) || 'unknown compile error'
      gl.deleteShader(shader)
      throw new Error(`Compositor shader compile failed: ${log}`)
    }
    return shader
  }

  private createSolidTexture(): WebGLTexture {
    const gl = this.gl
    const texture = gl.createTexture()
    if (!texture) throw new Error('Unable to create fallback texture')
    gl.bindTexture(gl.TEXTURE_2D, texture)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4))
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    gl.bindTexture(gl.TEXTURE_2D, null)
    return texture
  }

  private createTarget(width: number, height: number): Target {
    const gl = this.gl
    const texture = gl.createTexture()
    const framebuffer = gl.createFramebuffer()
    if (!texture || !framebuffer) {
      if (texture) gl.deleteTexture(texture)
      if (framebuffer) gl.deleteFramebuffer(framebuffer)
      throw new Error('Unable to allocate compositor framebuffer')
    }
    gl.bindTexture(gl.TEXTURE_2D, texture)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, null)
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer)
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0)
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      gl.bindTexture(gl.TEXTURE_2D, null)
      gl.deleteFramebuffer(framebuffer)
      gl.deleteTexture(texture)
      throw new Error('Compositor framebuffer incomplete')
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null)
    gl.bindTexture(gl.TEXTURE_2D, null)
    return { framebuffer, texture, width, height }
  }

  private deleteTarget(target: Target | null): void {
    if (!target) return
    this.gl.deleteFramebuffer(target.framebuffer)
    this.gl.deleteTexture(target.texture)
  }

  private deleteProgram(info: ProgramInfo | null): void {
    if (info) this.gl.deleteProgram(info.program)
  }

  private ensureSceneTarget(now: number): boolean {
    const width = this.canvas.width | 0
    const height = this.canvas.height | 0
    if (width <= 0 || height <= 0) return false
    if (this.scene && this.width === width && this.height === height) return true
    this.deleteTarget(this.scene)
    this.scene = null
    this.width = width
    this.height = height
    this.scene = this.createTarget(width, height)
    this.resetGeometry(now)
    return true
  }

  private syncTargets(now: number): void {
    if (this.canvas.width > 0 && this.canvas.height > 0) {
      this.ensureSceneTarget(now)
    }
  }

  private resetGeometry(now: number): void {
    this.deleteTarget(this.reflection)
    this.reflection = null
    this.geometry = null
    this.geometryReady = false
    this.geometryFailed = false
    this.captureAttempts = 0
    this.nextCaptureAt = now + REFLECTION_DELAY
    this.reflectionHasFrame = false
    this.lastReflectAt = 0
  }

  private failGeometry(now: number): void {
    this.deleteTarget(this.reflection)
    this.reflection = null
    this.reflectionHasFrame = false
    if (this.captureAttempts >= REFLECTION_RETRIES) {
      this.geometryFailed = true
      return
    }
    this.captureAttempts++
    this.nextCaptureAt = now + REFLECTION_RETRY_DELAY
  }

  private updateGeometry(now: number): void {
    if (this.reducedMotion()) return
    if (this.geometryReady || this.geometryFailed || now < this.nextCaptureAt) return
    if (!this.scene) return
    const gl = this.gl
    const strip = this.stripProgram
    if (!strip) return
    const size = reflectionSampleSize(this.width, this.height)
    let sample: Target | null = null
    try {
      sample = this.createTarget(size.width, size.height)
      gl.bindFramebuffer(gl.FRAMEBUFFER, sample.framebuffer)
      gl.viewport(0, 0, size.width, size.height)
      gl.disable(gl.BLEND)
      gl.disable(gl.DEPTH_TEST)
      gl.disable(gl.SCISSOR_TEST)
      gl.colorMask(true, true, true, true)
      gl.useProgram(strip.program)
      this.drawTarget(strip, this.scene.texture, 1, 1)
      const data = new Uint8Array(size.width * size.height * 4)
      gl.readPixels(0, 0, size.width, size.height, gl.RGBA, gl.UNSIGNED_BYTE, data)
      const foot = findFootRowFromAlpha(data, size.width, size.height, true)
      const geometry = reflectionGeometry(foot, size.height)
      if (!geometry) {
        this.failGeometry(now)
        return
      }
      this.deleteTarget(this.reflection)
      this.reflection = null
      this.reflection = this.createTarget(size.width, geometry.stripHeight)
      this.geometry = geometry
      this.geometryReady = true
      this.geometryFailed = false
      this.captureAttempts = 0
      this.reflectionHasFrame = false
      this.lastReflectAt = 0
    } catch {
      this.failGeometry(now)
    } finally {
      this.deleteTarget(sample)
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene?.framebuffer ?? null)
    }
  }

  private updateReflection(now: number): void {
    if (this.reducedMotion()) {
      this.reflectionHasFrame = false
      return
    }
    if (!this.geometry || !this.geometryReady || !this.reflection || !this.scene) return
    if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return
    const fpsValue = this.getStore().reflectionFps
    const fps = fpsValue === 15 || fpsValue === 30 || fpsValue === 60 ? fpsValue : 30
    if (fps !== this.reflectionFps) {
      this.reflectionFps = fps
      this.lastReflectAt = 0
    }
    if (!this.reflectionHasFrame) {
      this.renderReflection()
      this.reflectionHasFrame = true
      this.lastReflectAt = now
      return
    }
    if (!this.lastReflectAt || now - this.lastReflectAt > 1000) {
      this.lastReflectAt = now
      return
    }
    const cadence = reflectionLiveCadence({
      elapsed: now - this.lastReflectAt,
      interval: 1000 / fps,
      tolerance: REFLECTION_FPS_TOLERANCE,
    })
    if (!cadence.due) return
    this.lastReflectAt += cadence.advance
    this.renderReflection()
  }

  private renderReflection(): void {
    const gl = this.gl
    const strip = this.stripProgram
    const scene = this.scene
    const reflection = this.reflection
    const geometry = this.geometry
    if (!strip || !scene || !reflection || !geometry) return
    gl.bindFramebuffer(gl.FRAMEBUFFER, reflection.framebuffer)
    gl.viewport(0, 0, reflection.width, reflection.height)
    gl.disable(gl.BLEND)
    gl.disable(gl.DEPTH_TEST)
    gl.disable(gl.SCISSOR_TEST)
    gl.colorMask(true, true, true, true)
    gl.useProgram(strip.program)
    this.drawTarget(strip, scene.texture, geometry.footNorm, geometry.stripNorm)
  }

  private drawTarget(info: ProgramInfo, texture: WebGLTexture, footNorm: number, stripNorm: number): void {
    const gl = this.gl
    gl.disable(gl.CULL_FACE)
    gl.disable(gl.STENCIL_TEST)
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D, texture)
    gl.uniform1i(info.uniforms.uScene, 0)
    gl.uniform1f(info.uniforms.uFootNorm, footNorm)
    gl.uniform1f(info.uniforms.uStripNorm, stripNorm)
    this.bindQuad(info.attrib)
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    this.unbindQuad(info.attrib)
  }

  private drawComposite(now: number): void {
    const gl = this.gl
    const composite = this.compositeProgram
    const scene = this.scene
    if (!composite || !scene || !this.fallbackTexture) return
    const store = this.getStore()
    const reduced = this.reducedMotion()
    const geometry = this.geometry
    const style = reflectionThemeStyle(resolveStageTheme(store.stageTheme ?? 'auto', !!this.prefersLightQuery?.matches))
    const displayWidth = Math.max(1, this.canvas.clientWidth || this.width)
    const displayHeight = Math.max(1, this.canvas.clientHeight || this.height)
    let carouselActive = isCarouselTransitionActive()
    let transition: ReturnType<typeof getCarouselTransition> | null = null
    if (carouselActive) {
      transition = getCarouselTransition()
      if (transition.inStart !== null && now - transition.inStart >= CAROUSEL_IN_MS) {
        endCarouselTransition()
        carouselActive = false
        transition = null
      }
    }
    const snapshot = carouselActive ? getCarouselSnapshot() : null
    const oldCard = transition && snapshot
      ? carouselOutCard(transition.direction, now - transition.outStart)
      : null
    const newCard = transition && transition.inStart !== null
      ? carouselInCard(transition.direction, now - transition.inStart)
      : null
    const useReflection = !!geometry && this.geometryReady && !!this.reflection && this.reflectionHasFrame && !reduced && !carouselActive
    const stripNorm = geometry?.stripNorm ?? REFLECTION_STRIP
    const stripDisplayHeight = Math.max(1, displayHeight * stripNorm)
    const blurUvX = style.blurPx / displayWidth
    const blurUvY = style.blurPx / stripDisplayHeight
    gl.bindFramebuffer(gl.FRAMEBUFFER, null)
    gl.viewport(0, 0, this.width, this.height)
    gl.disable(gl.BLEND)
    gl.disable(gl.DEPTH_TEST)
    gl.disable(gl.SCISSOR_TEST)
    gl.disable(gl.CULL_FACE)
    gl.disable(gl.STENCIL_TEST)
    gl.colorMask(true, true, true, true)
    gl.useProgram(composite.program)
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D, scene.texture)
    gl.uniform1i(composite.uniforms.uScene, 0)
    gl.activeTexture(gl.TEXTURE1)
    gl.bindTexture(gl.TEXTURE_2D, useReflection ? this.reflection!.texture : this.fallbackTexture)
    gl.uniform1i(composite.uniforms.uReflection, 1)
    gl.uniform1f(composite.uniforms.uReflectionEnabled, useReflection ? 1 : 0)
    const stageFrame = getStageFrame()
    gl.activeTexture(gl.TEXTURE2)
    gl.bindTexture(gl.TEXTURE_2D, stageFrame?.texture ?? this.fallbackTexture)
    gl.uniform1i(composite.uniforms.uStage, 2)
    gl.uniform1f(composite.uniforms.uStageEnabled, stageFrame ? 1 : 0)
    gl.activeTexture(gl.TEXTURE3)
    gl.bindTexture(gl.TEXTURE_2D, snapshot?.texture ?? this.fallbackTexture)
    gl.uniform1i(composite.uniforms.uCarousel, 3)
    gl.uniform1f(composite.uniforms.uCarouselActive, carouselActive ? 1 : 0)
    gl.uniform3f(composite.uniforms.uCarouselOldTransform, oldCard?.offsetX ?? 0, 0, oldCard?.scale ?? 1)
    gl.uniform3f(composite.uniforms.uCarouselNewTransform, newCard?.offsetX ?? 0, 0, newCard?.scale ?? 1)
    gl.uniform4f(composite.uniforms.uCarouselOldParams, oldCard?.opacity ?? 0, oldCard?.brightness ?? 1, oldCard ? 1 : 0, 0)
    gl.uniform4f(composite.uniforms.uCarouselNewParams, newCard?.opacity ?? 0, newCard?.brightness ?? 1, newCard ? 1 : 0, 0)
    gl.uniform1f(composite.uniforms.uFootNorm, geometry?.footNorm ?? 0)
    gl.uniform1f(composite.uniforms.uStripNorm, geometry?.stripNorm ?? 1)
    gl.uniform1f(composite.uniforms.uOpacity, style.opacity)
    gl.uniform1f(composite.uniforms.uSaturate, style.saturate)
    gl.uniform2f(composite.uniforms.uBlurUv, blurUvX, blurUvY)
    gl.uniform2f(composite.uniforms.uViewportCss, displayWidth, displayHeight)
    const glass = this.collectGlassRegions(displayWidth, displayHeight)
    this.applyGlassUniform(composite, 0, glass[0])
    this.applyGlassUniform(composite, 1, glass[1])
    this.bindQuad(composite.attrib)
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    this.unbindQuad(composite.attrib)
    gl.activeTexture(gl.TEXTURE3)
    gl.bindTexture(gl.TEXTURE_2D, null)
    gl.activeTexture(gl.TEXTURE2)
    gl.bindTexture(gl.TEXTURE_2D, null)
    gl.activeTexture(gl.TEXTURE1)
    gl.bindTexture(gl.TEXTURE_2D, null)
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D, null)
  }

  private collectGlassRegions(displayWidth: number, displayHeight: number): GlassRegion[] {
    if (typeof document === 'undefined') return []
    const store = this.getStore()
    const candidates: Array<[string, typeof GLASS_PANEL]> = []
    if (store.controlsPanelOpen) candidates.push(['.wc-panel', GLASS_PANEL])
    if (store.hudVisible) candidates.push(['.bd2-now-playing', GLASS_HUD])
    if (!candidates.length) return []
    const visible: Array<{ rect: DOMRect; config: typeof GLASS_PANEL }> = []
    for (const [selector, config] of candidates) {
      const element = document.querySelector<HTMLElement>(selector)
      if (!element) continue
      const rect = element.getBoundingClientRect()
      if (rect.width <= 0 || rect.height <= 0) continue
      visible.push({ rect, config })
    }
    if (!visible.length) return []
    const canvasRect = this.canvas.getBoundingClientRect()
    const regions: GlassRegion[] = []
    for (const { rect, config } of visible) {
      const region = glassRegionFromRect(rect, canvasRect, displayWidth, displayHeight, config)
      if (region) regions.push(region)
    }
    return regions.slice(0, 2)
  }

  private applyGlassUniform(composite: ProgramInfo, index: number, region: GlassRegion | undefined): void {
    const gl = this.gl
    const suffix = index === 0 ? '0' : '1'
    gl.uniform4f(
      composite.uniforms[`uGlass${suffix}Rect`],
      region?.left ?? 0,
      region?.top ?? 0,
      region?.right ?? 0,
      region?.bottom ?? 0,
    )
    gl.uniform2f(
      composite.uniforms[`uGlass${suffix}Step`],
      region?.stepX ?? 0,
      region?.stepY ?? 0,
    )
    gl.uniform3f(
      composite.uniforms[`uGlass${suffix}Params`],
      region?.radiusPx ?? 0,
      region?.saturate ?? 1,
      region ? 1 : 0,
    )
  }

  private bindQuad(attrib: number): void {
    const gl = this.gl
    if (attrib < 0 || !this.quadBuffer) return
    gl.bindBuffer(gl.ARRAY_BUFFER, this.quadBuffer)
    gl.enableVertexAttribArray(attrib)
    gl.vertexAttribPointer(attrib, 2, gl.FLOAT, false, 0, 0)
  }

  private unbindQuad(attrib: number): void {
    const gl = this.gl
    if (attrib >= 0) gl.disableVertexAttribArray(attrib)
    gl.bindBuffer(gl.ARRAY_BUFFER, null)
  }

  private getStore(): ReturnType<typeof useCharacterStore> {
    if (!this.store) this.store = useCharacterStore()
    return this.store
  }

  private reducedMotion(): boolean {
    return !!this.reducedMotionQuery?.matches
  }

  private warnOnce(error: unknown): void {
    if (this.warned) return
    this.warned = true
    console.warn('[bd2-stage] WebGL reflection compositor unavailable', error)
  }
}

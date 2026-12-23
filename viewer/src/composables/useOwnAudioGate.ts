const trackedAudio = new Set<HTMLMediaElement>()
let installed = false
let originalPlay: ((this: HTMLMediaElement) => Promise<void>) | null = null

function syncOwnAudioFlag(): boolean {
  for (const el of Array.from(trackedAudio)) {
    if (!el || el.ended || el.paused) trackedAudio.delete(el)
  }
  const active = trackedAudio.size > 0
  if (typeof window !== 'undefined') {
    ;(window as unknown as { __bd2OwnAudioActive?: boolean }).__bd2OwnAudioActive = active
  }
  return active
}

function trackOwnAudio(el: HTMLMediaElement | null | undefined) {
  if (!el) return
  trackedAudio.add(el)
  if (el.dataset.bd2OwnAudioTracked === '1') return
  el.dataset.bd2OwnAudioTracked = '1'
  for (const name of ['play', 'playing', 'pause', 'ended', 'emptied', 'error']) {
    el.addEventListener(name, syncOwnAudioFlag)
  }
}

export function installOwnAudioGate(): () => boolean {
  if (typeof window === 'undefined') return syncOwnAudioFlag
  const proto = window.HTMLMediaElement && window.HTMLMediaElement.prototype
  if (!proto || typeof proto.play !== 'function' || installed) return syncOwnAudioFlag
  installed = true
  originalPlay = proto.play
  ;(window as unknown as { __bd2OwnAudioGateInstalled?: boolean }).__bd2OwnAudioGateInstalled = true
  ;(window as unknown as { __bd2OwnAudioActive?: boolean }).__bd2OwnAudioActive = false
  proto.play = function patchedPlay(this: HTMLMediaElement) {
    const el = this
    try {
      const result = originalPlay!.apply(el, arguments as unknown as [])
      if (!el.paused && !el.ended) {
        trackOwnAudio(el)
        syncOwnAudioFlag()
      }
      if (result && typeof result.then === 'function') {
        result.then(
          () => {
            if (!el.paused && !el.ended) {
              trackOwnAudio(el)
              syncOwnAudioFlag()
            }
          },
          syncOwnAudioFlag,
        )
      }
      return result
    } catch (error) {
      syncOwnAudioFlag()
      throw error
    }
  } as typeof proto.play
  return syncOwnAudioFlag
}

export function isOwnAudioActive(): boolean {
  return typeof window !== 'undefined'
    && !!(window as unknown as { __bd2OwnAudioActive?: boolean }).__bd2OwnAudioActive
}

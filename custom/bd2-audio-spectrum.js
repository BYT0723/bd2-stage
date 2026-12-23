/* bd2-audio-spectrum.js — compact Wallpaper Engine spectrum for the media card.
 * API: https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/visualizer.md
 */
(function () {
  'use strict';

  var API = window.wallpaperRegisterAudioListener;
  if (typeof API !== 'function' || window.__bd2AudioSpectrumInstalled) return;
  window.__bd2AudioSpectrumInstalled = true;

  var BAND_COUNT = 64;
  var DECAY = 0.82;
  var MAX_WIDTH = 320;
  var DEFAULT_HEIGHT = 30;
  var levels = new Array(BAND_COUNT);
  var canvas = null;
  var ctx = null;
  var host = null;
  var width = 0;
  var height = 0;
  var pixelRatio = 1;

  for (var i = 0; i < BAND_COUNT; i++) levels[i] = 0;

  function findHost() {
    return document.querySelector('.bd2-audio-spectrum-slot');
  }

  function ensureStyle() {
    if (document.getElementById('bd2-audio-spectrum-style')) return;
    var style = document.createElement('style');
    style.id = 'bd2-audio-spectrum-style';
    style.textContent =
      '.bd2-audio-spectrum{position:relative;display:block;width:100%;height:100%;' +
      'pointer-events:none}';
    document.head.appendChild(style);
  }

  function resize() {
    if (!canvas || !host) return;
    var rect = host.getBoundingClientRect ? host.getBoundingClientRect() : null;
    var fallbackWidth = Math.max(1, Math.min(MAX_WIDTH, (Number(window.innerWidth) || MAX_WIDTH) - 36));
    width = Math.max(1, Math.min(MAX_WIDTH,
      rect && rect.width || host.clientWidth || fallbackWidth));
    height = Math.max(1, rect && rect.height || host.clientHeight || DEFAULT_HEIGHT);
    pixelRatio = Math.min(Number(window.devicePixelRatio) || 1, 1.25, MAX_WIDTH / width);
    pixelRatio = Math.max(0.5, pixelRatio);
    var backingWidth = Math.round(width * pixelRatio);
    var backingHeight = Math.round(height * pixelRatio);
    if (canvas.width !== backingWidth || canvas.height !== backingHeight) {
      canvas.width = backingWidth;
      canvas.height = backingHeight;
      ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    }
    drawBars(height);
  }

  function ensureCanvas() {
    var nextHost = findHost();
    if (!nextHost) return false;
    ensureStyle();
    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.className = 'bd2-audio-spectrum';
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.cssText = 'display:block;width:100%;height:100%;pointer-events:none';
      ctx = canvas.getContext('2d');
      if (!ctx) { canvas = null; return false; }
    }
    if (host !== nextHost || canvas.parentElement !== nextHost) {
      if (canvas.parentElement && canvas.parentElement.removeChild) {
        canvas.parentElement.removeChild(canvas);
      }
      nextHost.appendChild(canvas);
      host = nextHost;
    }
    if (host.style) host.style.display = 'block';
    resize();
    return true;
  }

  function isLight() {
    if (typeof window.__bd2PaperTheme === 'boolean') return window.__bd2PaperTheme;
    try { return typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-color-scheme: light)').matches; } catch (e) { return false; }
  }

  function drawBars(boxHeight) {
    if (!ctx || !canvas || !width) return;
    var h = boxHeight || canvas.height / pixelRatio;
    var baseline = h * 0.90;
    var left = width * 0.035;
    var span = width - left * 2;
    var step = span / BAND_COUNT;
    var barWidth = Math.max(2, step * 0.48);
    var light = isLight();
    var palette = window.__bd2HudPalette && window.__bd2HudPalette.spectrum;
    var bars = light ? '#9c6b4f' : '#e7bf8f';
    var line = light ? 'rgba(132, 96, 46, 0.42)' : 'rgba(217, 178, 106, 0.40)';
    var glow = light ? 'rgba(156, 107, 79, 0.22)' : 'rgba(217, 150, 96, 0.55)';
    if (palette) {
      bars = (light ? palette.paperBar : palette.darkBar) || bars;
      line = (light ? palette.paperBaseline : palette.darkBaseline) || line;
      glow = (light ? palette.paperShadow : palette.darkShadow) || glow;
    }

    ctx.clearRect(0, 0, width, h);
    ctx.beginPath();
    ctx.moveTo(left, baseline + 1);
    ctx.lineTo(width - left, baseline + 1);
    ctx.strokeStyle = line;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = bars;
    ctx.shadowColor = glow;
    ctx.shadowBlur = Math.min(14, h * 0.12);

    for (var i = 0; i < BAND_COUNT; i++) {
      var barHeight = 2 + levels[i] * h * 0.78;
      var x = left + i * step + (step - barWidth) / 2;
      var y = baseline - barHeight;
      if (typeof ctx.roundRect === 'function') {
        ctx.beginPath();
        ctx.roundRect(x, y, barWidth, barHeight, barWidth / 2);
        ctx.fill();
      } else {
        ctx.fillRect(x, y, barWidth, barHeight);
      }
    }
  }

  function onAudio(samples) {
    if (!samples || typeof samples.length !== 'number' || samples.length < 128) return;
    if (!ensureCanvas()) return;

    if (window.__bd2OwnAudioActive) {
      /* 系统环回会采进角色语音；自身音频播放时只让旧柱衰减，不吃新采样。 */
      for (var d = 0; d < BAND_COUNT; d++) levels[d] *= DECAY;
      drawBars();
      return;
    }

    for (var i = 0; i < BAND_COUNT; i++) {
      var left = Number(samples[i]);
      var right = Number(samples[i + BAND_COUNT]);
      if (!Number.isFinite(left)) left = 0;
      if (!Number.isFinite(right)) right = 0;
      var raw = Math.max(0, Math.min(1, Math.max(left, right)));
      levels[i] = Math.max(raw, levels[i] * DECAY);
    }
    drawBars();
  }

  function observeHost() {
    if (typeof MutationObserver === 'undefined' || !document.documentElement) return;
    var observer = new MutationObserver(function () {
      if (ensureCanvas()) drawBars();
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }

  window.addEventListener('resize', resize);
  observeHost();
  try {
    window.wallpaperRegisterAudioListener(onAudio);
  } catch (e) {
    window.__bd2AudioSpectrumInstalled = false;
  }
})();

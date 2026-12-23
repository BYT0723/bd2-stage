/* bd2-now-playing.js — Wallpaper Engine media card and local clock.
 * API: https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/media.md
 */
(function () {
  'use strict';

  if (window.__bd2NowPlayingInstalled) return;
  window.__bd2NowPlayingInstalled = true;

  var propertiesApi = window.wallpaperRegisterMediaPropertiesListener;
  var thumbnailApi = window.wallpaperRegisterMediaThumbnailListener;
  var MAX_THUMBNAIL_CHARS = 4 * 1024 * 1024;
  var card = null;
  var cover = null;
  var fallback = null;
  var title = null;
  var details = null;
  var spectrumSlot = null;
  var time = null;
  var date = null;
  var hudVisible = false;
  var hasMedia = false;
  var paletteToken = 0;
  var selfMedia = false;
  var ownAudioEls = [];

  /* 角色语音通过 HTMLAudioElement 播放，Web 壁纸无法从 WE 系统环回音频里剔除自己；
   * 这里跟踪自身音频并在播放期间让 HUD / 频谱忽略自身声音。 */
  function syncOwnAudioFlag() {
    for (var i = ownAudioEls.length - 1; i >= 0; i--) {
      var el = ownAudioEls[i];
      if (!el || el.ended || el.paused) ownAudioEls.splice(i, 1);
    }
    var active = ownAudioEls.length > 0;
    window.__bd2OwnAudioActive = active;
    if (!active) selfMedia = false;
  }

  function trackOwnAudio(el) {
    if (!el) return;
    if (ownAudioEls.indexOf(el) < 0) ownAudioEls.push(el);
    if (el.__bd2OwnAudioListeners || typeof el.addEventListener !== 'function') return;
    el.__bd2OwnAudioListeners = true;
    var names = ['play', 'playing', 'pause', 'ended', 'emptied', 'error'];
    for (var i = 0; i < names.length; i++) el.addEventListener(names[i], syncOwnAudioFlag);
  }

  function installOwnAudioGate() {
    if (window.__bd2OwnAudioGateInstalled) return;
    var proto = window.HTMLMediaElement && window.HTMLMediaElement.prototype;
    if (!proto || typeof proto.play !== 'function') return;
    window.__bd2OwnAudioGateInstalled = true;
    window.__bd2OwnAudioActive = false;
    var originalPlay = proto.play;
    proto.play = function () {
      var el = this;
      try {
        var result = originalPlay.apply(el, arguments);
        if (!el.paused && !el.ended) {
          trackOwnAudio(el);
          syncOwnAudioFlag();
        }
        if (result && typeof result.then === 'function') {
          result.then(function () {
            if (!el.paused && !el.ended) {
              trackOwnAudio(el);
              syncOwnAudioFlag();
            }
          }, syncOwnAudioFlag);
        }
        return result;
      } catch (err) {
        syncOwnAudioFlag();
        throw err;
      }
    };
  }

  function isOwnMedia(event) {
    var track = safeText(event.title);
    if (!track) return false;
    var docTitle = safeText(document.title);
    var selfTitle = track === docTitle || track === 'Brown Dust 2 L2D Viewer' ||
      track === 'Brown Dust 2 · Gilded Stage';
    if (!selfTitle) return false;
    if (window.__bd2OwnAudioActive) return true;
    return !(safeText(event.artist) || safeText(event.albumArtist) || safeText(event.albumTitle) ||
      safeText(event.subTitle) || safeText(event.genres));
  }

  /* 设置面板在右侧展开时藏起常驻时钟，避免从半透明面板后透出字影。 */
  function addStyle() {
    if (document.getElementById('bd2-now-playing-style')) return;
    var style = document.createElement('style');
    style.id = 'bd2-now-playing-style';
    var base = [
      '.bd2-now-playing{position:fixed;left:3.6%;top:29%;z-index:40;display:none;',
      'width:min(320px,calc(100vw - 36px));max-width:min(320px,calc(100vw - 36px));',
      'box-sizing:border-box;grid-template-columns:56px minmax(0,1fr);',
      'grid-template-rows:auto 30px;align-items:center;column-gap:12px;row-gap:8px;',
      'padding:11px 13px 9px;border:1px solid var(--bd2-hud-accent-soft,rgba(217,178,106,.46));border-radius:12px;',
      'background:radial-gradient(120% 100% at 0% 0%,var(--bd2-hud-tint,rgba(217,178,106,.12)),transparent 58%),',
      'linear-gradient(135deg,rgba(18,16,11,.86),rgba(28,23,16,.74));',
      'backdrop-filter:blur(14px) saturate(1.1);color:#f2ead8;',
      'box-shadow:0 16px 42px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.07);',
      'font:500 13px/1.35 ui-sans-serif,system-ui,sans-serif;text-shadow:0 1px 8px rgba(0,0,0,.45);',
      'pointer-events:none}',
      '.bd2-now-playing-cover{width:56px;height:56px;flex:none;display:grid;place-items:center;',
      'overflow:hidden;border-radius:8px;border:1px solid var(--bd2-hud-accent-soft,rgba(217,178,106,.42));',
      'background:linear-gradient(135deg,#b98a5b,#3a251a);box-shadow:0 6px 20px rgba(0,0,0,.35)}',
      '.bd2-now-playing-art{width:100%;height:100%;object-fit:cover;display:none}',
      '.bd2-now-playing-fallback{color:#f2ead8;font-size:24px;opacity:.8}',
      '.bd2-now-playing-copy{min-width:0;display:flex;flex-direction:column;gap:3px}',
      '.bd2-now-playing-title{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;',
      'font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif;font-size:15px;font-weight:600;',
      'letter-spacing:.01em;line-height:1.25;color:#f8eed8}',
      '.bd2-now-playing-details{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;',
      'font-size:11px;letter-spacing:.02em;opacity:.72}',
      '.bd2-audio-spectrum-slot{grid-column:1/-1;display:none;width:100%;height:30px;',
      'min-width:0;overflow:hidden;align-self:end}',
      '.bd2-clock{position:fixed;right:3.5%;top:29%;z-index:40;text-align:right;',
      'color:#f2ead8;font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif;',
      'text-shadow:0 2px 14px rgba(0,0,0,.6);pointer-events:none}',
      '.bd2-clock-rule{display:block;width:100%;height:1px;margin:0 0 8px;',
      'background:linear-gradient(90deg,rgba(217,178,106,0),rgba(217,178,106,.82) 60%,rgba(217,178,106,.35))}',
      '.bd2-clock-time{font-size:28px;line-height:1.05;letter-spacing:.12em;font-variant-numeric:tabular-nums}',
      '.bd2-clock-date{margin-top:6px;font-family:ui-sans-serif,system-ui,sans-serif;font-size:11px;',
      'font-weight:600;letter-spacing:.16em;opacity:.72}'
    ].join('');
    var light = [
      '.bd2-now-playing{color:#32271a;text-shadow:none;border-color:var(--bd2-hud-accent-paper-soft,rgba(132,96,46,.38));' +
        'background:radial-gradient(120% 100% at 0% 0%,var(--bd2-hud-tint-paper,rgba(156,107,79,.10)),transparent 58%),' +
        'linear-gradient(135deg,rgba(249,243,231,.9),rgba(238,227,208,.82));' +
        'box-shadow:0 14px 36px rgba(74,52,24,.16),inset 0 1px 0 rgba(255,255,255,.7);' +
        'backdrop-filter:blur(10px)}',
      '.bd2-now-playing-cover{border-color:var(--bd2-hud-accent-paper-soft,rgba(132,96,46,.4));box-shadow:0 4px 14px rgba(74,52,24,.18)}',
      '.bd2-now-playing-fallback{color:#6b4e2c}',
      '.bd2-now-playing-title{color:#2d2114}',
      '.bd2-now-playing-details{opacity:.82}',
      '.bd2-clock{color:#342819;text-shadow:0 1px 0 rgba(255,255,255,.6)}',
      '.bd2-clock-rule{background:linear-gradient(90deg,rgba(132,96,46,0),rgba(132,96,46,.66) 60%,rgba(132,96,46,.28))}',
      '.bd2-clock-date{opacity:.76}'
    ];
    function scoped(prefix) {
      return light.map(function (rule) { return prefix + ' ' + rule; }).join('');
    }
    style.textContent = base +
      '@media(prefers-color-scheme:light){' + scoped('html:not(.bd2-ink-theme)') + '}' +
      scoped('.bd2-paper-theme') +
      'body:has(.wc-panel) .bd2-clock{opacity:0!important;visibility:hidden!important}';
    document.head.appendChild(style);
  }

  function isPaperStage() {
    if (window.__bd2BgLive) {
      var bg = document.querySelector('.bd2-bg-layer');
      var hint = '';
      if (bg) {
        hint = (bg.style && bg.style.backgroundImage) || '';
        var im = bg.querySelector && bg.querySelector('img');
        if (im) hint += ' ' + (im.getAttribute('src') || im.src || '');
        if (!hint && bg.getAttribute) hint = bg.getAttribute('data-img') || '';
      }
      if (hint) return /parchment/i.test(hint);
    }
    try {
      return typeof window.matchMedia === 'function' &&
        window.matchMedia('(prefers-color-scheme: light)').matches;
    } catch (e) { return false; }
  }

  /* 纸签/墨金跟随实际舞台底色：WE 的 spotlight-fest 即使系统浅色也保持墨金 HUD。 */
  function syncPaperTheme() {
    var paper = isPaperStage();
    window.__bd2PaperTheme = paper;
    var root = document.documentElement;
    if (root && root.classList && typeof root.classList.toggle === 'function') {
      root.classList.toggle('bd2-paper-theme', paper);
      root.classList.toggle('bd2-ink-theme', !paper);
    }
  }

  function element(tag, className) {
    var node = document.createElement(tag);
    node.className = className;
    return node;
  }

  function makeCard() {
    card = element('div', 'bd2-now-playing');
    card.setAttribute('role', 'status');
    card.setAttribute('aria-live', 'polite');
    var coverBox = element('div', 'bd2-now-playing-cover');
    cover = element('img', 'bd2-now-playing-art');
    cover.alt = '';
    fallback = element('span', 'bd2-now-playing-fallback');
    fallback.textContent = '♫';
    coverBox.appendChild(cover);
    coverBox.appendChild(fallback);

    var copy = element('div', 'bd2-now-playing-copy');
    title = element('div', 'bd2-now-playing-title');
    details = element('div', 'bd2-now-playing-details');
    spectrumSlot = element('div', 'bd2-audio-spectrum-slot');
    spectrumSlot.setAttribute('aria-hidden', 'true');
    copy.appendChild(title);
    copy.appendChild(details);
    card.appendChild(coverBox);
    card.appendChild(copy);
    card.appendChild(spectrumSlot);
    card.style.display = 'none';
    document.body.appendChild(card);
  }

  function applyHud() {
    if (clock) clock.style.display = hudVisible ? 'block' : 'none';
    if (card) card.style.display = hudVisible && hasMedia ? 'grid' : 'none';
  }

  function clearCover() {
    paletteToken++;
    setHudPalette(null);
    if (!cover) return;
    cover.removeAttribute('src');
    cover.style.display = 'none';
    fallback.style.display = '';
  }

  function safeText(value) {
    return typeof value === 'string' ? value.trim().slice(0, 160) : '';
  }

  function safeThumbnail(value) {
    if (typeof value !== 'string') return '';
    var src = value.trim();
    if (!src || src.length > MAX_THUMBNAIL_CHARS) return '';
    if (/^data:image\/(?:png|jpe?g|webp|gif);base64,/i.test(src)) {
      if (!/^data:image\/(?:png|jpe?g|webp|gif);base64,[a-z0-9+/=\s]+$/i.test(src)) return '';
      return src.replace(/\s+/g, '');
    }
    // Web API may deliver the PNG as bare Base64 rather than a data URI.
    var base64 = src.replace(/\s+/g, '');
    if (base64.length >= 64 && /^[a-z0-9+/]+={0,2}$/i.test(base64)) {
      return 'data:image/png;base64,' + base64;
    }
    return '';
  }

  function clamp(value, lo, hi) {
    return Math.max(lo, Math.min(hi, value));
  }

  function rgbToHsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    var max = Math.max(r, g, b), min = Math.min(r, g, b);
    var h = 0, s = 0, l = (max + min) / 2;
    if (max !== min) {
      var d = max - min;
      s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
      if (max === r) h = (g - b) / d + (g < b ? 6 : 0);
      else if (max === g) h = (b - r) / d + 2;
      else h = (r - g) / d + 4;
      h /= 6;
    }
    return [h, s, l];
  }

  function hslToRgb(h, s, l) {
    if (!s) { var gray = Math.round(l * 255); return [gray, gray, gray]; }
    function hue(p, q, t) {
      if (t < 0) t += 1;
      if (t > 1) t -= 1;
      if (t < 1 / 6) return p + (q - p) * 6 * t;
      if (t < 1 / 2) return q;
      if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
      return p;
    }
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    var p = 2 * l - q;
    return [
      Math.round(hue(p, q, h + 1 / 3) * 255),
      Math.round(hue(p, q, h) * 255),
      Math.round(hue(p, q, h - 1 / 3) * 255)
    ];
  }

  function hexPart(value) {
    var s = clamp(Math.round(value), 0, 255).toString(16);
    return s.length < 2 ? '0' + s : s;
  }

  function rgbHex(rgb) {
    return '#' + hexPart(rgb[0]) + hexPart(rgb[1]) + hexPart(rgb[2]);
  }

  function rgbCss(rgb, alpha) {
    return 'rgba(' + rgb[0] + ', ' + rgb[1] + ', ' + rgb[2] + ', ' + alpha + ')';
  }

  /* Quantize 24x24 cover pixels into one dominant vivid hue; keep dark/paper
   * accents distinct so the same hue stays legible on ink and parchment. */
  function makePalette(h, s, l) {
    var darkRgb = hslToRgb(h, clamp(s, 0.5, 0.8), clamp(l, 0.56, 0.68));
    var paperRgb = hslToRgb(h, clamp(s * 0.82, 0.4, 0.68), clamp(l * 0.68, 0.3, 0.42));
    var dark = rgbHex(darkRgb);
    var paper = rgbHex(paperRgb);
    return {
      dark: dark,
      paper: paper,
      darkRgb: darkRgb,
      paperRgb: paperRgb,
      spectrum: {
        darkBar: dark,
        darkBaseline: rgbCss(darkRgb, 0.4),
        darkShadow: rgbCss(darkRgb, 0.55),
        paperBar: paper,
        paperBaseline: rgbCss(paperRgb, 0.42),
        paperShadow: rgbCss(paperRgb, 0.22)
      }
    };
  }

  function paletteFromPixels(data, width, height) {
    if (!data || !width || !height || data.length < width * height * 4) return null;
    var buckets = {};
    var valid = 0, chroma = 0;
    var len = width * height * 4;
    for (var i = 0; i < len; i += 4) {
      if (data[i + 3] < 128) continue;
      var r = data[i], g = data[i + 1], b = data[i + 2];
      var mx = Math.max(r, g, b), mn = Math.min(r, g, b);
      var sat = mx > 0 ? (mx - mn) / mx : 0;
      var lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
      if (lum < 0.06 || lum > 0.96) continue;
      var weight = (0.08 + sat) * (1 - Math.min(0.8, Math.abs(lum - 0.5)));
      var key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
      var bucket = buckets[key];
      if (!bucket) bucket = buckets[key] = { w: 0, r: 0, g: 0, b: 0, score: 0 };
      bucket.w += weight;
      bucket.score += weight * (0.3 + sat);
      bucket.r += r * weight;
      bucket.g += g * weight;
      bucket.b += b * weight;
      valid++;
      chroma += sat;
    }
    if (!valid || chroma / valid < 0.12) return null;
    var best = null;
    Object.keys(buckets).forEach(function (key) {
      var bucket = buckets[key];
      if (!best || bucket.score > best.score) best = bucket;
    });
    if (!best || !best.w) return null;
    var hsl = rgbToHsl(best.r / best.w, best.g / best.w, best.b / best.w);
    if (hsl[1] < 0.14) return null;
    return makePalette(hsl[0], hsl[1], hsl[2]);
  }

  var PALETTE_VARS = [
    '--bd2-hud-accent', '--bd2-hud-accent-soft', '--bd2-hud-tint',
    '--bd2-hud-accent-paper', '--bd2-hud-accent-paper-soft', '--bd2-hud-tint-paper'
  ];

  function setHudPalette(palette) {
    window.__bd2HudPalette = palette || null;
    if (!card || !card.style || typeof card.style.setProperty !== 'function') return;
    var vars = palette ? {
      '--bd2-hud-accent': palette.dark,
      '--bd2-hud-accent-soft': rgbCss(palette.darkRgb, 0.55),
      '--bd2-hud-tint': rgbCss(palette.darkRgb, 0.16),
      '--bd2-hud-accent-paper': palette.paper,
      '--bd2-hud-accent-paper-soft': rgbCss(palette.paperRgb, 0.5),
      '--bd2-hud-tint-paper': rgbCss(palette.paperRgb, 0.12)
    } : null;
    PALETTE_VARS.forEach(function (key) {
      card.style.setProperty(key, vars ? vars[key] : '');
    });
  }

  function applyCoverPalette(src) {
    var token = ++paletteToken;
    setHudPalette(null);
    if (!src || typeof document === 'undefined' || !document.createElement) return;
    try {
      var img = document.createElement('img');
      img.onload = function () {
        if (token !== paletteToken) return;
        try {
          var canvas = document.createElement('canvas');
          canvas.width = 24;
          canvas.height = 24;
          var ctx = canvas.getContext && canvas.getContext('2d', { willReadFrequently: true });
          if (!ctx) return;
          ctx.drawImage(img, 0, 0, 24, 24);
          var palette = paletteFromPixels(ctx.getImageData(0, 0, 24, 24).data, 24, 24);
          if (token === paletteToken && palette) setHudPalette(palette);
        } catch (e) {
          if (token === paletteToken) setHudPalette(null);
        }
      };
      img.onerror = function () {
        if (token === paletteToken) setHudPalette(null);
      };
      img.src = src;
    } catch (e) {
      if (token === paletteToken) setHudPalette(null);
    }
  }

  window.__bd2HudPaletteFromPixels = paletteFromPixels;

  function onProperties(event) {
    if (!event || typeof event !== 'object' || !card) return;
    if (isOwnMedia(event)) {
      selfMedia = true;
      return;
    }
    selfMedia = false;
    var track = safeText(event.title);
    var artist = safeText(event.artist) || safeText(event.albumArtist);
    var album = safeText(event.albumTitle);
    var subTitle = safeText(event.subTitle);
    var genre = safeText(event.genres);
    hasMedia = !!(track || artist || album || subTitle);
    if (!hasMedia) {
      title.textContent = '';
      details.textContent = '';
      clearCover();
      applyHud();
      syncPaperTheme();
      return;
    }
    title.textContent = track || 'Untitled';
    details.textContent = [artist, album || subTitle || genre].filter(Boolean).join(' · ');
    applyHud();
    syncPaperTheme();
  }

  function onThumbnail(event) {
    if (!cover || !event || typeof event !== 'object' || selfMedia) return;
    var src = safeThumbnail(event.thumbnail);
    if (!src) { clearCover(); return; }
    cover.src = src;
    cover.style.display = 'block';
    fallback.style.display = 'none';
    applyCoverPalette(src);
  }

  function pad(value) {
    return value < 10 ? '0' + value : String(value);
  }

  function updateClock() {
    var now = new Date();
    time.textContent = pad(now.getHours()) + ':' + pad(now.getMinutes());
    date.textContent = now.getFullYear() + '.' + pad(now.getMonth() + 1) + '.' +
      pad(now.getDate()) + ' ' + ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][now.getDay()];
  }

  function hudValue(prop) {
    var value = prop && typeof prop === 'object' ? prop.value : prop;
    if (value === true) return true;
    var text = String(value == null ? '' : value).trim().toLowerCase();
    return text === 'on' || text === 'true' || text === '1' || text === 'show';
  }

  function bindHudProperty() {
    var listener = window.wallpaperPropertyListener =
      window.wallpaperPropertyListener || {};
    var previous = listener.applyUserProperties;
    listener.applyUserProperties = function (props) {
      if (typeof previous === 'function') {
        try { previous(props); } catch (e) {}
      }
      if (props && Object.prototype.hasOwnProperty.call(props, 'hud')) {
        hudVisible = hudValue(props.hud);
        applyHud();
      }
      syncPaperTheme();
    };
  }

  addStyle();
  installOwnAudioGate();
  if (typeof propertiesApi === 'function') makeCard();

  var clock = element('div', 'bd2-clock');
  clock.setAttribute('role', 'timer');
  clock.setAttribute('aria-label', 'Local clock');
  clock.style.display = 'none';
  var rule = element('div', 'bd2-clock-rule');
  rule.setAttribute('aria-hidden', 'true');
  time = element('div', 'bd2-clock-time');
  date = element('div', 'bd2-clock-date');
  clock.appendChild(rule);
  clock.appendChild(time);
  clock.appendChild(date);
  document.body.appendChild(clock);
  applyHud();
  bindHudProperty();
  syncPaperTheme();
  updateClock();
  setInterval(updateClock, 1000);

  if (typeof propertiesApi === 'function') {
    try { window.wallpaperRegisterMediaPropertiesListener(onProperties); } catch (e) {}
  }
  if (typeof thumbnailApi === 'function') {
    try { window.wallpaperRegisterMediaThumbnailListener(onThumbnail); } catch (e) {}
  }
})();

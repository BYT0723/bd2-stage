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
      'padding:11px 13px 9px;border:1px solid rgba(217,178,106,.46);border-radius:12px;',
      'background:linear-gradient(135deg,rgba(18,16,11,.86),rgba(28,23,16,.74));',
      'backdrop-filter:blur(14px) saturate(1.1);color:#f2ead8;',
      'box-shadow:0 16px 42px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.07);',
      'font:500 13px/1.35 ui-sans-serif,system-ui,sans-serif;text-shadow:0 1px 8px rgba(0,0,0,.45);',
      'pointer-events:none}',
      '.bd2-now-playing-cover{width:56px;height:56px;flex:none;display:grid;place-items:center;',
      'overflow:hidden;border-radius:8px;border:1px solid rgba(217,178,106,.42);',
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
      '.bd2-now-playing{color:#32271a;text-shadow:none;border-color:rgba(132,96,46,.38);' +
        'background:linear-gradient(135deg,rgba(249,243,231,.9),rgba(238,227,208,.82));' +
        'box-shadow:0 14px 36px rgba(74,52,24,.16),inset 0 1px 0 rgba(255,255,255,.7);' +
        'backdrop-filter:blur(10px)}',
      '.bd2-now-playing-cover{border-color:rgba(132,96,46,.4);box-shadow:0 4px 14px rgba(74,52,24,.18)}',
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

  function onProperties(event) {
    if (!event || typeof event !== 'object' || !card) return;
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
    if (!cover || !event || typeof event !== 'object') return;
    var src = safeThumbnail(event.thumbnail);
    if (!src) { clearCover(); return; }
    cover.src = src;
    cover.style.display = 'block';
    fallback.style.display = 'none';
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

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

  function addStyle() {
    if (document.getElementById('bd2-now-playing-style')) return;
    var style = document.createElement('style');
    style.id = 'bd2-now-playing-style';
    style.textContent = [
      '.bd2-now-playing{position:fixed;left:3.6%;top:29%;z-index:40;display:none;',
      'width:min(320px,calc(100vw - 36px));max-width:min(320px,calc(100vw - 36px));',
      'box-sizing:border-box;grid-template-columns:54px minmax(0,1fr);',
      'grid-template-rows:auto 30px;align-items:center;column-gap:12px;row-gap:7px;',
      'padding:9px 11px;border:1px solid rgba(255,120,181,.32);border-radius:8px;',
      'background:rgba(20,12,20,.66);backdrop-filter:blur(7px);color:#f8dfe9;',
      'font:500 13px/1.35 system-ui,sans-serif;text-shadow:0 1px 8px #000;',
      'pointer-events:none}',
      '.bd2-now-playing-cover{width:54px;height:54px;flex:none;display:grid;place-items:center;',
      'overflow:hidden;border-radius:5px;background:linear-gradient(135deg,#ec72a5,#5d2949);',
      'box-shadow:0 2px 18px #f45b9a55}',
      '.bd2-now-playing-art{width:100%;height:100%;object-fit:cover;display:none}',
      '.bd2-now-playing-fallback{color:#ffe3ef;font-size:25px}',
      '.bd2-now-playing-copy{min-width:0;display:flex;flex-direction:column;gap:2px}',
      '.bd2-now-playing-title{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;',
      'font-size:14px;font-weight:600}',
      '.bd2-now-playing-details{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;',
      'font-size:11px;opacity:.84}',
      '.bd2-audio-spectrum-slot{grid-column:1/-1;display:none;width:100%;height:30px;',
      'min-width:0;overflow:hidden}',
      '.bd2-clock{position:fixed;right:3.5%;top:29%;z-index:40;text-align:right;',
      'color:#f8dfe9;font-family:system-ui,sans-serif;text-shadow:0 1px 10px #000;',
      'pointer-events:none}',
      '.bd2-clock-time{font-size:25px;line-height:1.1;letter-spacing:.18em}',
      '.bd2-clock-date{margin-top:5px;font-size:12px;font-weight:600;opacity:.88}',
      '@media(prefers-color-scheme:light){.bd2-now-playing,.bd2-clock{color:#40232f;',
      'text-shadow:0 1px 4px rgba(255,255,255,.96)}.bd2-now-playing-details{opacity:.96}}'
    ].join('');
    document.head.appendChild(style);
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
      return;
    }
    title.textContent = track || 'Untitled';
    details.textContent = [artist, album || subTitle || genre].filter(Boolean).join(' · ');
    applyHud();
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
      if (!props || !Object.prototype.hasOwnProperty.call(props, 'hud')) return;
      hudVisible = hudValue(props.hud);
      applyHud();
    };
  }

  addStyle();
  if (typeof propertiesApi === 'function') makeCard();

  var clock = element('div', 'bd2-clock');
  clock.setAttribute('role', 'timer');
  clock.setAttribute('aria-label', 'Local clock');
  clock.style.display = 'none';
  var rule = element('div', 'bd2-clock-rule');
  time = element('div', 'bd2-clock-time');
  date = element('div', 'bd2-clock-date');
  clock.appendChild(rule);
  clock.appendChild(time);
  clock.appendChild(date);
  document.body.appendChild(clock);
  applyHud();
  bindHudProperty();
  updateClock();
  setInterval(updateClock, 1000);

  if (typeof propertiesApi === 'function') {
    try { window.wallpaperRegisterMediaPropertiesListener(onProperties); } catch (e) {}
  }
  if (typeof thumbnailApi === 'function') {
    try { window.wallpaperRegisterMediaThumbnailListener(onThumbnail); } catch (e) {}
  }
})();

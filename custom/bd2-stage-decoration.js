/* bd2-stage-decoration.js — lightweight petal and reflection layers. */
(function () {
  'use strict';

  if (window.__bd2StageDecorationInstalled) return;
  window.__bd2StageDecorationInstalled = true;

  var PETAL_ELEMENTS = ['fire', 'water', 'wind', 'light', 'dark', 'none'];
  var PETAL_COUNT = 16;
  var REFLECTION_MAX_WIDTH = 960;
  var REFLECTION_DELAY = 180;
  var REFLECTION_STRIP = 0.18;
  var REFLECTION_RETRIES = 12;
  var REFLECTION_RETRY_DELAY = 160;
  var REFLECTION_DEFAULT_FPS = 30;
  var REFLECTION_FPS_TOLERANCE = 1;
  var reflectionFps = REFLECTION_DEFAULT_FPS;
  var reflectionInterval = 1000 / reflectionFps;
  var wrapper = null;
  var layersReady = false;
  var petals = null;
  var reflection = null;
  var reflectionContext = null;
  var sample = null;
  var sampleContext = null;
  var reflectionTimer = null;
  var reflectionAttempts = 0;
  var reflectionFailed = false;
  var lastSource = null;
  var liveSource = null;
  var liveFootNorm = 0;
  var liveStripNorm = 0;
  var liveRafId = null;
  var lastLiveAt = 0;
  var reducedMotion = false;
  var petalsEnabled = false;

  try {
    reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch (e) {}

  function addStyle() {
    if (document.getElementById('bd2-stage-decoration-style')) return;
    var style = document.createElement('style');
    style.id = 'bd2-stage-decoration-style';
    style.textContent = [
      '.bd2-stage-reflection{position:absolute;left:0;top:0;z-index:9;display:block;',
      'pointer-events:none;opacity:.23;filter:blur(.45px);',
      'transform:scaleY(-1);transform-origin:50% 100%}',
      '@media(prefers-color-scheme:light){html:not(.bd2-ink-theme) .bd2-stage-reflection{opacity:.055;',
      'filter:blur(2.6px) saturate(.4)}}',
      '.bd2-paper-theme .bd2-stage-reflection{opacity:.055;filter:blur(2.6px) saturate(.4)}',
      '.bd2-stage-petals{position:absolute;inset:0;z-index:15;overflow:hidden;',
      'pointer-events:none;mix-blend-mode:screen;--bd2-petal-a:#f4d9a6;',
      '--bd2-petal-b:#d38b63;--bd2-petal-glow:#e8b36a55;--bd2-stage-glow:rgba(232,179,106,.06)}',
      '.bd2-stage-petals::before{content:"";position:absolute;inset:0;pointer-events:none;',
      'background:radial-gradient(58% 30% at 50% 85%,var(--bd2-stage-glow),transparent 72%)}',
      '.bd2-stage-petals[data-bd2-element="fire"]{--bd2-petal-a:#ffe0a1;--bd2-petal-b:#f06522;',
      '--bd2-petal-glow:#ff8a3d99;--bd2-stage-glow:rgba(255,124,54,.11)}',
      '.bd2-stage-petals[data-bd2-element="water"]{--bd2-petal-a:#d6f1ff;--bd2-petal-b:#4b9bd6;',
      '--bd2-petal-glow:#58b7ff80;--bd2-stage-glow:rgba(86,170,255,.10)}',
      '.bd2-stage-petals[data-bd2-element="wind"]{--bd2-petal-a:#e3f4bd;--bd2-petal-b:#69b37a;',
      '--bd2-petal-glow:#8fd89a66;--bd2-stage-glow:rgba(120,196,135,.08)}',
      '.bd2-stage-petals[data-bd2-element="light"]{--bd2-petal-a:#fff5c2;--bd2-petal-b:#e6b94c;',
      '--bd2-petal-glow:#ffe28a99;--bd2-stage-glow:rgba(255,224,140,.12)}',
      '.bd2-stage-petals[data-bd2-element="dark"]{--bd2-petal-a:#d8c3ee;--bd2-petal-b:#5b477d;',
      '--bd2-petal-glow:#9d7ccc66;--bd2-stage-glow:rgba(154,124,206,.10)}',
      '.bd2-stage-petal{position:absolute;top:-12%;width:12px;height:16px;',
      'border-radius:75% 25% 70% 30%/60% 60% 40% 40%;',
      'background:linear-gradient(150deg,var(--bd2-petal-a),var(--bd2-petal-b));',
      'box-shadow:0 0 10px var(--bd2-petal-glow);opacity:0;',
      'animation:bd2-petal-fall var(--bd2-duration) linear var(--bd2-delay) infinite}',
      '@keyframes bd2-petal-fall{0%{transform:translate3d(0,0,0) rotate(0);opacity:0}',
      '8%{opacity:.72}88%{opacity:.62}100%{transform:translate3d(var(--bd2-drift),118vh,0)',
      'rotate(420deg);opacity:0}}',
      '.bd2-stage-petals[data-bd2-element="fire"] .bd2-stage-petal{top:auto;bottom:-5%;',
      'width:6px;height:6px;border-radius:50%;box-shadow:0 0 9px var(--bd2-petal-glow),',
      '0 0 2px var(--bd2-petal-a);animation-name:bd2-ember-rise}',
      '@keyframes bd2-ember-rise{0%{transform:translate3d(0,0,0) scale(.55);opacity:0}',
      '12%{opacity:.9}80%{opacity:.55}100%{transform:translate3d(var(--bd2-drift),-84vh,0) scale(.25);opacity:0}}',
      '.bd2-stage-petals[data-bd2-element="water"] .bd2-stage-petal{',
      'width:7px;height:9px;border-radius:55% 55% 50% 50%;animation-name:bd2-water-drift}',
      '@keyframes bd2-water-drift{0%{transform:translate3d(0,0,0) scale(.7);opacity:0}',
      '10%{opacity:.78}50%{transform:translate3d(var(--bd2-drift-half),55vh,0) scale(1);opacity:.7}',
      '100%{transform:translate3d(var(--bd2-drift),108vh,0) scale(.8);opacity:0}}',
      '.bd2-stage-petals[data-bd2-element="wind"] .bd2-stage-petal{width:15px;height:7px;',
      'border-radius:100% 0 100% 0;animation-name:bd2-leaf-drift}',
      '@keyframes bd2-leaf-drift{0%{transform:translate3d(0,-4vh,0) rotate(0);opacity:0}',
      '8%{opacity:.78}50%{transform:translate3d(var(--bd2-drift-half),52vh,0) rotate(160deg);opacity:.72}',
      '100%{transform:translate3d(var(--bd2-drift),114vh,0) rotate(360deg);opacity:0}}',
      '.bd2-stage-petals[data-bd2-element="light"] .bd2-stage-petal{width:5px;height:5px;',
      'border-radius:50%;box-shadow:0 0 12px 2px var(--bd2-petal-glow),0 0 4px var(--bd2-petal-a);',
      'animation-name:bd2-mote-fall}',
      '@keyframes bd2-mote-fall{0%{transform:translate3d(0,0,0) scale(.5);opacity:0}',
      '10%{opacity:.95}45%{transform:translate3d(var(--bd2-drift-half),55vh,0) scale(1);opacity:.55}',
      '100%{transform:translate3d(var(--bd2-drift),116vh,0) scale(.55);opacity:0}}',
      '.bd2-stage-petals[data-bd2-element="dark"] .bd2-stage-petal{width:20px;height:11px;',
      'border-radius:50%;filter:blur(2.5px);animation-name:bd2-smoke-drift}',
      '@keyframes bd2-smoke-drift{0%{transform:translate3d(0,0,0) scale(.7);opacity:0}',
      '15%{opacity:.62}50%{transform:translate3d(var(--bd2-drift-half),50vh,0) scale(1.25);opacity:.46}',
      '100%{transform:translate3d(var(--bd2-drift),114vh,0) scale(1.7);opacity:0}}',
      '@media(prefers-color-scheme:light){html:not(.bd2-ink-theme) .bd2-stage-petals{mix-blend-mode:normal;',
      'filter:saturate(.92) brightness(.74)}',
      'html:not(.bd2-ink-theme) .bd2-stage-petal{box-shadow:0 1px 3px rgba(90,60,30,.18)}}',
      '.bd2-paper-theme .bd2-stage-petals{mix-blend-mode:normal;filter:saturate(.92) brightness(.74)}',
      '.bd2-paper-theme .bd2-stage-petal{box-shadow:0 1px 3px rgba(90,60,30,.18)}',
      '@media(prefers-reduced-motion:reduce){.bd2-stage-petals{display:none!important}}'
    ].join('');
    document.head.appendChild(style);
  }

  /* 当前选中角色的属性，用于给粒子层换色与换运动方式。 */
  function characterStore() {
    try {
      var root = document.querySelector('#app');
      var app = root && root.__vue_app__;
      var p = app && app._context && app._context.provides;
      if (!p) return null;
      var syms = Object.getOwnPropertySymbols(p);
      for (var i = 0; i < syms.length; i++) {
        var v = p[syms[i]];
        if (v && v.state && v.state.value && v.state.value.characterStore) {
          return v.state.value.characterStore;
        }
      }
    } catch (e) {}
    return null;
  }

  function currentElement() {
    try {
      var store = characterStore();
      var id = store && store.selectedCharacterId ? String(store.selectedCharacterId) : '';
      if (!id && typeof location !== 'undefined' && location.search) {
        var m = /[?&]char=([^&]*)/.exec(location.search);
        if (m) id = decodeURIComponent(m[1]);
      }
      var data = window.__BD2_CHARACTERS;
      var elem = id && data && data.elem ? data.elem[id] : '';
      return PETAL_ELEMENTS.indexOf(elem) >= 0 ? elem : 'none';
    } catch (e) { return 'none'; }
  }

  function applyElementAttrs() {
    var elem = currentElement();
    if (wrapper && wrapper.setAttribute) wrapper.setAttribute('data-bd2-element', elem);
    if (petals && petals.setAttribute) petals.setAttribute('data-bd2-element', elem);
    return elem;
  }

  function findWrapper() {
    var bg = document.querySelector('.bd2-bg-layer');
    return bg && bg.parentElement;
  }

  function findSource() {
    if (!wrapper) return null;
    return wrapper.querySelector
      ? wrapper.querySelector('canvas.spine-player-canvas')
      : document.querySelector('canvas.spine-player-canvas');
  }

  function remove(node) {
    if (node && node.parentElement && node.parentElement.removeChild) {
      node.parentElement.removeChild(node);
    }
  }

  function makePetals() {
    if (petals || reducedMotion || !petalsEnabled) return;
    petals = document.createElement('div');
    petals.className = 'bd2-stage-petals';
    petals.setAttribute('aria-hidden', 'true');
    petals.setAttribute('data-bd2-element', currentElement());
    for (var i = 0; i < PETAL_COUNT; i++) {
      var petal = document.createElement('span');
      var duration = 13 + (i % 5) * 2.7;
      petal.className = 'bd2-stage-petal';
      petal.setAttribute('aria-hidden', 'true');
      petal.style.left = (6 + (i * 37) % 88) + '%';
      petal.style.animationDelay = (-i * 1.9) + 's';
      petal.style.animationDuration = duration + 's';
      petal.style.setProperty('--bd2-duration', duration + 's');
      petal.style.setProperty('--bd2-delay', (-i * 1.9) + 's');
      var drift = (i % 2 ? 1 : -1) * (4 + i % 7);
      petal.style.setProperty('--bd2-drift', drift + 'vw');
      petal.style.setProperty('--bd2-drift-half', (drift / 2) + 'vw');
      petals.appendChild(petal);
    }
    wrapper.appendChild(petals);
  }

  function makeReflection() {
    if (reflection || reducedMotion) return;
    reflection = document.createElement('canvas');
    reflection.className = 'bd2-stage-reflection';
    reflection.setAttribute('aria-hidden', 'true');
    reflectionContext = reflection.getContext('2d');
    if (!reflectionContext) {
      reflection = null;
      return;
    }
    wrapper.appendChild(reflection);
  }

  function syncPetals() {
    if (!wrapper) return;
    if (petalsEnabled && !reducedMotion) {
      if (!petals || petals.parentElement !== wrapper) {
        petals = null;
        makePetals();
      }
      return;
    }
    remove(petals);
    petals = null;
  }

  function ensureLayers() {
    var nextWrapper = findWrapper();
    if (!nextWrapper) return false;
    if (wrapper === nextWrapper && layersReady) {
      if (!reducedMotion && (!reflection || reflection.parentElement !== wrapper)) {
        reflection = null;
        reflectionContext = null;
        liveSource = null;
        makeReflection();
      }
      syncPetals();
      applyElementAttrs();
      return true;
    }

    if (reflectionTimer !== null) clearTimeout(reflectionTimer);
    reflectionTimer = null;
    remove(petals);
    remove(reflection);
    wrapper = nextWrapper;
    layersReady = false;
    petals = null;
    reflection = null;
    reflectionContext = null;
    sample = null;
    sampleContext = null;
    liveSource = null;
    reflectionFailed = false;
    lastSource = null;
    addStyle();

    if (!reducedMotion) {
      makeReflection();
      makePetals();
    }
    applyElementAttrs();
    layersReady = true;
    return true;
  }

  function ensureSample(width, height) {
    if (!sample) {
      sample = document.createElement('canvas');
      sampleContext = sample.getContext('2d', { willReadFrequently: true });
      if (!sampleContext) {
        sample = null;
        return false;
      }
    }
    if (sample.width !== width || sample.height !== height) {
      sample.width = width;
      sample.height = height;
    }
    return true;
  }

  function findFootRow(context, width, height) {
    var data;
    try {
      data = context.getImageData(0, 0, width, height).data;
    } catch (e) {
      return Math.max(1, Math.min(height, Math.round(height * 0.945)));
    }
    // Require a few opaque pixels in the row so a thin staff or ribbon tip
    // below the feet is not mistaken for the ground contact line.
    var minPixels = Math.max(3, Math.round(width * 0.004));
    for (var y = height - 1; y >= 0; y--) {
      var row = y * width * 4;
      var count = 0;
      for (var x = 0; x < width; x++) {
        if (data[row + x * 4 + 3] > 8 && ++count >= minPixels) {
          return Math.min(height, y + 1);
        }
      }
    }
    return 0;
  }

  function retryReflection() {
    if (reflectionAttempts >= REFLECTION_RETRIES) {
      reflectionFailed = true;
      liveSource = null;
      remove(reflection);
      reflection = null;
      reflectionContext = null;
      return;
    }
    reflectionAttempts++;
    if (reflectionTimer !== null) clearTimeout(reflectionTimer);
    reflectionTimer = setTimeout(captureReflection, REFLECTION_RETRY_DELAY);
  }

  function failReflection() {
    if (reflectionAttempts < REFLECTION_RETRIES) {
      retryReflection();
      return;
    }
    reflectionFailed = true;
    liveSource = null;
    remove(reflection);
    reflection = null;
    reflectionContext = null;
  }

  function drawLiveReflection() {
    if (!liveSource || !reflectionContext || !reflection.width || !reflection.height) return;
    if (findSource() !== liveSource) return;
    var sourceHeight = liveSource.height;
    var foot = liveFootNorm * sourceHeight;
    var strip = liveStripNorm * sourceHeight;
    var sourceY = Math.max(0, foot - strip);
    var sourceH = Math.min(sourceHeight - sourceY, strip);
    if (sourceH <= 0) return;
    try {
      reflectionContext.clearRect(0, 0, reflection.width, reflection.height);
      reflectionContext.drawImage(
        liveSource,
        0, sourceY, liveSource.width, sourceH,
        0, 0, reflection.width, reflection.height
      );
    } catch (e) {
      failReflection();
    }
  }

  function liveTick(t) {
    liveRafId = null;
    if (!reducedMotion &&
        (!document.visibilityState || document.visibilityState !== 'hidden')) {
      if (!lastLiveAt || t - lastLiveAt > 1000) lastLiveAt = t;
      var elapsed = t - lastLiveAt;
      if (elapsed >= reflectionInterval - REFLECTION_FPS_TOLERANCE) {
        // Advance the anchor by whole intervals; using `elapsed % interval` here
        // would under-advance when the 1ms tolerance lets a draw happen early,
        // which doubled the draw rate at every setting.
        lastLiveAt += Math.floor(
          (elapsed + REFLECTION_FPS_TOLERANCE) / reflectionInterval
        ) * reflectionInterval;
        drawLiveReflection();
      }
    }
    startLive();
  }

  function startLive() {
    if (liveRafId !== null || reducedMotion ||
        typeof window.requestAnimationFrame !== 'function') return;
    liveRafId = window.requestAnimationFrame(liveTick);
  }

  function captureReflection() {
    reflectionTimer = null;
    if (reducedMotion || reflectionFailed || !ensureLayers() || !reflectionContext) return;
    var source = findSource();
    if (!source || !source.width || !source.height) {
      retryReflection();
      return;
    }

    var scale = Math.min(1, REFLECTION_MAX_WIDTH / source.width);
    var sampleWidth = Math.max(1, Math.round(source.width * scale));
    var sampleHeight = Math.max(1, Math.round(source.height * scale));
    if (!ensureSample(sampleWidth, sampleHeight)) {
      failReflection();
      return;
    }

    var wrapperRect = wrapper.getBoundingClientRect ? wrapper.getBoundingClientRect() : null;
    // Use layout metrics, not getBoundingClientRect(): the carousel applies a
    // temporary rotate/scale to the character container during a switch.
    var displayWidth = Math.max(1, source.offsetWidth ||
      wrapper.offsetWidth || (wrapperRect && wrapperRect.width) || sampleWidth);
    var displayHeight = Math.max(1, source.offsetHeight ||
      wrapper.offsetHeight || (wrapperRect && wrapperRect.height) || sampleHeight);
    var sourceLeft = source.offsetLeft || 0;
    var sourceTop = source.offsetTop || 0;

    try {
      sampleContext.clearRect(0, 0, sampleWidth, sampleHeight);
      sampleContext.drawImage(source, 0, 0, sampleWidth, sampleHeight);
    } catch (e) {
      failReflection();
      return;
    }

    var foot = findFootRow(sampleContext, sampleWidth, sampleHeight);
    if (!foot) {
      retryReflection();
      return;
    }
    var stripHeight = Math.max(1, Math.min(foot, Math.round(sampleHeight * REFLECTION_STRIP)));
    if (reflection.width !== sampleWidth || reflection.height !== stripHeight) {
      reflection.width = sampleWidth;
      reflection.height = stripHeight;
    }
    try {
      reflectionContext.clearRect(0, 0, sampleWidth, stripHeight);
      reflectionContext.drawImage(
        sample,
        0, foot - stripHeight, sampleWidth, stripHeight,
        0, 0, sampleWidth, stripHeight
      );
    } catch (e) {
      failReflection();
      return;
    }

    var footNorm = foot / sampleHeight;
    var stripNorm = stripHeight / sampleHeight;
    reflection.style.left = sourceLeft + 'px';
    reflection.style.width = displayWidth + 'px';
    reflection.style.height = displayHeight * stripNorm + 'px';
    reflection.style.top = sourceTop + displayHeight * (footNorm - stripNorm) + 'px';
    liveSource = source;
    liveFootNorm = footNorm;
    liveStripNorm = stripNorm;
    reflectionAttempts = 0;
  }

  function scheduleReflection() {
    if (reducedMotion || !ensureLayers()) return;
    var source = findSource();
    if (!source) return;
    if (reflectionTimer !== null) clearTimeout(reflectionTimer);
    reflectionAttempts = 0;
    reflectionFailed = false;
    reflectionTimer = setTimeout(captureReflection, REFLECTION_DELAY);
  }

  function bindCharacterEntry() {
    var enter = window.__bd2CarouselEnter;
    if (typeof enter !== 'function' || enter.__bd2StageDecoration) return;
    var wrapped = function () {
      var result = enter.apply(this, arguments);
      applyElementAttrs();
      scheduleReflection();
      return result;
    };
    wrapped.__bd2StageDecoration = true;
    window.__bd2CarouselEnter = wrapped;
  }

  function petalsValue(prop) {
    var value = prop && typeof prop === 'object' ? prop.value : prop;
    if (value === true) return true;
    var text = String(value == null ? '' : value).trim().toLowerCase();
    return text === 'on' || text === 'true' || text === '1' || text === 'show';
  }

  function reflectionFpsValue(prop) {
    var raw = prop && typeof prop === 'object' ? prop.value : prop;
    var fps = Number(raw);
    return fps === 15 || fps === 30 || fps === 60 ? fps : REFLECTION_DEFAULT_FPS;
  }

  function applyReflectionFps(prop) {
    reflectionFps = reflectionFpsValue(prop);
    reflectionInterval = 1000 / reflectionFps;
    lastLiveAt = 0;
  }

  function bindProperties() {
    var listener = window.wallpaperPropertyListener =
      window.wallpaperPropertyListener || {};
    var previous = listener.applyUserProperties;
    listener.applyUserProperties = function (props) {
      if (typeof previous === 'function') {
        try { previous(props); } catch (e) {}
      }
      if (!props) return;
      if (Object.prototype.hasOwnProperty.call(props, 'petals')) {
        petalsEnabled = petalsValue(props.petals);
        ensureLayers();
      }
      if (Object.prototype.hasOwnProperty.call(props, 'reflectionFps')) {
        applyReflectionFps(props.reflectionFps);
      }
    };
  }

  function checkSource() {
    if (!ensureLayers()) return;
    bindCharacterEntry();
    applyElementAttrs();
    var source = findSource();
    if (source && source !== lastSource) {
      lastSource = source;
      scheduleReflection();
    }
  }

  ensureLayers();
  checkSource();
  bindProperties();
  startLive();
  window.addEventListener('resize', scheduleReflection);
  if (typeof MutationObserver !== 'undefined' && document.documentElement) {
    var observer = new MutationObserver(checkSource);
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }
})();

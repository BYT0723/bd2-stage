"""Stage decoration layer contracts via a fake viewer and Spine canvas."""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "custom" / "bd2-stage-decoration.js"

HARNESS = r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(process.argv[1], 'utf8');

const FOOT_NORM = 0.956;
const SRC_W = 1920;
const SRC_H = 1080;
const DISPLAY_W = 1280;
const DISPLAY_H = 720;

function host(reduced, failCopy) {
  const calls = {
    copies: 0, contexts: 0, reads: 0, timers: [], rafs: [], events: {}, enters: 0,
    userProps: [], blank: false, observer: null
  };
  const storeSymbol = Symbol('store');
  const characterStore = { selectedCharacterId: 'char004302' };
  const app = {
    __vue_app__: { _context: { provides: {
      [storeSymbol]: { state: { value: { characterStore } } }
    } } }
  };
  function node(tag, className) {
    return {
      tagName: tag, className: className || '', style: { cssText: '', setProperty() {} },
      attrs: {}, children: [], parentElement: null, width: 0, height: 0,
      appendChild(child) { this.children.push(child); child.parentElement = this; },
      removeChild(child) {
        this.children = this.children.filter((entry) => entry !== child);
        child.parentElement = null;
      },
      setAttribute(name, value) { this.attrs[name] = value; },
      getContext() {
        const owner = this;
        calls.contexts++;
        return {
          clearRect() {},
          drawImage() {
            calls.copies++;
            if (failCopy) throw new Error('canvas copy unavailable');
          },
          getImageData(x, y, w, h) {
            calls.reads++;
            const data = new Uint8ClampedArray(w * h * 4);
            if (calls.blank) return { data };
            const foot = Math.max(0, Math.min(owner.height,
              Math.floor(owner.height * FOOT_NORM) + 1));
            const staffX = Math.floor(owner.width * 0.45);
            for (let row = 0; row < h; row++) {
              if (y + row < foot) {
                for (let col = 0; col < w; col++) data[(row * w + col) * 4 + 3] = 255;
              } else if (y + row < foot + 10) {
                data[(row * w + staffX) * 4 + 3] = 255;
              }
            }
            return { data };
          }
        };
      }
    };
  }
  const wrapper = node('div', 'viewer-wrapper');
  wrapper.getBoundingClientRect = () => ({
    left: 0, top: 0, width: DISPLAY_W, height: DISPLAY_H
  });
  const bg = node('div', 'bd2-bg-layer');
  bg.parentElement = wrapper;
  const sourceCanvas = node('canvas', 'spine-player-canvas');
  sourceCanvas.width = SRC_W;
  sourceCanvas.height = SRC_H;
  sourceCanvas.offsetWidth = DISPLAY_W;
  sourceCanvas.offsetHeight = DISPLAY_H;
  sourceCanvas.offsetLeft = 0;
  sourceCanvas.offsetTop = 0;
  // During the carousel entrance the canvas is rotated/scaled; layout metrics
  // remain stable while getBoundingClientRect() is transformed.
  sourceCanvas.getBoundingClientRect = () => ({
    left: 120, top: 36, width: DISPLAY_W * 0.78, height: DISPLAY_H * 0.86
  });
  const player = node('div', 'spine-player');
  player.appendChild(sourceCanvas);
  wrapper.appendChild(player);
  const head = node('head');
  const body = node('body');
  const document = {
    body, head, documentElement: node('html'), visibilityState: 'visible',
    createElement(tag) { return node(tag); },
    getElementById(id) { return head.children.find((entry) => entry.id === id) || null; },
    querySelector(selector) {
      if (selector === '.bd2-bg-layer') return bg;
      if (selector === '#app') return app;
      if (selector === '.spine-player-canvas' || selector === 'canvas.spine-player-canvas') {
        return sourceCanvas;
      }
      return null;
    }
  };
  const window = {
    matchMedia() { return { matches: reduced }; },
    __BD2_CHARACTERS: { elem: { char004302: 'fire', char000002: 'water' } },
    wallpaperPropertyListener: {
      applyUserProperties(props) { calls.userProps.push(props); }
    },
    __bd2CarouselEnter() { calls.enters++; },
    requestAnimationFrame(callback) {
      calls.rafs.push(callback);
      return calls.rafs.length;
    },
    cancelAnimationFrame() {},
    addEventListener(name, callback) { calls.events[name] = callback; }
  };
  class FakeObserver {
    constructor(callback) { this.callback = callback; calls.observer = callback; }
    observe() {}
  }
  const sandbox = {
    window, document, MutationObserver: FakeObserver,
    setTimeout(callback) { calls.timers.push(callback); return calls.timers.length; },
    clearTimeout() {}
  };
  vm.createContext(sandbox);
  return {
    calls, wrapper, head, sandbox, characterStore,
    flushOne() { const callback = calls.timers.shift(); if (callback) callback(); },
    flushTimers() { while (calls.timers.length) calls.timers.shift()(); },
    tickRaf(t) {
      const callbacks = calls.rafs;
      calls.rafs = [];
      callbacks.forEach((callback) => callback(t));
    }
  };
}

function count(root, className) {
  let total = 0;
  for (const child of root.children) {
    if (child.className === className) total++;
    total += count(child, className);
  }
  return total;
}

const normal = host(false, false);
vm.runInContext(source, normal.sandbox);
vm.runInContext(source, normal.sandbox);
normal.flushTimers();
normal.sandbox.window.__bd2CarouselEnter();
normal.flushTimers();
if (normal.calls.events.resize) normal.calls.events.resize();
normal.flushTimers();
const reflection = normal.wrapper.children.find((item) => item.className === 'bd2-stage-reflection');
const sampleH = Math.round(SRC_H * Math.min(1, 960 / SRC_W));
const footRow = Math.min(sampleH, Math.floor(sampleH * FOOT_NORM) + 1);
const expectedFoot = DISPLAY_H * footRow / sampleH;
const reflectionTop = reflection && parseFloat(reflection.style.top);
const reflectionHeight = reflection && parseFloat(reflection.style.height);
const normalResult = {
  floor: count(normal.wrapper, 'bd2-stage-floor'),
  petals: count(normal.wrapper, 'bd2-stage-petal'),
  reflections: count(normal.wrapper, 'bd2-stage-reflection'),
  copies: normal.calls.copies,
  contexts: normal.calls.contexts,
  reads: normal.calls.reads,
  enters: normal.calls.enters,
  width: reflection && reflection.width,
  backingHeight: reflection && reflection.height,
  reflectionTop,
  reflectionWidth: reflection && parseFloat(reflection.style.width),
  reflectionHeight,
  reflectionBottom: reflectionTop + reflectionHeight,
  expectedFoot,
  style: normal.head.children.find((item) => item.id === 'bd2-stage-decoration-style').textContent
};
const petalsDefault = count(normal.wrapper, 'bd2-stage-petal');
const initialElement = normal.wrapper.attrs['data-bd2-element'];
normal.sandbox.window.wallpaperPropertyListener.applyUserProperties({
  petals: { value: 'on' }
});
const petalsLayer = normal.wrapper.children.find((item) => item.className === 'bd2-stage-petals');
const petalsOn = {
  layers: count(normal.wrapper, 'bd2-stage-petals'),
  petals: count(normal.wrapper, 'bd2-stage-petal'),
  chained: normal.calls.userProps.length,
  element: petalsLayer && petalsLayer.attrs['data-bd2-element']
};
normal.characterStore.selectedCharacterId = 'char000002';
if (normal.calls.observer) normal.calls.observer();
const switchedElement = normal.wrapper.attrs['data-bd2-element'];
const petalsSwitchedElement = petalsLayer && petalsLayer.attrs['data-bd2-element'];
normal.sandbox.window.wallpaperPropertyListener.applyUserProperties({
  petals: { value: 'off' }
});
const petalsOff = {
  layers: count(normal.wrapper, 'bd2-stage-petals'),
  petals: count(normal.wrapper, 'bd2-stage-petal')
};
const reflectionAfterToggle = count(normal.wrapper, 'bd2-stage-reflection');
normal.flushTimers();
normal.calls.blank = true;
reflection.style.top = '';
reflection.style.height = '';
normal.sandbox.window.__bd2CarouselEnter();
normal.flushOne();
const retryScheduled = normal.calls.timers.length > 0;
normal.calls.blank = false;
normal.flushTimers();
const recoveredHeight = parseFloat(reflection.style.height);

const liveBeforeReads = normal.calls.reads;
const FRAME_STEPS = [16.6, 16.5, 16.8, 16.4, 16.9, 16.7];
function reflectionCopiesForSecond(start) {
  const before = normal.calls.copies;
  let t = start;
  for (let i = 0; i < 60; i++) {
    t += FRAME_STEPS[i % FRAME_STEPS.length];
    normal.tickRaf(t);
  }
  return normal.calls.copies - before;
}
function applyReflectionFps(value) {
  const before = normal.calls.userProps.length;
  normal.sandbox.window.wallpaperPropertyListener.applyUserProperties({
    reflectionFps: { value }
  });
  return normal.calls.userProps.length - before;
}
const liveCopies = reflectionCopiesForSecond(0);
applyReflectionFps('15');
const liveCopies15 = reflectionCopiesForSecond(1100);
applyReflectionFps('30');
const liveCopies30 = reflectionCopiesForSecond(2200);
applyReflectionFps('60');
const liveCopies60 = reflectionCopiesForSecond(3300);
const invalidChained = applyReflectionFps('42');
const liveCopiesInvalid = reflectionCopiesForSecond(4400);
const liveReads = normal.calls.reads - liveBeforeReads;
const liveRafsPending = normal.calls.rafs.length;

const reduced = host(true, false);
vm.runInContext(source, reduced.sandbox);
reduced.flushTimers();
const reducedResult = {
  floor: count(reduced.wrapper, 'bd2-stage-floor'),
  petals: count(reduced.wrapper, 'bd2-stage-petal'),
  reflections: count(reduced.wrapper, 'bd2-stage-reflection'),
  copies: reduced.calls.copies
};
reduced.sandbox.window.wallpaperPropertyListener.applyUserProperties({
  petals: { value: 'on' }
});
const reducedPetalsOn = {
  layers: count(reduced.wrapper, 'bd2-stage-petals'),
  petals: count(reduced.wrapper, 'bd2-stage-petal'),
  reflections: count(reduced.wrapper, 'bd2-stage-reflection')
};
const failedCopy = host(false, true);
vm.runInContext(source, failedCopy.sandbox);
failedCopy.flushTimers();
console.log(JSON.stringify({
  normal: normalResult,
  element: { initialElement, switchedElement, petalsSwitchedElement },
  petalsDefault,
  petalsOn,
  petalsOff,
  reflectionAfterToggle,
  retryScheduled,
  recoveredHeight,
  liveCopies,
  liveCopies15,
  liveCopies30,
  liveCopies60,
  liveCopiesInvalid,
  invalidChained,
  liveReads,
  liveRafsPending,
  reduced: reducedResult,
  reducedPetalsOn,
  reducedRafs: reduced.calls.rafs.length,
  failedCopyReflection: count(failedCopy.wrapper, 'bd2-stage-reflection')
}));
"""


def test_stage_decoration_contract():
    assert SCRIPT.exists(), "missing stage decoration module"
    result = subprocess.run(
        ["node", "-e", HARNESS, str(SCRIPT)],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert data["normal"]["floor"] == 0, "bottom floor rings must not be rendered"
    assert ".bd2-stage-floor" not in data["normal"]["style"], \
        "floor-ring CSS must be removed from the decoration layer"
    assert data["normal"]["petals"] == 0, "petals must be off by default"
    assert data["petalsDefault"] == 0, "no petal element should mount before the property event"
    assert data["element"] == {
        "initialElement": "fire", "switchedElement": "water", "petalsSwitchedElement": "water"
    }, "stage must follow the selected character's element through the store/observer"
    assert data["petalsOn"] == {"layers": 1, "petals": 16, "chained": 1, "element": "fire"}, \
        "petals=on must mount one element-aware layer with 16 particles and chain the previous property handler"
    assert data["petalsOff"] == {"layers": 0, "petals": 0}, \
        "petals=off must remove the whole petal layer"
    assert data["reflectionAfterToggle"] == 1, \
        "toggling petals must not remove the reflection"
    assert data["normal"]["reflections"] == 1, "stage should have one reflection layer"
    assert data["normal"]["copies"] == 6, \
        "each of the three captures should copy source to sample and sample to strip"
    assert data["normal"]["reads"] == 3, "each capture should measure the foot line once"
    assert data["normal"]["contexts"] == 2 and data["normal"]["enters"] == 1, \
        "reuse one sample canvas and one strip canvas; preserve character-entry callback"
    assert data["normal"]["width"] <= 960, "reflection backing resolution must be bounded"
    assert data["normal"]["backingHeight"] < 200, \
        "reflection backing should be a cropped foot strip, not the full canvas"
    assert data["normal"]["reflectionWidth"] == 1280, \
        "reflection must use stable layout width, not the carousel-transformed rect"
    assert abs(data["normal"]["reflectionBottom"] - data["normal"]["expectedFoot"]) <= 1.5, \
        "the reflection waterline must sit on the measured foot line"
    assert data["normal"]["reflectionHeight"] < 720 * 0.25, \
        "reflection strip should cover only the lower legs"
    assert "scaleY(-1)" in data["normal"]["style"], "reflection must mirror below the floor"
    assert "transform-origin:50% 100%" in data["normal"]["style"], \
        "reflection must flip around its bottom edge"
    _style = data["normal"]["style"]
    assert "@media(prefers-color-scheme:light)" in _style and \
        "opacity:.055" in _style and "blur(2.6px) saturate(.4)" in _style, \
        "paper stage must soften the glossy mirror into a faint ink shadow"
    assert "width:12px;height:16px" in _style and "--bd2-petal-a:#f4d9a6" in _style and \
        "mix-blend-mode:screen" in _style and "--bd2-petal-glow:#e8b36a55" in _style and \
        "--bd2-stage-glow:rgba(232,179,106,.06)" in _style, \
        "default dark petals must stay restrained champagne rose-gold with soft glow"
    assert "background:radial-gradient(58% 30% at 50% 85%,var(--bd2-stage-glow),transparent 72%)" in _style, \
        "ground aura must stay one subtle pool at the character's feet"
    assert "box-shadow:0 0 10px var(--bd2-petal-glow)" in _style and "opacity:.72" in _style, \
        "base petal glow and opacity must stay subtle"
    assert "mix-blend-mode:normal" in _style and "brightness(.74)" in _style and \
        "saturate(.92)" in _style and "box-shadow:0 1px 3px rgba(90,60,30,.18)" in _style, \
        "light petals must keep the soft paper-friendly treatment"
    for token in [
        '[data-bd2-element="fire"]', '[data-bd2-element="water"]',
        '[data-bd2-element="wind"]', '[data-bd2-element="light"]',
        '[data-bd2-element="dark"]', '--bd2-petal-b:#f06522',
        '--bd2-petal-b:#4b9bd6', '--bd2-petal-b:#69b37a',
        '--bd2-petal-b:#e6b94c', '--bd2-petal-b:#5b477d',
        '--bd2-petal-glow:#ff8a3d99', '--bd2-petal-glow:#58b7ff80',
        '--bd2-petal-glow:#8fd89a66', '--bd2-petal-glow:#ffe28a99',
        '--bd2-petal-glow:#9d7ccc66', '--bd2-stage-glow:rgba(255,124,54,.11)',
        '--bd2-stage-glow:rgba(86,170,255,.10)', '--bd2-stage-glow:rgba(120,196,135,.08)',
        '--bd2-stage-glow:rgba(255,224,140,.12)', '--bd2-stage-glow:rgba(154,124,206,.10)',
        'width:6px;height:6px', 'width:7px;height:9px',
        'width:15px;height:7px', 'width:5px;height:5px', 'width:20px;height:11px',
        '[data-bd2-element="water"] .bd2-stage-petal{width:7px;height:9px;',
        '0 0 9px var(--bd2-petal-glow),',
        '0 0 12px 2px var(--bd2-petal-glow),0 0 4px var(--bd2-petal-a)',
        'opacity:.9', 'opacity:.78', 'opacity:.62',
        'bd2-ember-rise', 'bd2-water-drift', 'bd2-leaf-drift',
        'bd2-mote-fall', 'bd2-smoke-drift', '::before', '--bd2-stage-glow',
    ]:
        assert token in _style, f"element ambience CSS missing {token}"
    for token in [
        'nth-child(', 'width:27px', 'width:38px', 'width:34px',
        '--bd2-petal-glow:#e8b36acc', '--bd2-petal-glow:#ff7a2ed1',
        'opacity:.98', 'brightness(.92)', '0 0 16px 4px',
    ]:
        assert token not in _style, f"particle over-boost must stay removed: {token}"
    assert data["retryScheduled"], \
        "a blank frame during character switch should schedule a retry"
    assert data["recoveredHeight"] > 0, \
        "reflection should recover after the new character renders"
    assert 28 <= data["liveCopies"] <= 32, \
        "default reflection rate should be 30fps"
    assert 14 <= data["liveCopies15"] <= 16, \
        "reflectionFps=15 should redraw about 15 times per second"
    assert 28 <= data["liveCopies30"] <= 32, \
        "reflectionFps=30 should redraw about 30 times per second"
    assert 56 <= data["liveCopies60"] <= 63, \
        "reflectionFps=60 should redraw about 60 times per second"
    assert data["liveCopiesInvalid"] == data["liveCopies30"], \
        "an invalid reflectionFps value should fall back to 30fps"
    assert data["invalidChained"] == 1, \
        "the reflectionFps handler must chain the previous property handler"
    assert data["liveReads"] == 0, "live redraw must not read alpha per frame"
    assert data["liveRafsPending"] == 1, "live loop should keep one rAF pending"
    assert data["reducedRafs"] == 0, "reduced-motion mode must not schedule live drawing"
    assert data["reduced"] == {"floor": 0, "petals": 0, "reflections": 0, "copies": 0}, \
        "reduced-motion mode should disable moving decoration"
    assert data["reducedPetalsOn"] == {"layers": 0, "petals": 0, "reflections": 0}, \
        "reduced motion must stay petal-free even with petals=on"
    assert data["failedCopyReflection"] == 0, "failed canvas copies must fail closed"

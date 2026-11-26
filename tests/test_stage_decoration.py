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
    blank: false, observer: null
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
      if (selector === '.spine-player-canvas' || selector === 'canvas.spine-player-canvas') {
        return sourceCanvas;
      }
      return null;
    }
  };
  const window = {
    matchMedia() { return { matches: reduced }; },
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
    calls, wrapper, head, sandbox,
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

const liveBeforeCopies = normal.calls.copies;
const liveBeforeReads = normal.calls.reads;
normal.tickRaf(0);
normal.tickRaf(16);
normal.tickRaf(33);
normal.tickRaf(50);
normal.tickRaf(67);
normal.tickRaf(84);
const liveCopies = normal.calls.copies - liveBeforeCopies;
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
const failedCopy = host(false, true);
vm.runInContext(source, failedCopy.sandbox);
failedCopy.flushTimers();
console.log(JSON.stringify({
  normal: normalResult,
  retryScheduled,
  recoveredHeight,
  liveCopies,
  liveReads,
  liveRafsPending,
  reduced: reducedResult,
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
    assert data["normal"]["petals"] >= 6, "normal motion should add sparse petals"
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
    assert data["retryScheduled"], \
        "a blank frame during character switch should schedule a retry"
    assert data["recoveredHeight"] > 0, \
        "reflection should recover after the new character renders"
    assert data["liveCopies"] >= 2, "30fps live loop should redraw the reflection"
    assert data["liveReads"] == 0, "live redraw must not read alpha per frame"
    assert data["liveRafsPending"] == 1, "live loop should keep one rAF pending"
    assert data["reducedRafs"] == 0, "reduced-motion mode must not schedule live drawing"
    assert data["reduced"] == {"floor": 0, "petals": 0, "reflections": 0, "copies": 0}, \
        "reduced-motion mode should disable moving decoration"
    assert data["failedCopyReflection"] == 0, "failed canvas copies must fail closed"

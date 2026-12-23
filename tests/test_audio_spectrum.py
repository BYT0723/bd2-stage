"""Wallpaper Engine audio-spectrum behavior via a small fake host and canvas."""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "custom" / "bd2-audio-spectrum.js"

HARNESS = r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(process.argv[1], 'utf8');

function host(withApi) {
  const calls = { registrations: 0, bars: [], listener: null, events: {}, fills: [], strokes: [],
    shadows: [], light: false };
  const ctx = {
    clearRect() { this.bars.length = 0; },
    beginPath() {},
    moveTo() {},
    lineTo() {},
    stroke() {},
    setTransform() {},
    get fillStyle() { return this._fill; },
    set fillStyle(value) { this._fill = value; calls.fills.push(value); },
    get strokeStyle() { return this._stroke; },
    set strokeStyle(value) { this._stroke = value; calls.strokes.push(value); },
    set shadowColor(value) { calls.shadows.push(value); },
    fillRect(x, y, w, h) { this.bars.push({ x, y, w, h }); },
    bars: calls.bars
  };
  const canvas = {
    width: 0, height: 0, style: {}, setAttribute() {},
    getContext() { return ctx; }
  };
  const body = {
    children: [],
    appendChild(node) { this.children.push(node); }
  };
  const wrapper = {
    children: [],
    appendChild(node) { this.children.push(node); node.parentElement = this; },
    removeChild(node) { this.children = this.children.filter((child) => child !== node); }
  };
  const slot = {
    children: [], clientWidth: 300, clientHeight: 30, style: { display: 'none' },
    rect: { width: 300, height: 30 },
    getBoundingClientRect() { return this.rect; },
    appendChild(node) { this.children.push(node); node.parentElement = this; },
    removeChild(node) { this.children = this.children.filter((child) => child !== node); }
  };
  const card = { parentElement: null };
  card.appendChild = function (node) { node.parentElement = this; };
  card.appendChild(slot);
  const document = {
    body,
    head: { appendChild() {} },
    createElement(tag) { return tag === 'canvas' ? canvas : { textContent: '' }; },
    getElementById() { return null; },
    querySelector(selector) {
      if (selector === '.bd2-bg-layer') return { parentElement: wrapper };
      if (selector === '.bd2-audio-spectrum-slot') return slot;
      return null;
    }
  };
  const window = {
    innerWidth: 1280, innerHeight: 720, devicePixelRatio: 1,
    addEventListener(name, callback) { calls.events[name] = callback; },
    matchMedia() { return { matches: calls.light }; }
  };
  if (withApi) {
    window.wallpaperRegisterAudioListener = (callback) => {
      calls.registrations++;
      calls.listener = callback;
    };
  }
  const sandbox = { window, document, console };
  vm.createContext(sandbox);
  return { calls, ctx, canvas, body, wrapper, slot, sandbox };
}

const supported = host(true);
vm.runInContext(source, supported.sandbox);
vm.runInContext(source, supported.sandbox);
const samples = new Array(128).fill(0);
samples[0] = 0.8;
samples[64] = 0.3;
supported.calls.listener(samples);
const valid = {
  registrations: supported.calls.registrations,
  bars: supported.ctx.bars.length,
  firstHeight: supported.ctx.bars[0] && supported.ctx.bars[0].h,
  canvasCount: supported.slot.children.filter((node) => node === supported.canvas).length,
  stageCanvasCount: supported.wrapper.children.filter((node) => node === supported.canvas).length,
  canvasWidth: supported.canvas.width,
  slotDisplay: supported.slot.style.display
};
let malformedSafe = true;
try { supported.calls.listener([0.5]); } catch (_) { malformedSafe = false; }
supported.slot.rect.width = 180;
supported.calls.events.resize();
const resizedWidth = supported.canvas.width;
supported.calls.light = true;
supported.calls.listener(samples);
const lightValid = {
  fills: supported.calls.fills.slice(),
  strokes: supported.calls.strokes.slice(),
  shadows: supported.calls.shadows.slice()
};
supported.sandbox.window.__bd2HudPalette = {
  spectrum: {
    darkBar: '#33ccff', darkBaseline: 'rgba(51, 204, 255, 0.4)',
    darkShadow: 'rgba(51, 204, 255, 0.5)',
    paperBar: '#225588', paperBaseline: 'rgba(34, 85, 136, 0.4)',
    paperShadow: 'rgba(34, 85, 136, 0.2)'
  }
};
supported.calls.fills.length = 0;
supported.calls.strokes.length = 0;
supported.calls.shadows.length = 0;
supported.calls.light = false;
supported.calls.listener(samples);
const darkCoverValid = {
  fills: supported.calls.fills.slice(),
  strokes: supported.calls.strokes.slice(),
  shadows: supported.calls.shadows.slice()
};
supported.calls.fills.length = 0;
supported.calls.strokes.length = 0;
supported.calls.shadows.length = 0;
supported.calls.light = true;
supported.calls.listener(samples);
const lightCoverValid = {
  fills: supported.calls.fills.slice(),
  strokes: supported.calls.strokes.slice(),
  shadows: supported.calls.shadows.slice()
};
const loud = new Array(128).fill(0);
loud[0] = 1;
loud[64] = 1;
supported.sandbox.window.__bd2OwnAudioActive = true;
supported.calls.bars.length = 0;
supported.calls.listener(loud);
const ownAudioGated = {
  count: supported.calls.bars.length,
  firstHeight: supported.calls.bars[0] && supported.calls.bars[0].h
};
supported.sandbox.window.__bd2OwnAudioActive = false;
supported.calls.bars.length = 0;
supported.calls.listener(loud);
const ownAudioResumed = {
  count: supported.calls.bars.length,
  firstHeight: supported.calls.bars[0] && supported.calls.bars[0].h
};

const unsupported = host(false);
vm.runInContext(source, unsupported.sandbox);
console.log(JSON.stringify({
  valid,
  resizedWidth,
  malformedSafe,
  lightValid,
  darkCoverValid,
  lightCoverValid,
  ownAudioGated,
  ownAudioResumed,
  unsupportedCanvasCount: unsupported.wrapper.children.filter((node) => node === unsupported.canvas).length
}));
"""


def test_audio_spectrum_contract():
    assert SCRIPT.exists(), "missing custom audio spectrum module"
    result = subprocess.run(
        ["node", "-e", HARNESS, str(SCRIPT)],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert data["valid"]["registrations"] == 1, "WE audio listener must register once"
    assert data["valid"]["bars"] == 64, "stereo input must produce 64 frequency bars"
    assert data["valid"]["firstHeight"] > 0, "both channel samples must affect the spectrum"
    assert data["valid"]["canvasCount"] == 1, "duplicate script evaluation must not add canvases"
    assert data["valid"]["stageCanvasCount"] == 0, "spectrum must not be a stage-wide overlay"
    assert data["valid"]["canvasWidth"] <= 300, "canvas backing width must follow the card slot"
    assert data["valid"]["slotDisplay"] == "block", "valid audio should reveal the integrated spectrum row"
    assert data["resizedWidth"] <= 180, "canvas must resize with the compact media slot"
    assert data["malformedSafe"], "malformed host audio must not throw"
    assert "#e7bf8f" in data["lightValid"]["fills"], "dark spectrum bars must use warm champagne rose-gold"
    assert any("rgba(217, 178, 106" in s for s in data["lightValid"]["strokes"]), \
        "dark spectrum baseline must be gold"
    assert "#9c6b4f" in data["lightValid"]["fills"], "light paper spectrum bars must use bronze ink"
    assert any("rgba(132, 96, 46" in s for s in data["lightValid"]["strokes"]), \
        "light spectrum baseline must darken for parchment contrast"
    assert "#33ccff" in data["darkCoverValid"]["fills"], \
        "dark spectrum must use the cover-derived accent when available"
    assert any("rgba(51, 204, 255" in s for s in data["darkCoverValid"]["strokes"]), \
        "dark spectrum baseline must follow the cover-derived accent"
    assert "#225588" in data["lightCoverValid"]["fills"], \
        "paper spectrum must use the darker paper cover accent"
    assert any("rgba(34, 85, 136" in s for s in data["lightCoverValid"]["strokes"]), \
        "paper spectrum baseline must follow the cover-derived accent"
    assert data["ownAudioGated"]["count"] == 64 and \
        data["ownAudioGated"]["firstHeight"] < data["ownAudioResumed"]["firstHeight"], \
        "own voice audio must not feed the spectrum bars; decay while its flag is active"
    assert data["ownAudioResumed"]["firstHeight"] > data["ownAudioGated"]["firstHeight"], \
        "external audio must resume driving the spectrum once the own-audio flag clears"
    assert "__bd2OwnAudioActive" in SCRIPT.read_text(), \
        "spectrum must consume the own-audio gate flag"
    assert "unsupportedCanvasCount" in data and data["unsupportedCanvasCount"] == 0, \
        "unsupported hosts must not show fake spectrum"

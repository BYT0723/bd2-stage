"""Wallpaper Engine media card and clock behavior via a fake host DOM."""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "custom" / "bd2-now-playing.js"

HARNESS = r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(process.argv[1], 'utf8');
const RealDate = Date;

function find(root, selector) {
  const key = selector[0] === '.' ? 'className' : 'id';
  const wanted = selector.slice(1);
  for (const child of root.children) {
    if (child[key] === wanted) return child;
    const found = find(child, selector);
    if (found) return found;
  }
  return null;
}

function host(withApi) {
  const calls = {
    properties: 0, thumbnails: 0, inherited: 0,
    onProperties: null, onThumbnail: null, tick: null
  };
  const nodes = [];
  function node(tag) {
    return {
      tagName: tag, className: '', id: '', textContent: '', style: {}, attrs: {},
      children: [], parentElement: null,
      appendChild(child) { this.children.push(child); child.parentElement = this; },
      setAttribute(name, value) { this.attrs[name] = value; },
      removeAttribute(name) { delete this.attrs[name]; if (name === 'src') this.src = ''; },
      getAttribute(name) { return name === 'src' ? (this.src || null) : this.attrs[name]; }
    };
  }
  const body = node('body');
  const head = node('head');
  const document = {
    title: 'Brown Dust 2 L2D Viewer',
    body, head, documentElement: node('html'),
    createElement(tag) { const item = node(tag); nodes.push(item); return item; },
    getElementById(id) { return find(body, '#' + id) || find(head, '#' + id); },
    querySelector(selector) { return find(body, selector); }
  };
  function FixedDate() { return new RealDate(2025, 10, 26, 22, 37, 8); }
  function FakeMedia() { this.paused = true; this.ended = false; this.listeners = {}; }
  FakeMedia.prototype.play = function () { this.paused = false; return Promise.resolve(); };
  FakeMedia.prototype.pause = function () { this.paused = true; };
  FakeMedia.prototype.addEventListener = function (name, callback) {
    (this.listeners[name] = this.listeners[name] || []).push(callback);
  };
  FakeMedia.prototype.emit = function (name) {
    (this.listeners[name] || []).forEach((callback) => callback());
  };
  const window = {
    __bd2NowPlayingInstalled: false,
    addEventListener() {},
    HTMLMediaElement: { prototype: FakeMedia.prototype },
    wallpaperPropertyListener: {
      applyUserProperties() { calls.inherited++; }
    }
  };
  if (withApi) {
    window.wallpaperRegisterMediaPropertiesListener = (callback) => {
      calls.properties++;
      calls.onProperties = callback;
    };
    window.wallpaperRegisterMediaThumbnailListener = (callback) => {
      calls.thumbnails++;
      calls.onThumbnail = callback;
    };
  }
  const sandbox = {
    window, document, Date: FixedDate,
    setInterval(callback) { calls.tick = callback; return 1; },
    clearInterval() {}
  };
  vm.createContext(sandbox);
  return { calls, nodes, body, sandbox };
}

const supported = host(true);
vm.runInContext(source, supported.sandbox);
vm.runInContext(source, supported.sandbox);
supported.calls.onProperties({
  title: 'Dreaming in Pink', artist: 'Synthwave', albumTitle: 'After Hours'
});
supported.calls.onThumbnail({
  thumbnail: 'data:image/png;base64,AAAA'
});
supported.calls.tick();
const card = supported.body.children.find((item) => item.className === 'bd2-now-playing');
const clock = supported.body.children.find((item) => item.className === 'bd2-clock');
const cover = card && find(card, '.bd2-now-playing-art');
const title = card && find(card, '.bd2-now-playing-title');
const details = card && find(card, '.bd2-now-playing-details');
const spectrumSlot = card && find(card, '.bd2-audio-spectrum-slot');
const style = supported.nodes.find((item) => item.id === 'bd2-now-playing-style');
const defaultHidden = {
  card: card && card.style.display,
  clock: clock && clock.style.display
};
supported.sandbox.window.wallpaperPropertyListener.applyUserProperties({
  hud: { value: 'on' }
});
const inherited = supported.calls.inherited;
const initialMedia = {
  visible: card && card.style.display,
  clockVisible: clock && clock.style.display,
  title: title && title.textContent,
  details: details && details.textContent,
  cover: cover && cover.src,
  hasLabel: !!find(card, '.bd2-now-playing-label'),
  role: card && (card.attrs.role || null),
  live: card && (card.attrs['aria-live'] || null),
  hidden: card && (card.attrs['aria-hidden'] || null),
  hasSpectrumSlot: !!spectrumSlot,
  slotOwnedByCard: !!spectrumSlot && spectrumSlot.parentElement === card,
  style: style && style.textContent
};
const rawBase64 = 'A'.repeat(240);
supported.calls.onThumbnail({ thumbnail: rawBase64 });
const normalizedCover = cover && cover.src;
const maliciousTitle = '<img src=x onerror=alert(1)>';
supported.calls.onProperties({ title: maliciousTitle, artist: '' });
const literalTitle = title && title.textContent;
supported.calls.onThumbnail({ thumbnail: 'https://example.invalid/cover.jpg' });
const rejectedCover = cover && cover.getAttribute('src');
supported.calls.onThumbnail({});
const clearedCover = cover && cover.getAttribute('src');
// The wallpaper's own voice clips surface in WE as media events naming the page
// (no artist/album). They must not replace real metadata or reveal a stale card.
supported.calls.onProperties({ title: 'Brown Dust 2 L2D Viewer' });
const selfEventIgnored = {
  display: card && card.style.display,
  title: title && title.textContent,
  details: details && details.textContent
};
supported.calls.onProperties({ title: '', artist: '' });
const clearedMedia = {
  display: card && card.style.display,
  clock: clock && clock.style.display,
  title: title && title.textContent,
  details: details && details.textContent
};
supported.calls.onProperties({ title: 'Brown Dust 2 L2D Viewer' });
const selfOnlyHidden = {
  display: card && card.style.display,
  title: title && title.textContent
};
const ownAudio = Object.create(supported.sandbox.window.HTMLMediaElement.prototype);
ownAudio.paused = true; ownAudio.ended = false; ownAudio.listeners = {};
ownAudio.play();
const ownAudioPlayActive = supported.sandbox.window.__bd2OwnAudioActive;
ownAudio.ended = true;
ownAudio.emit('ended');
const ownAudioEndedActive = supported.sandbox.window.__bd2OwnAudioActive;
const ownAudioTwo = Object.create(supported.sandbox.window.HTMLMediaElement.prototype);
ownAudioTwo.paused = true; ownAudioTwo.ended = false; ownAudioTwo.listeners = {};
ownAudioTwo.play();
ownAudioTwo.pause();
ownAudioTwo.emit('pause');
const ownAudioPausedActive = supported.sandbox.window.__bd2OwnAudioActive;
supported.sandbox.window.wallpaperPropertyListener.applyUserProperties({
  hud: { value: 'off' }
});
const afterOff = {
  card: card && card.style.display,
  clock: clock && clock.style.display
};
const unsupported = host(false);
vm.runInContext(source, unsupported.sandbox);
const unsupportedClock = unsupported.body.children.find((item) => item.className === 'bd2-clock');
const paletteApi = supported.sandbox.window.__bd2HudPaletteFromPixels;
function solidPixels(r, g, b) {
  const data = new Uint8ClampedArray(4 * 4 * 4);
  for (let i = 0; i < data.length; i += 4) {
    data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255;
  }
  return data;
}
const redPalette = typeof paletteApi === 'function' ? paletteApi(solidPixels(220, 40, 50), 4, 4) : null;
const grayPalette = typeof paletteApi === 'function' ? paletteApi(solidPixels(128, 128, 128), 4, 4) : null;
const emptyPalette = typeof paletteApi === 'function' ? paletteApi(new Uint8ClampedArray(0), 0, 0) : null;
const palette = {
  hasApi: typeof paletteApi === 'function',
  red: redPalette, gray: grayPalette, empty: emptyPalette
};
console.log(JSON.stringify({
  registrations: [supported.calls.properties, supported.calls.thumbnails],
  cardCount: supported.body.children.filter((item) => item.className === 'bd2-now-playing').length,
  defaultHidden,
  inherited,
  initialMedia,
  normalizedCover,
  literalTitle,
  rejectedCover,
  clearedCover,
  clearedMedia,
  selfEventIgnored,
  selfOnlyHidden,
  ownAudioPlayActive,
  ownAudioEndedActive,
  ownAudioPausedActive,
  afterOff,
  time: clock && find(clock, '.bd2-clock-time').textContent,
  date: clock && find(clock, '.bd2-clock-date').textContent,
  clockRole: clock && (clock.attrs.role || null),
  noApiCard: unsupported.body.children.some((item) => item.className === 'bd2-now-playing'),
  noApiClock: unsupported.body.children.some((item) => item.className === 'bd2-clock'),
  noApiClockDisplay: unsupportedClock && unsupportedClock.style.display,
  palette
}));
"""


def test_now_playing_contract():
    assert SCRIPT.exists(), "missing custom now-playing module"
    result = subprocess.run(
        ["node", "-e", HARNESS, str(SCRIPT)],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert data["registrations"] == [1, 1], "WE media listeners must register once"
    assert data["defaultHidden"] == {"card": "none", "clock": "none"}, \
        "media card and clock must be hidden by default"
    assert data["inherited"] == 1, "the HUD property handler must chain existing WE listeners"
    assert data["initialMedia"]["visible"] == "grid" and \
        data["initialMedia"]["clockVisible"] == "block", \
        "enabling the HUD property should show media and clock"
    assert data["cardCount"] == 1, "media card should mount once"
    assert data["initialMedia"]["title"] == "Dreaming in Pink", "track title must render as text"
    assert data["initialMedia"]["details"] == "Synthwave · After Hours", \
        "artist and album must be represented"
    assert data["initialMedia"]["cover"] == "data:image/png;base64,AAAA", \
        "WE web thumbnail event must not require hasThumbnail"
    assert not data["initialMedia"]["hasLabel"], "card must not show the 'Now Playing' label"
    assert data["normalizedCover"] == "data:image/png;base64," + "A" * 240, \
        "raw Base64 thumbnail must normalize into a data URI"
    assert data["initialMedia"]["role"] == "status" and data["initialMedia"]["live"] == "polite", \
        "now-playing changes should be available to assistive technology"
    assert data["initialMedia"]["hidden"] is None, "media information must not be aria-hidden"
    assert data["initialMedia"]["hasSpectrumSlot"], "media card must own the spectrum mount point"
    assert data["initialMedia"]["slotOwnedByCard"], "spectrum mount point must stay inside the card"
    assert "max-width:min(320px" in data["initialMedia"]["style"], \
        "unified media card must stay compact"
    style = data["initialMedia"]["style"]
    assert ".bd2-clock-rule{display:block" in style, \
        "clock needs a visible hairline anchor instead of a 0x0 rule element"
    assert "rgba(217,178,106" in style and "Georgia" in style, \
        "dark HUD/clock must use the gilded serif family"
    assert "rgba(249,243,231,.9)" in style and "#2d2114" in style, \
        "light HUD must become a readable paper slip with dark ink text"
    assert ".bd2-paper-theme .bd2-now-playing" in style and \
        "html:not(.bd2-ink-theme) .bd2-now-playing" in style, \
        "HUD theme must follow the actual stage material, not OS theme alone"
    assert f".bd2-paper-theme .bd2-now-playing{{color:#32271a;text-shadow:none;" \
        f"border-color:var(--bd2-hud-accent-paper-soft,rgba(132,96,46,.38));" \
        f"background:radial-gradient(120% 100% at 0% 0%," \
        f"var(--bd2-hud-tint-paper,rgba(156,107,79,.10)),transparent 58%)," \
        f"linear-gradient(135deg,rgba(249,243,231,.9),rgba(238,227,208,.82));" in style, \
        "paper card background must stay inside the scoped rule with cover tint support"
    for token in [
        "var(--bd2-hud-accent-soft", "var(--bd2-hud-tint",
        "var(--bd2-hud-accent-paper-soft", "var(--bd2-hud-tint-paper",
    ]:
        assert token in style, f"HUD cover accent CSS missing {token}"
    assert ".bd2-paper-theme background" not in style, \
        "scoped light rules must not prefix declarations as selectors"
    nw = SCRIPT.read_text()
    for token in [
        "paletteFromPixels", "applyCoverPalette", "setHudPalette",
        "willReadFrequently", "__bd2HudPalette", "__bd2HudPaletteFromPixels",
    ]:
        assert token in nw, f"cover palette pipeline missing {token}"
    palette = data["palette"]
    assert palette["hasApi"], "now-playing must expose the pure pixel palette extractor"
    red = palette["red"]
    assert red and red.get("dark") and red.get("paper"), "vivid cover must yield dark/paper accents"
    for key in ("dark", "paper"):
        value = red[key]
        assert len(value) == 7 and value.startswith("#"), f"bad {key} accent {value!r}"
        r, g, b = int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
        assert r > g * 1.4 and r > b * 1.4, f"{key} accent must keep the cover's red hue: {value}"
    assert red["dark"] != red["paper"], "dark and paper accents must be tuned separately"
    spectrum = red.get("spectrum") or {}
    for key in ("darkBar", "darkBaseline", "darkShadow", "paperBar", "paperBaseline", "paperShadow"):
        assert spectrum.get(key), f"cover palette missing spectrum.{key}"
    assert spectrum["darkBar"] == red["dark"] and spectrum["paperBar"] == red["paper"], \
        "spectrum bars must use the same cover accents"
    assert palette["gray"] is None and palette["empty"] is None, \
        "grayscale or empty pixels must fall back to the gilded palette"
    assert "syncPaperTheme" in SCRIPT.read_text() and "data-img" in SCRIPT.read_text(), \
        "URL HUD must detect a dark WE spotlight background and keep the ink-card variant"
    assert "isPaperStage" in nw and "__bd2PaperTheme" in nw, \
        "current stage theme must be shared with spectrum and decoration scripts"
    assert "body:has(.wc-panel) .bd2-clock{opacity:0!important;visibility:hidden!important}" in style, \
        "open settings panel must hide the clock so it cannot ghost through the translucent panel"
    assert "wallpaperPropertyListener" in nw, "must sync the theme when WE background props change"
    assert data["clockRole"] == "timer", "clock should expose a non-live timer role"
    assert "@media(prefers-color-scheme:light)" in SCRIPT.read_text(), \
        "light-mode typography needs a contrast-safe palette"
    assert data["literalTitle"] == "<img src=x onerror=alert(1)>", \
        "host metadata must be rendered as text, never parsed as HTML"
    assert data["rejectedCover"] is None, "remote artwork URLs must not be loaded"
    assert data["clearedCover"] is None, "empty thumbnail events must clear stale artwork"
    assert data["clearedMedia"] == {
        "display": "none", "clock": "block", "title": "", "details": ""
    }, "empty media events must hide the card but keep the clock while HUD is enabled"
    assert data["selfEventIgnored"] == {
        "display": "grid", "title": "<img src=x onerror=alert(1)>", "details": ""
    }, "a page-title media event must not overwrite the current real track"
    assert data["selfOnlyHidden"] == {"display": "none", "title": ""}, \
        "a page-title event with no active track must keep the card hidden"
    assert data["ownAudioPlayActive"] is True, \
        "playing an HTMLMediaElement must mark the wallpaper's own audio as active"
    assert data["ownAudioEndedActive"] is False, \
        "ending the wallpaper's own audio must clear the own-audio flag"
    assert data["ownAudioPausedActive"] is False, \
        "pausing the wallpaper's own audio must clear the own-audio flag"
    for token in ("__bd2OwnAudioActive", "HTMLMediaElement", "isOwnMedia"):
        assert token in SCRIPT.read_text(), f"own-audio isolation missing {token}"
    assert data["afterOff"] == {"card": "none", "clock": "none"}, \
        "turning the HUD property off must hide both controls"
    assert data["time"] == "22:37", "clock should use local 24-hour time"
    assert data["date"] == "2025.11.26 Wed", "clock should show local date"
    assert not data["noApiCard"], "unsupported host must not show fabricated media"
    assert data["noApiClock"], "local clock should still mount outside Wallpaper Engine"
    assert data["noApiClockDisplay"] == "none", "clock must be hidden by default outside WE"
    props = json.loads((ROOT / "project.json").read_text())["general"]["properties"]
    assert "hud" in props and props["hud"]["type"] == "combo", "missing HUD combo property"
    assert props["hud"]["value"] in ("off", "0"), "HUD must default to off"
    assert {o["value"] for o in props["hud"]["options"]} == {"off", "on"}, \
        "HUD combo must offer off/on"
    assert "wallpaperPropertyListener" in SCRIPT.read_text(), \
        "now-playing module must listen for the WE HUD property"

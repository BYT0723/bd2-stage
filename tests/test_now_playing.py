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
    body, head, documentElement: node('html'),
    createElement(tag) { const item = node(tag); nodes.push(item); return item; },
    getElementById(id) { return find(body, '#' + id) || find(head, '#' + id); },
    querySelector(selector) { return find(body, selector); }
  };
  function FixedDate() { return new RealDate(2025, 10, 26, 22, 37, 8); }
  const window = {
    __bd2NowPlayingInstalled: false,
    addEventListener() {},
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
supported.calls.onProperties({ title: '', artist: '' });
const clearedMedia = {
  display: card && card.style.display,
  clock: clock && clock.style.display,
  title: title && title.textContent,
  details: details && details.textContent
};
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
  afterOff,
  time: clock && find(clock, '.bd2-clock-time').textContent,
  date: clock && find(clock, '.bd2-clock-date').textContent,
  clockRole: clock && (clock.attrs.role || null),
  noApiCard: unsupported.body.children.some((item) => item.className === 'bd2-now-playing'),
  noApiClock: unsupported.body.children.some((item) => item.className === 'bd2-clock'),
  noApiClockDisplay: unsupportedClock && unsupportedClock.style.display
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
    assert ".bd2-paper-theme .bd2-now-playing{color:#32271a;text-shadow:none;" \
        "border-color:rgba(132,96,46,.38);background:linear-gradient(135deg," \
        "rgba(249,243,231,.9),rgba(238,227,208,.82));" in style, \
        "paper card background must stay inside the scoped rule"
    assert ".bd2-paper-theme background" not in style, \
        "scoped light rules must not prefix declarations as selectors"
    assert "syncPaperTheme" in SCRIPT.read_text() and "data-img" in SCRIPT.read_text(), \
        "URL HUD must detect a dark WE spotlight background and keep the ink-card variant"
    nw = SCRIPT.read_text()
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

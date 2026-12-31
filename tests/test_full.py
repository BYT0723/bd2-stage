"""Full asset, source data, project property, and source-build contracts."""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MANIFEST = ROOT / "tasks" / "manifest.json"
VIEWER = ROOT / "viewer"
PROPS = json.loads((ROOT / "project.json").read_text())["general"]["properties"]


def test_manifest_complete():
    assert MANIFEST.exists(), "缺 tasks/manifest.json（先跑 make sync）"
    m = json.loads(MANIFEST.read_text())
    assert m["characters"] == 233, f"角色数 {m['characters']}"
    assert m["missing"] == [], f"缺失: {m['missing'][:5]}"
    assert m["upstream"].startswith("bd2l2dviewer.jelosus1.dev/standing-previews@"), m["upstream"]


def test_atlas_pages_present():
    """多页 atlas 的贴图页必须全部落盘（漏页会让角色卡在 Spine logo + 在线兜底失败）。"""
    missing = []
    for atlas in sorted((ASSETS / "spines").rglob("*.atlas")):
        for raw in atlas.read_text(errors="ignore").splitlines():
            page = raw.strip()
            if (not page or raw[:1].isspace() or ":" in page
                    or not page.lower().endswith((".png", ".webp"))):
                continue
            if not (atlas.parent / page).is_file():
                missing.append(f"{atlas.relative_to(ASSETS)} -> {page}")
    assert not missing, f"atlas 贴图页缺失 {len(missing)}: {missing[:8]}"
    assert "atlas 贴图页缺失" in (ROOT / "tools" / "verify.py").read_text(), \
        "verify.py 必须校验 atlas 贴图页"


def test_mirror_character_specs():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mirror", ROOT / "tools" / "mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    assert mirror.split_label("Palette: Miracle Present") == ("Palette", "Miracle Present")
    assert mirror.split_label("Ailee (Npc)") == ("Ailee (Npc)", "???")
    assert mirror.is_dialogue_illustration({"id": "npc-illust_talk11"}) is True
    assert mirror.is_dialogue_illustration({"id": "npc-illust_npc300702_12"}) is True
    assert mirror.is_dialogue_illustration({"id": "000004"}) is False
    assert mirror.is_dialogue_illustration({"id": "004292"}) is False
    new_ids = {
        "001297", "068001", "067203", "003502", "003694",
        "004292", "067592", "067804", "068002", "068092",
    }
    assert set(mirror.CHARACTER_EXTRAS_OVERRIDES) == new_ids
    allowed_elems = {"fire", "water", "wind", "light", "dark", "none"}
    for cid, extra in mirror.CHARACTER_EXTRAS_OVERRIDES.items():
        assert extra["elem"] in allowed_elems, cid
        names = extra["names"]
        assert names["en"] and names["zh"] and names["ja"], cid
        assert names["zh"] != names["en"], cid
        assert names["ja"] != names["en"], cid
    assert mirror.CHARACTER_EXTRAS_OVERRIDES["004292"]["names"]["zh"].startswith("帕莱特")
    assert mirror.CHARACTER_EXTRAS_OVERRIDES["068092"]["names"]["ja"].startswith("バルゼ")
    item = {
        "id": "004292",
        "label": "Palette: Miracle Present",
        "voices": {
            "JP": [
                {"line": "a", "file": {"url": "assets/audio/character-versions/aaa.wav", "bytes": 11, "sha256": "a" * 64}},
                {"line": "b", "file": {"url": "assets/audio/character-versions/bbb.webm", "bytes": 12, "sha256": "b" * 64}},
            ],
            "KR": [
                {"line": "c", "file": {"url": "assets/audio/character-versions/ccc.wav", "bytes": 13, "sha256": "c" * 64}},
            ],
            "JP_R18": [
                {"line": "r", "file": {"url": "assets/audio/character-versions/rrr.wav", "bytes": 14, "sha256": "d" * 64}},
            ],
        },
    }
    scene = {
        "media": {
            "standing": {
                "version": "4.2.43",
                "skeleton": {
                    "url": "assets/spine/prototype/h/004292/char004292.skel",
                    "bytes": 100,
                    "sha256": "e" * 64,
                },
                "atlas": {
                    "url": "assets/spine/prototype/h/004292/char004292.atlas",
                    "bytes": 20,
                    "sha256": "f" * 64,
                },
                "pages": {
                    "char004292.png": {
                        "url": "assets/spine/prototype/h/004292/char004292.png",
                        "bytes": 200,
                        "sha256": "1" * 64,
                    },
                },
            },
        },
    }
    plan = mirror.character_asset_plan(item, scene)
    assert plan["id"] == "004292"
    assert plan["char_name"] == "Palette"
    assert plan["costume_name"] == "Miracle Present"
    assert plan["spine"] == "char004292"
    assert "parse_scale" not in plan
    assert plan["audio_files"] == {
        "JP": ["004292/JP/1.wav", "004292/JP/2.webm"],
        "KR": ["004292/KR/1.wav"],
    }
    files = {entry["path"]: entry for entry in plan["files"]}
    assert files["spines/004292/char004292.skel"] == {
        "path": "spines/004292/char004292.skel",
        "url": "assets/spine/prototype/h/004292/char004292.skel",
        "bytes": 100,
        "sha256": "e" * 64,
    }
    assert files["spines/004292/char004292.atlas"]["bytes"] == 20
    assert files["spines/004292/char004292.png"]["sha256"] == "1" * 64
    assert files["audios/004292/JP/1.wav"]["bytes"] == 11
    assert files["audios/004292/JP/2.webm"]["sha256"] == "b" * 64
    assert files["audios/004292/KR/1.wav"]["url"].endswith("ccc.wav")
    assert "JP_R18" not in plan["audio_files"]
    assert not any("JP_R18" in entry["path"] for entry in plan["files"])


def test_mirror_input_validation():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mirror", ROOT / "tools" / "mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    assert mirror.absolute("assets/foo.png") == "https://bd2l2dviewer.jelosus1.dev/assets/foo.png"
    for bad in (
        "https://evil.test/a.json", "file:///etc/passwd", "//evil.test/a",
        "/assets/foo", "../secret", "assets/../secret", "assets\\foo", "", "assets/foo\n",
    ):
        try:
            mirror.absolute(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"absolute accepted unsafe URL: {bad!r}")
    assert mirror.safe_path_segment("char004292", "id") == "char004292"
    for bad in ("", ".", "..", "a/b", "a\\b", "a\x00b", "a\nb"):
        try:
            mirror.safe_path_segment(bad, "id")
        except ValueError:
            pass
        else:
            raise AssertionError(f"safe_path_segment accepted unsafe segment: {bad!r}")

    item = {"id": "004292", "label": "Palette: Miracle Present", "voices": {}}
    scene = {
        "media": {
            "standing": {
                "skeleton": {"url": "assets/spine/x/char004292.skel", "bytes": 1, "sha256": "a" * 64},
                "atlas": {"url": "assets/spine/x/char004292.atlas", "bytes": 1, "sha256": "b" * 64},
                "pages": {
                    "char004292.png": {"url": "assets/spine/x/char004292.png", "bytes": 1, "sha256": "c" * 64},
                },
            },
        },
    }
    mirror.character_asset_plan(item, scene)

    def expect_invalid(plan_item, plan_scene):
        try:
            mirror.character_asset_plan(plan_item, plan_scene)
        except ValueError:
            return
        raise AssertionError("character_asset_plan accepted unsafe upstream data")

    expect_invalid({**item, "id": "../004292"}, scene)
    expect_invalid(item, {
        "media": {"standing": {
            **scene["media"]["standing"],
            "pages": {"..": scene["media"]["standing"]["pages"]["char004292.png"]},
        }},
    })
    expect_invalid({**item, "voices": {"JP": [{"file": {
        "url": "assets/audio/x/evil.exe", "bytes": 1, "sha256": "d" * 64,
    }}]}}, scene)


def test_mirror_upstream_live():
    """镜像必须直接读取当前上游站点数据，不再固定到已失效的旧提交。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mirror", ROOT / "tools" / "mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    assert mirror.UPSTREAM_ORIGIN == "https://bd2l2dviewer.jelosus1.dev"
    assert mirror.UPSTREAM == "bd2l2dviewer.jelosus1.dev/standing-previews"
    assert not hasattr(mirror, "UPSTREAM_COMMIT")
    assert "index.json" not in mirror.UPSTREAM
    m = json.loads(MANIFEST.read_text())
    assert m["upstream"].startswith(mirror.UPSTREAM + "@"), f"manifest upstream 未标记上游修订: {m.get('upstream')}"
    maps = m["spine_audio_maps"]
    assert maps["spine"]["004292"] == "char004292"
    assert maps["audio"]["004292"]["JP"][0].endswith(".wav")
    assert maps["audio"]["004302"]["JP"][0].endswith(".webm")


def test_source_character_data():
    node = r"""
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import fs from 'node:fs'
const server = await createServer({ root: process.cwd(), server: { middlewareMode: true }, appType: 'custom', logLevel: 'silent' })
try {
  const mod = await server.ssrLoadModule('/src/data/characterExtras.ts')
  assert.equal(mod.characterOrder.length, 233)
  const order = JSON.parse(fs.readFileSync('../tasks/char_order.json', 'utf8'))
  assert.deepEqual(mod.characterOrder, order)
  assert.ok(mod.characterOrder.every(id => !id.startsWith('npc-illust_')), 'dialogue illustrations should not sync')
  const allowed = new Set(['fire', 'water', 'wind', 'light', 'dark', 'none'])
  for (const id of mod.characterOrder) {
    assert.ok(mod.characterExtras[id], 'missing ' + id)
    assert.ok(allowed.has(mod.characterExtras[id].elem), 'bad elem ' + id)
    for (const lang of ['zh', 'ja', 'en']) assert.ok(mod.characterExtras[id].names[lang], id + ' ' + lang)
  }
  for (const id of ['004292', '068092', '001297']) {
    assert.ok(mod.characterOrder.includes(id), 'missing new id ' + id)
    assert.notEqual(mod.characterExtras[id].names.zh, mod.characterExtras[id].names.en, id + ' zh fallback')
    assert.notEqual(mod.characterExtras[id].names.ja, mod.characterExtras[id].names.en, id + ' ja fallback')
  }
  assert.ok(mod.characterExtras['004292'].names.zh.startsWith('帕莱特'))
  assert.ok(mod.characterExtras['004292'].names.ja.startsWith('パレット'))
  assert.ok(mod.characterExtras['068092'].names.zh.startsWith('斐杰'))
  assert.ok(mod.characterExtras['068092'].names.ja.startsWith('バルゼ'))
  assert.ok(mod.characterExtras['400070'].names.zh.startsWith('内肯'))
  assert.ok(mod.characterExtras['000001'].names.zh.startsWith('罗什'))
  console.log('character data PASS')
} finally { await server.close() }
"""
    result = subprocess.run(["node", "--input-type=module", "-e", node],
                            cwd=VIEWER, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, f"node failed:\n{result.stdout}\n{result.stderr}"
    assert "character data PASS" in result.stdout


def test_no_legacy_runtime_files():
    for rel in [
        "tools/patch.py", "tools/check_fav_random.py", "tools/gen_characters.py",
        "custom", "assets/bd2-data.js", "assets/index-Dsqno3tX.js",
        "assets/index-CqczJBgX.css",
    ]:
        assert not (ROOT / rel).exists(), f"legacy runtime path should be removed: {rel}"
    for path in (ROOT / "assets").glob("bd2-*.js"):
        raise AssertionError(f"legacy copied script still present: {path.name}")


def test_source_voice_panel_and_property():
    panel = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    props = (VIEWER / "src" / "utils" / "wallpaperProperties.ts").read_text()
    settings = (VIEWER / "src" / "stores" / "settingsStore.ts").read_text()
    assert "日本語" in panel and "한국어" in panel
    assert "setAudioLanguage(option.value)" in panel
    assert "bd2-voice-seg" in panel
    assert "audioLanguage" in props and "setAudioLanguage('JP')" in props and "setAudioLanguage('KR')" in props
    assert "setAudioLanguage" in settings and "bd2-l2d-viewer-settings" in settings
    p = PROPS["audioLanguage"]
    assert p.get("type") == "combo"
    vals = [o.get("value") for o in p.get("options", [])]
    assert "JP" in vals and "KR" in vals
    assert p.get("value") in ("JP", "0")


def test_webgl_context_reuse_and_memory_patches():
    player = (VIEWER / "src" / "utils" / "wallpaperSpinePlayer.ts").read_text()
    viewer = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    carousel = (VIEWER / "src" / "utils" / "wallpaperCarousel.ts").read_text()
    carousel_layer = (VIEWER / "src" / "utils" / "wallpaperCarouselLayer.ts").read_text()
    assert "__bd2SpineCanvas" in player
    assert "data-bd2-spine-host" in viewer
    assert "querySelector<HTMLElement>('[data-bd2-spine-host]')" in player
    assert "host.appendChild(shared)" in player
    assert "canvas.replaceWith(shared)" not in player
    assert "antialias: false" in player and "depth: false" in player
    assert "WEBGL_lose_context" not in player
    assert "endCarouselTransition" in carousel
    assert "releaseCarouselSnapshot" in carousel_layer and "deleteTexture" in carousel_layer
    assert "canvas.width = 0" not in carousel and "drawImage" not in carousel
    assert "if (!store.selectedLayerName || !store.layerSelectionEnabled)" in viewer
    assert "hidden.width = 0" in viewer and "hidden.height = 0" in viewer
    assert "scale: char.parseScale" not in viewer
    assert "character.audioFiles" in viewer
    assert "updateWorldTransform(Physics.update)" in viewer
    assert "updateWorldTransform()" not in viewer


def test_project_properties_gilded_and_layers():
    def close_color(name, hex_color):
        want = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        got = [float(part) for part in PROPS[name]["value"].split()]
        assert len(got) == 3, f"{name} must be RGB triplet"
        assert all(abs(a - b) < 0.002 for a, b in zip(got, want)), name

    close_color("uiAccent", "#d9b26a")
    close_color("uiButtonBg", "#1c1710")
    close_color("uiButtonDot", "#d9b26a")
    close_color("uiPanelBg", "#12100b")
    close_color("uiPanelText", "#f2ead8")
    assert PROPS["roleOffsetX"]["value"] == 5 and PROPS["roleOffsetY"]["value"] == -5
    assert PROPS["roleScale"]["value"] == 80
    assert PROPS["volume"]["value"] == 35
    for name in (
        "bgColor", "background", "background_dark", "foreground", "foregroundOpacity",
        "shadowOffsetX", "shadowOffsetY", "shadowScale",
    ):
        assert name not in PROPS, f"legacy background property should be removed: {name}"
    assert "logoScale" not in PROPS
    template_props = json.loads((ROOT / "templates" / "project.json").read_text())["general"]["properties"]
    for name in ("bgColor", "bgImage", "background", "background_dark", "foreground"):
        assert name not in template_props, f"legacy template property should be removed: {name}"
    assert PROPS["fps"]["value"] == "refresh"
    assert PROPS["fpsIdle"]["value"] == "30"
    assert PROPS["hud"]["value"] == "off" and "petals" not in PROPS
    assert [o["value"] for o in PROPS["reflectionFps"]["options"]] == ["15", "30", "60"]
    assert PROPS["reflectionFps"]["value"] == "30"
    assert PROPS["stageTheme"]["type"] == "combo"
    assert PROPS["stageTheme"]["value"] == "auto"
    assert [o["value"] for o in PROPS["stageTheme"]["options"]] == ["auto", "ink", "paper"]
    assert PROPS["compactPanel"]["type"] == "combo"
    assert PROPS["compactPanel"]["value"] == "off"
    assert [o["value"] for o in PROPS["compactPanel"]["options"]] == ["off", "on"]


def test_readme_and_commands():
    readme = (ROOT / "README.md").read_text()
    makefile = (ROOT / "Makefile").read_text()
    assert "make patch" not in readme, "README must not document retired make patch"
    assert "make build" in readme and "make viewer" in readme
    assert "viewer/" in readme and "pnpm install --frozen-lockfile" in readme
    assert "custom/" not in readme.replace("不含 custom/", ""), "README must not describe custom scripts as tracked runtime"
    assert "make build" in makefile and "tools/stamp.py" in makefile
    assert "patch:" not in makefile and "check_fav_random" not in makefile
    assert "sync:" in makefile and "gen_characters.py" not in makefile
    assert "Wallpaper Engine" in readme and "wallpaperRegisterAudioListener" in readme
    assert "wallpaperRegisterMediaPropertiesListener" in readme
    assert "PixiJS" in readme and "程序化舞台" in readme and "韩语" in readme
    assert "浅色纸签" in readme and "舞台主题" in readme and "data-stage-theme" not in readme
    assert "紧凑面板" in readme
    assert "233" in readme and "standing-previews" in readme
    assert "6dba5e6c4953261bd49414033758c69f356aa7b0" not in readme
    assert "make bg" not in readme and "背景（配套壁纸）" not in readme
    assert "中 / 日 / 英三语" not in readme and "背景图片" not in readme

    for rel in [
        "backgrounds", "tools/gen_background.py", "tools/gen_light_overlay.py",
        "tools/gen_spotlight_loop.py",
    ]:
        assert not (ROOT / rel).exists(), f"legacy background asset/generator should be removed: {rel}"
    assert "\nbg:" not in makefile

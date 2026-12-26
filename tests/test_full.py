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
    assert m["characters"] == 234, f"角色数 {m['characters']}"
    assert m["missing"] == [], f"缺失: {m['missing'][:5]}"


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


def test_mirror_atlas_pages():
    import importlib.util, tempfile
    from unittest import mock
    spec = importlib.util.spec_from_file_location("mirror", ROOT / "tools" / "mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    with tempfile.TemporaryDirectory() as td:
        assets = pathlib.Path(td)
        p = assets / "a.atlas"
        p.write_text("a.png\nsize:1,1\nfilter:Linear,Linear\nregion\nb_2.png\nsize:2,2\n")
        assert mirror.atlas_pages(p) == ["a.png", "b_2.png"]
        d = assets / "spines" / "003403"
        d.mkdir(parents=True)
        (d / "char003403.atlas").write_text(
            "char003403.png\nsize:1,1\nchar003403_2.png\nsize:2,2\n")
        with mock.patch.object(mirror, "MIRROR", assets), \
                mock.patch.object(mirror, "BASES", ["https://example.test/assets"]):
            jobs = mirror.atlas_page_tasks(
                ["003403"], {"003403": "char003403"},
                {"spines/003403/char003403.png"})
        assert jobs == [(0, "spines/003403/char003403_2.png", d / "char003403_2.png",
                         ["https://example.test/assets/spines/003403/char003403_2.png"])]


def test_mirror_upstream_pinned():
    """上游 main 已删除旧素材；镜像必须钉在仍含旧版素材的提交并保留多源回退。"""
    import importlib.util
    commit = "6dba5e6c4953261bd49414033758c69f356aa7b0"
    spec = importlib.util.spec_from_file_location("mirror", ROOT / "tools" / "mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    assert mirror.UPSTREAM_COMMIT == commit
    assert mirror.UPSTREAM == f"Jelosus2/BD2-L2D-Viewer@{commit}"
    assert len(mirror.BASES) >= 2 and len(set(mirror.BASES)) == len(mirror.BASES)
    assert all(commit in b for b in mirror.BASES), mirror.BASES
    assert not any("@main" in b or "jelosus2.github.io" in b for b in mirror.BASES)
    assert any("cdn.jsdelivr.net/gh/Jelosus2/BD2-L2D-Viewer@" in b for b in mirror.BASES)
    assert any("raw.githubusercontent.com/Jelosus2/BD2-L2D-Viewer/" in b for b in mirror.BASES)
    m = json.loads(MANIFEST.read_text())
    assert m["upstream"] == mirror.UPSTREAM, f"manifest upstream 未钉住: {m.get('upstream')}"


def test_source_character_data():
    node = r"""
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import fs from 'node:fs'
const server = await createServer({ root: process.cwd(), server: { middlewareMode: true }, appType: 'custom', logLevel: 'silent' })
try {
  const mod = await server.ssrLoadModule('/src/data/characterExtras.ts')
  assert.equal(mod.characterOrder.length, 234)
  const order = JSON.parse(fs.readFileSync('../tasks/char_order.json', 'utf8'))
  assert.deepEqual(mod.characterOrder, order)
  const allowed = new Set(['fire', 'water', 'wind', 'light', 'dark', 'none'])
  for (const id of mod.characterOrder) {
    assert.ok(mod.characterExtras[id], 'missing ' + id)
    assert.ok(allowed.has(mod.characterExtras[id].elem), 'bad elem ' + id)
    for (const lang of ['zh', 'ja', 'en']) assert.ok(mod.characterExtras[id].names[lang], id + ' ' + lang)
  }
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
    assert "__bd2SpineCanvas" in player
    assert "canvas.replaceWith(shared)" in player
    assert "antialias: false" in player and "depth: false" in player
    assert "WEBGL_lose_context" not in player
    assert "releaseSnapshot" in carousel and "canvas.width = 0" in carousel and "canvas.height = 0" in carousel
    assert "if (!store.selectedLayerName || !store.layerSelectionEnabled)" in viewer
    assert "hidden.width = 0" in viewer and "hidden.height = 0" in viewer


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
    assert PROPS["hud"]["value"] == "off" and PROPS["petals"]["value"] == "off"
    assert [o["value"] for o in PROPS["reflectionFps"]["options"]] == ["15", "30", "60"]
    assert PROPS["reflectionFps"]["value"] == "30"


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
    assert "make bg" not in readme and "背景（配套壁纸）" not in readme
    assert "中 / 日 / 英三语" not in readme and "背景图片" not in readme

    for rel in [
        "backgrounds", "tools/gen_background.py", "tools/gen_light_overlay.py",
        "tools/gen_spotlight_loop.py",
    ]:
        assert not (ROOT / rel).exists(), f"legacy background asset/generator should be removed: {rel}"
    assert "\nbg:" not in makefile

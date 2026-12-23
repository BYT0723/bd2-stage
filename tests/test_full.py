"""全量素材与补丁的校验（配合 tools/verify.py）。"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MANIFEST = ROOT / "tasks" / "manifest.json"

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

def test_gen_characters_creates_assets_dir():
    """全新 clone 没有 assets/，make sync 第一步必须能自己建目录。"""
    import shutil, subprocess, sys, tempfile
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        (root / "tools").mkdir()
        (root / "tasks").mkdir()
        shutil.copy(ROOT / "tools" / "gen_characters.py", root / "tools")
        for name in ("bundle-reference.js.txt", "char_order.json"):
            shutil.copy(ROOT / "tasks" / name, root / "tasks")
        subprocess.run([sys.executable, str(root / "tools" / "gen_characters.py")],
                       check=True, capture_output=True)
        assert (root / "assets" / "bd2-data.js").is_file()

def test_bundle_patched():
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "function T_(e){return!0}" in js, "补丁未应用"
    assert "logoVisible:!1" in js, "Logo 未关闭"
    assert "cdn.jsdelivr.net" in js, "兜底不应被删"
    assert "bd2AudioPool" in js, "语音元素未复用（换人次数一多会堆积 Audio）"
    assert "t.preload=`none`" in js, "语音应在点击时才加载"
    assert "t.onerror=()=>" in js, "复用元素必须覆盖监听器，不能 addEventListener 叠加"
    assert "bd2Bg.img=rb(String(t??``))" in js, "背景属性未接线"
    assert "bd2Fg.img=rb(String(t??``))" in js, "前景属性未接线"
    assert "bd2Apply(1)" in js, "属性下发必须 force（否则被旧手选值拦死）"
    props = json.loads((ROOT / "project.json").read_text())["general"]["properties"]
    for name, p in props.items():
        if p.get("type") == "file" and name.startswith("background"):
            assert name in js, f"背景属性 {name} 在 bundle 里没接线（改名必死）"
    assert "BD2_BG_AUTO" in js, "背景默认值未注入"
    assert "var BD2_BG_AUTO" in js, "BD2_BG_AUTO 必须用 var 声明（漏写会在模块严格模式下 ReferenceError 白屏）"
    assert "bgImageLight" not in js, "旧图片属性未移除"
    assert "bgVideo" not in js, "旧视频属性未移除（customBackgroundVideo 除外）"
    assert "customBackgroundVideo" in js, "视频背景状态位未注入"
    assert "bd2Video(" in js, "视频背景 applier 未注入"
    assert "background_dark" not in js, "旧深色背景属性未移除"
    assert "foreground_dark" not in js, "旧深色前景属性未移除"
    assert "bd2Dark" not in js, "深色跟随逻辑未移除"
    assert "bd2Fg" in js, "前景槽位未注入"
    assert "bd2Light(" in js, "前景渲染未注入"
    assert "bd2FgApply" in js, "前景 applier 未注入"
    assert "mix-blend-mode:screen" in js, "前景必须 screen 混合"
    assert "opacity:.45" in js, "前景默认必须 0.45（过曝修复后降档）"
    assert "opacity:.6" not in js, "前景写死 0.6 已移除（改走滑块）"
    assert "bd2LightOp(" in js, "前景透明度 applier 未注入"
    assert "foregroundOpacity:[`foregroundOpacity`,!0]" in js, "前景透明度 tb 映射未注入"
    assert "h.foregroundOpacity" in js, "前景透明度没进 watcher（拖滑块不实时）"
    assert "customForegroundVideo" in js, "前景视频状态位未注入"
    assert "foreground" in props and props["foreground"].get("type") == "file", "前景属性缺失"
    assert "foreground" in js, "前景属性在 bundle 里没接线"
    assert "foregroundOpacity" in props and props["foregroundOpacity"].get("type") == "slider", "灯光强度属性缺失"
    assert props["foregroundOpacity"].get("value") == 45, "灯光强度默认必须是 45"
    assert props["foregroundOpacity"].get("min") == 0 and props["foregroundOpacity"].get("max") == 100, "灯光强度范围必须是 0-100"
    assert "foregroundOpacity" in js, "灯光强度在 bundle 里没接线"
    assert "background_dark" not in props, "旧 background_dark 未移除"
    assert "foreground_dark" not in props, "旧 foreground_dark 未移除"
    for p in sorted((ROOT / "backgrounds").glob("bd2-light-*-2560x1440.jpg")):
        assert p.stat().st_size < 1024 * 1024, f"{p.name} 超 1MB"
    assert "bd2-fg-shadow" in js, "接地影层未注入"
    assert "bd2Shadow(" in js, "接地影函数未注入"
    assert "h.shadowOffsetX,h.shadowOffsetY,h.shadowScale" in js, "接地影没跟随位移/大小属性"
    assert "st.shadowScale" in js, "接地影没读 shadowScale（尺寸系数未接线）"
    assert "shadowScale:[`shadowScale`,!1]" in js, "阴影大小 tb 映射未注入"
    assert "bd2Shadow(),bd2LightOp()})" in js, "接地影/灯光强度没跟上 watcher"
    assert "z-index:5" in js, "接地影必须在背景之上、人物之下（z-index:5）"
    assert "radial-gradient(closest-side,rgba(0,0,0,.75)" in js, "接地影渐变未注入"
    assert "maskImage=m" in js, "灯光层没挖洞，影子会被 screen 洗掉"
    for name in ("shadowOffsetX", "shadowOffsetY"):
        assert name in props and props[name].get("type") == "slider", f"{name} 属性缺失"
        assert name in js, f"{name} 在 bundle 里没接线"
    assert "shadowScale" in props and props["shadowScale"].get("type") == "slider", "shadowScale 属性缺失"
    assert props["shadowScale"].get("value") == 100, "阴影大小默认必须是 100"
    assert props["shadowScale"].get("min") == 0 and props["shadowScale"].get("max") == 200, "阴影大小范围必须是 0-200"
    assert "window.__bd2CarouselSwap" in js, "换人转盘出场钩子未注入（make patch）"
    assert "window.__bd2CarouselEnter" in js, "换人转盘入场钩子未注入（make patch）"

def test_voice_panel():
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "bd2Voice" in js, "控制面板语音接线未注入（make patch）"
    assert "日本語" in js and "한국어" in js, "面板语音文案缺失（make patch）"
    assert js.count("bd2Voice(") >= 2, "面板 JP/KR 两档都没接上 setAudioLanguage"
    # 回归：语音按钮文本必须是 Se(...) 直传 + 11,oy（nameLang 同款），
    # 数组包裸字符串（},[Se(...)]）在 block 收集路径下渲染为空按钮（2026-11-01 实测）。
    assert "},[Se(e.l)]" not in js, "语音按钮用了数组包裸字符串，渲染为空（改走 Se 直传）"
    assert "Se(e.l),11,oy" in js, "语音按钮没走 Se 直传 + 11,oy 形态"
    # 回归：语音 seg 与角色名语言 seg 同类名，外挂 curLang 靠全局索引判语言会错位
    # （语音 KR→误判 ja）。语音 seg 必须带可排除标记。
    assert "bd2-voice-seg" in js, "语音 seg 缺 bd2-voice-seg 标记（make patch）"


def test_voice_property():
    import json
    props = json.loads((ROOT / "project.json").read_text())["general"]["properties"]
    assert "audioLanguage" in props, "WE 语音属性缺失（project.json）"
    p = props["audioLanguage"]
    assert p.get("type") == "combo", "语音属性必须是 combo 下拉"
    vals = [o.get("value") for o in p.get("options", [])]
    assert "JP" in vals and "KR" in vals, "combo 选项必须含 JP/KR"
    assert p.get("value") in ("JP", "0"), "combo 默认必须是 JP（首项）"
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "n==`audioLanguage`" in js, "fb() 没接 audioLanguage 属性（make patch）"
    assert "bd2Voice(`JP`)" in js and "bd2Voice(`KR`)" in js, "fb() 归一化没调 bd2Voice"


def test_audio_patch_fingerprint():
    ref = (ROOT / "tasks" / "bundle-reference.js.txt").read_text()
    assert "t.preload=`auto`" in ref, "原始 bundle 指纹变化，需复核语音补丁点"
    assert "function Vn(){let e=Ln()" in ref, "原始 Vn 指纹变化，需复核语音补丁点"

def test_webgl_context_reuse():
    """换人必须复用同一个 canvas/context：每次新建 context 会永久占 4 个 dmabuf
    （实测 loseContext + canvas 缩 0 都不归还，只有整页销毁才收回）。"""
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "window.__bd2SpineCanvas" in js, "SpinePlayer 未复用 canvas（make patch）"
    assert js.count("window.__bd2SpineCanvas") == 2, "缓存读写应各一处"
    assert "_c.parentNode.replaceChild(_g,_c)" in js, "复用时必须把缓存 canvas 换进新容器"
    assert "WEBGL_lose_context" not in js, "loseContext 实测不归还（WebKit），不要再用"
    car = (ASSETS / "bd2-carousel.js").read_text()
    assert "releaseSnapshot" in car, "转盘快照画布未释放（每次换人一张整屏 canvas）"
    assert "c.width = 0" in car and "c.height = 0" in car, "快照画布必须缩到 0 才立刻还缓冲"
    p = (ROOT / "tools" / "patch.py").read_text()
    assert "__bd2SpineCanvas" in p, "patch.py 未登记 context 复用补丁"

def test_memory_patches():
    """显存/内存瘦身：2D 渲染用不到 MSAA 和深度缓冲，图层高亮画布在壁纸模式
    下也每帧白清一整屏。实测（780M 核显）合计省 ~160MB GTT。"""
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "antialias:!1,depth:!1" in js, "WebGL 没关掉无用的 MSAA/深度缓冲（make patch）"
    assert "function er(){var _r=h.selectedLayerName;" in js, "图层高亮画布未按需创建（make patch）"
    assert "_c.width=0;_c.height=0" in js, "未选中图层时必须把 overlay 画布缩到 0 还缓冲"
    # 守卫必须在 resize/clearRect 之前，否则每帧仍会清一整屏
    guard = js.index("function er(){var _r=h.selectedLayerName;")
    resize = js.index("e.width!==t.width", guard)
    assert guard < resize, "overlay 守卫必须在 resize/clear 之前"
    p = (ROOT / "tools" / "patch.py").read_text()
    assert "关闭无用 MSAA/深度缓冲" in p, "patch.py 未登记 MSAA/深度缓冲补丁"
    assert "图层高亮画布按需创建" in p, "patch.py 未登记 overlay 画布补丁"

def test_gilded_we_defaults():
    """Wallpaper Engine 首次打开必须直接得到墨金主题，而不是旧版浅底紫色控件。"""
    props = json.loads((ROOT / "project.json").read_text())["general"]["properties"]

    def close_color(name, hex_color):
        want = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        got = [float(part) for part in props[name]["value"].split()]
        assert len(got) == 3, f"{name} 必须是 RGB 三元组"
        assert all(abs(a - b) < 0.002 for a, b in zip(got, want)), \
            f"{name} 默认色应为 {hex_color}，实际 {props[name]['value']}"

    close_color("uiAccent", "#d9b26a")
    close_color("uiButtonBg", "#1c1710")
    close_color("uiButtonDot", "#d9b26a")
    close_color("uiPanelBg", "#12100b")
    close_color("uiPanelText", "#f2ead8")
    assert props["roleOffsetX"]["value"] == 5 and props["roleOffsetY"]["value"] == -5, \
        "默认偏移应为 5% / -5%（raw percent，与滑块范围 -50..50 一致）"
    assert props["roleScale"]["value"] == 80, "默认角色缩放保持 80%"


def test_bundle_offset_and_ball_geometry_patches():
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "function bd2Pct(" in js, "偏移输入换算补丁缺失（typed 5% 曾存成 0.05 并显示 500%）"
    assert "value:ie(V(t).roleOffsetX/100)" in js, "水平偏移显示曾把 5 乘成 500%"
    assert "value:ie(V(t).roleOffsetY/100)" in js, "垂直偏移显示曾把 -5 乘成 -500%"
    assert "onChange:i[3]||=e=>bd2Pct(V(t),`roleOffsetX`,e,-50,50)" in js, \
        "水平偏移数字输入必须按 raw percent 写回"
    assert "onChange:i[5]||=e=>bd2Pct(V(t),`roleOffsetY`,e,-50,50)" in js, \
        "垂直偏移数字输入必须按 raw percent 写回"
    assert "Ky=24,qy=70" in js, "悬浮球自动停靠时应保留约 24px 可见月牙"
    assert "r=G(()=>M_(t.nameLang)),i=34,a=B(!1)" in js, \
        "悬浮球悬停应展开到约 34px，比停靠更明显"


def test_camera_resize_fix():
    """xwallpaper 首次设壁纸人物很小、刷新才好：webkit 窗口先小后大，
    success 按小画布算出 _e 后 resize 不重算，人物按 vh0/vh1 缩小。
    lr() 必须每次按当前画布重算 _e 并同步 viewport，resize 必须调 lr()。"""
    js = (ASSETS / "index-Dsqno3tX.js").read_text()
    assert "_rs=Number(h.roleScale)" in js, "lr() 未 guard roleScale（make patch）"
    assert "he.viewportWidth=_sc.viewportWidth" in js, "lr() 未同步最新 viewport（make patch）"
    assert "_e=_a>_v?_p/_gw:_m/_gh" in js, "lr() 未按当前画布重算 _e（make patch）"
    assert "window.addEventListener(`resize`,()=>{try{lr()}" in js, "resize 没调 lr()（make patch）"
    p = (ROOT / "tools" / "patch.py").read_text()
    assert "相机基准跟随窗口重算" in p, "patch.py 未登记相机重算补丁"
    assert "窗口变化时重算相机" in p, "patch.py 未登记 resize 调 lr 补丁"

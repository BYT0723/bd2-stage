"""收藏+随机：静态测试（DOM 行为靠手动清单验证）。"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUSTOM = ROOT / "custom"
LIVE = pathlib.Path(__file__).resolve().parent.parent
DIST = LIVE

def _db():
    src = (LIVE / "assets" / "bd2-data.js").read_text()
    return json.loads(src.split("=", 1)[1].rstrip().rstrip(";"))

def test_characters_data():
    db = _db()
    order = json.load(open(ROOT / "tasks" / "char_order.json"))
    assert db["order"] == order, "顺序必须=bundle 顺序"
    assert {v for v in db["elem"].values()} <= {"fire", "water", "wind", "light", "dark", "none"}
    assert len(db["names"]) == len(order), "每个角色都要有三语言名"

def test_npc_names_zh():
    names = _db()["names"]
    assert names["400070"]["zh"].startswith("内肯"), names["400070"]["zh"]
    assert names["000001"]["zh"].startswith("罗什")

def test_inject_script():
    s = (CUSTOM / "bd2-fav-random.js").read_text()
    for sel in [".wc-list__item", ".wc-listnav", "bd2-wallpaper-favs", "MutationObserver"]:
        assert sel in s, f"缺 {sel}"
    assert "T_(" not in s, "外挂不得碰 bundle 内部函数"
    m = s.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in m and "https://" not in m, "外挂不得有远程请求（SVG命名空间除外）"
    assert "fetch(" not in s, "file协议下fetch会被拦，数据必须内联"
    assert "__bd2fav" in s, "缺启动标记"
    assert ":scope > .bd2-bar" not in s, "bar存在性检查不能用:scope限定"
    assert "idFromButton" in s and "cleanText" in s, "必须文本→id映射"
    assert "wc-elems" in s, "收藏开关必须并入属性行"
    assert "buildIndex" in s, "名字映射必须走预建索引（避免每帧 O(n)）"
    assert "pendingClear" in s, "清属性过滤不得用时间窗猜测"
    assert "lastFavKey" in s, "自建列表渲染必须有key守卫"
    assert "renderFavList" in s, "收藏必须是自建独立列表（自有分页）"
    assert "positionTools" in s, "工具行须按当前模式摆到分页行之前"
    assert ".bd2-tools{display:flex" in s, "三个随机控件必须在同一行"
    assert "批量连点" in s, "翻页必须批量连点"
    assert "heartSvg" in s, "图标须用SVG+填充色"
    assert "bd2-tri--left" in s and "bd2-tri--right" in s, "翻页须用三角图标（与 wc-tri 统一）"
    assert "\u2039" not in s and "\u203a" not in s, "翻页不得用 ‹ › 文字符号"
    assert "d9b26a29" not in s and "d9b26a14" not in s, "hover 禁止半透明洗底（会透出面板底色）"
    assert ".bd2-timer-toggle.on:hover{background:#d9b26a}" in s, "开启态 hover 必须锁住金底深字"
    assert "bd2-fav.on svg{fill:#f43f5e" in s, "收藏入口开启态心形必须红填（与行内红心一致）"
    assert ".bd2-heart.on svg{fill:#f43f5e;stroke:#9f1239}" in s, "已收藏红心必须带深红描边"
    assert "data-tip" not in s and ".bd2-tip" not in s, "tooltip 已全部禁用，不得残留"
    assert "stripTitles" in s and "removeAttribute('title')" in s, "全页 title 必须剥掉（含上游节点）"
    assert ".wc-list__item>.wc-list__name" in s, "长名字必须可压缩"
    assert "nextPick" in s and "bagKey" in s, "随机必须用洗牌袋，一轮内不重复"
    assert "timerFire" in s and "startTimer" in s, "定时随机缺失"
    assert "getClientRects" in s, "定时暂停必须按面板可见性判断（不能用 document.hidden）"
    assert "timerNextAt = 0" in s and "timerUi = null" in s, "定时器状态变量必须声明（严格模式下未声明会中断整脚本）"
    assert "piniaCharStore" in s and "__vue_app__" in s, "换人不得依赖面板列表（面板关闭时列表不存在）"
    assert "setCharacter" in s, "随机/收藏/定时必须走 setCharacter"
    assert "TIMER_STEPS = [300, 900, 3600]" in s, "间隔档位必须是 5 分/15 分/1 小时"
    assert "secsLabel" in s, "间隔必须带单位"
    assert ".wp-logo{display:none!important}" in s, "Logo 渲染必须被移除"
    assert ".wc-foldrow{display:none!important}" in s, "Logo 配置分组必须被移除"
    assert "listIds" in s and "st.characters" in s, "页码必须按列表真实顺序（store.characters）算，不能用 DB.order"
    assert "filteredIds" not in s, "旧的有序表算页逻辑必须删除"
    assert "pageNums" in s and r"(\d+)\D+(\d+)" in s, "页码解析必须兼容 第a/b页 · a/b ページ · Page a of b"
    assert "syncListTo" in s, "随机后必须定位到该角色所在页"
    assert "scrollIntoView" in s, "跳页后列表必须滚进可视区"
    # 回归：语音补丁新增 JP/KR seg 组（排在语言组前面）后，全局 .wc-seg__btn
    # 索引会错位（语音 KR→误判 ja）。curLang 必须只认 3 段的角色名语言组。
    assert "querySelectorAll(SEL.seg)" not in s, "curLang 不能全局查 .wc-seg__btn（语音 seg 会错位索引）"
    assert "bd2-voice-seg" in s, "curLang 必须排除语音 seg 组"

def test_logo_removed():
    import json
    props = json.loads((LIVE / "project.json").read_text())["general"]["properties"]
    assert "logoScale" not in props, "project.json 不应再有 logoScale 配置"
    bundle = (ROOT / "tasks" / "bundle-reference.js.txt").read_text()
    assert "logoVisible:!0" in bundle, "原始 bundle 指纹变化，需复核 Logo 补丁点"

def test_versions_stamped():
    html = (LIVE / "index.html").read_text()
    assert "?v=DEV" not in html, "线上版本号未被 deploy.py 替换"
    for name in ["bd2-data.js", "bd2-bg-theme.js", "bd2-fav-random.js",
                 "bd2-carousel.js", "bd2-fps.js"]:
        m = re.search(re.escape(name) + r"\?v=([0-9a-f]{10})", html)
        assert m, f"{name} 缺内容哈希版本号"
        import hashlib
        h = hashlib.sha256((LIVE / "assets" / name).read_bytes()).hexdigest()[:10]
        assert m.group(1) == h, f"{name} 版本号与内容不一致（缓存不会刷新）"

def test_gilded_panel_contract():
    s = (CUSTOM / "bd2-fav-random.js").read_text()
    for token in [
        ".wc-pageslab{display:none!important}",
        "scrollbar-width:thin!important",
        "width:clamp(304px,19vw,380px)!important",
        "right:76px!important",
        ".wc-panel__header{position:sticky!important",
        ".wc-row.bd2-pick-row",
        "bd2-group-start",
        "data-bd2-group",
        "decoratePanel",
        "panel.insertBefore(pick, header.nextSibling)",
        "groupStage: '舞台'",
        "focus-visible",
        "aria-pressed",
        "aria-current",
        "shuffleSvg",
        "clockSvg",
        "bd2-timer-icon",
        "syncAttr(rr, 'aria-label', t('randomLabel'))",
        "syncAttr(i2, 'aria-label', t('secsAria', { s: label }))",
        ".wc-panel .wc-listnav{display:grid!important",
        "text-overflow:ellipsis!important"
    ]:
        assert token in s, f"缺镀金面板契约: {token}"
    assert "panelTitle: '舞台设置'" in s and "panelTitle: 'Stage Settings'" in s, \
        "panel title must localize across UI languages"
    assert s.index("decoratePanel();") < s.index("paintFavTab(); paintTools(); paintTimer();"), \
        "ensure() must order/group the panel before injecting controls"
    assert r"txt.replace(/^⏱\s*/, '')" in s, \
        "timer emoji must be stripped from visible text and replaced by the clock SVG"
    assert ".wc-panel .wc-listnav .wc-hint{color:#b8ad94!important;opacity:1!important;" in s, \
        "hint text needs >=4.5:1 contrast over a bright wallpaper behind the translucent panel"
    assert "font-size:10px!important;font-weight:500!important;" in s and \
        "opacity:1!important;border:1px solid rgba(217,178,106,.32)!important;" in s, \
        "local-assets badge must keep its compact style and readable contrast"
    assert "rr.textContent = '🎲'" not in s, "random button must use an inline SVG, not an OS-dependent emoji"
    for token in [
        "prevLabel: '上一页'", "nextLabel: 'Next page'",
        "numLabel: '{label} 数值'",
        "syncAttr(document.documentElement, 'lang'",
        "syncAttr(range, 'aria-label', rowText)",
        "syncAttr(num, 'aria-label', t('numLabel', { label: rowText }))",
        "syncAttr(navButtons[0], 'aria-label', t('prevLabel'))",
        "syncAttr(navButtons[1], 'aria-label', t('nextLabel'))",
        "prev.setAttribute('aria-label', t('prevLabel'))",
        "next.setAttribute('aria-label', t('nextLabel'))"
    ]:
        assert token in s, f"缺无障碍标签契约: {token}"
    root = CUSTOM.parent
    template_html = (root / "templates" / "index.html").read_text()
    assert '<html lang="zh-CN">' in template_html and \
        '<html lang="zh-CN">' in (root / "index.html").read_text(), \
        "document language must be declared in template and stamped index"
    assert '<main id="app"></main>' in template_html and "<h1 " in template_html, \
        "stage must expose one main landmark and one document heading"


def test_bg_theme_script():
    s = (CUSTOM / "bd2-bg-theme.js").read_text()
    assert "prefers-color-scheme" in s, "必须按系统配色选背景"
    assert "sanitize" in s and "webm|mp4" in s, "启动前必须清洗图片位里的视频值"
    assert "bd2-wallpaper-prefs" in s, "必须走应用自己的持久化入口"
    assert "window.__bd2BgLive" in s, "有 WE 属性时交给补丁实时切，不重载"
    assert "location.reload" in s, "无属性时系统切换后必须重载才生效"
    assert "bd2-parchment" in s and "bd2-starlit-vault" in s, "默认必须是素纸/星空"
    assert "http://" not in s and "https://" not in s, "外挂不得有远程请求"
    assert "fetch(" not in s, "file 协议下 fetch 会被拦"
    assert "document." not in s, "外挂必须在 bundle 之前只碰 localStorage"


def test_dist_matches_live():
    import hashlib
    for rel in ["assets/bd2-fav-random.js", "assets/bd2-data.js"]:
        a, b = DIST / rel, LIVE / rel
        assert a.exists() and b.exists(), f"缺 {rel}"
        assert hashlib.sha256(a.read_bytes()).hexdigest() == \
               hashlib.sha256(b.read_bytes()).hexdigest(), f"dist 与线上不一致: {rel}（回滚点过期）"

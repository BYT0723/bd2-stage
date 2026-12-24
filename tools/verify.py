"""校验：素材与 manifest 一致、源码构建产物在位、index.html 引用正确。

用法: python3 tools/verify.py
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MANIFEST = ROOT / "tasks" / "manifest.json"
VIEWER_META = ASSETS / "viewer-build.json"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree(root):
    files = [p for p in root.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def main():
    assert MANIFEST.exists(), "缺 tasks/manifest.json（先跑 make sync）"
    m = json.loads(MANIFEST.read_text())
    assert m["missing"] == [], f"缺失 {len(m['missing'])}: {m['missing'][:10]}"

    bad = []
    for f in m["files"]:
        p = ASSETS / f["path"]
        if not p.exists() or p.stat().st_size != f["size"] or sha256(p) != f["sha256"]:
            bad.append(f["path"])
    assert not bad, f"manifest 校验失败 {len(bad)} 个: {bad[:8]}"

    missing_pages = []
    for atlas in sorted((ASSETS / "spines").rglob("*.atlas")):
        for raw in atlas.read_text(errors="ignore").splitlines():
            page = raw.strip()
            if (not page or raw[:1].isspace() or ":" in page
                    or not page.lower().endswith((".png", ".webp"))):
                continue
            if not (atlas.parent / page).is_file():
                missing_pages.append(f"{atlas.relative_to(ASSETS)} -> {page}")
    assert not missing_pages, f"atlas 贴图页缺失 {len(missing_pages)}: {missing_pages[:8]}"

    n_files = len([p for p in ASSETS.rglob("*") if p.is_file()
                   and p.parent.name != "." and (p.parent.parent.name in ("spines", "audios"))])
    print(f"assets: spines={tree(ASSETS / 'spines')[0]} audios={tree(ASSETS / 'audios')[0]} files={n_files}")

    assert VIEWER_META.exists(), "缺 assets/viewer-build.json（先跑 make build）"
    meta = json.loads(VIEWER_META.read_text())
    for kind in ("js", "css"):
        item = meta.get(kind) or {}
        name = item.get("file")
        assert isinstance(name, str) and pathlib.Path(name).name == name, f"viewer metadata {kind} 非法"
        path = ASSETS / name
        assert path.is_file(), f"viewer {kind} 产物缺失: {name}"
        assert sha256(path) == item.get("sha256"), f"viewer {kind} 产物 hash 不符: {name}"
    chunks = meta.get("chunks")
    assert isinstance(chunks, list), "viewer metadata 缺少动态分包清单"
    for item in chunks:
        name = (item or {}).get("file")
        assert isinstance(name, str) and pathlib.Path(name).name == name and name.endswith(".js"), \
            f"viewer metadata chunk 非法: {name}"
        path = ASSETS / name
        assert path.is_file(), f"viewer 动态分包缺失: {name}"
        assert sha256(path) == item.get("sha256"), f"viewer 动态分包 hash 不符: {name}"
    js_path = ASSETS / meta["js"]["file"]
    css_path = ASSETS / meta["css"]["file"]
    assert js_path.stat().st_size > 100_000, "viewer JS 体积异常"
    assert css_path.stat().st_size > 10_000, "viewer CSS 体积异常"

    js = js_path.read_text()
    for marker in [
        "wallpaper-root", "bd2-now-playing", "bd2-stage-petals", "bd2-stage-reflection",
        "bd2-wallpaper-prefs", "bd2-wallpaper-favs", "wallpaperRegisterMediaPropertiesListener",
        "prefers-color-scheme", "bd2-audio-spectrum", "prefers-reduced-motion",
    ]:
        assert marker in js, f"viewer 产物缺少源码构建标记: {marker}"

    r = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr

    html = (ROOT / "index.html").read_text()
    assert "{{VIEWER_" not in html, "index.html 存在未替换占位符（make build）"
    assert "?v=DEV" not in html, "index.html 仍有 ?v=DEV"
    assert f'./assets/{meta["js"]["file"]}' in html, "index.html 未引用源码构建 JS"
    assert f'./assets/{meta["css"]["file"]}' in html, "index.html 未引用源码构建 CSS"
    assert "index-Dsqno3tX" not in html, "index.html 仍引用旧 bundle"
    for name in [
        "bd2-data.js", "bd2-fav-random.js", "bd2-carousel.js", "bd2-fps.js",
        "bd2-bg-theme.js", "bd2-audio-spectrum.js", "bd2-now-playing.js",
        "bd2-stage-decoration.js",
    ]:
        assert name not in html, f"index.html 仍加载外挂脚本: {name}"
    script_srcs = re.findall(r'<script[^>]+src="\./assets/([^"]+)"', html)
    assert script_srcs == [meta["js"]["file"]], f"index.html 多余脚本引用: {script_srcs}"
    css_refs = re.findall(r'<link[^>]+href="\./assets/([^"]+\.css)"', html)
    assert css_refs == [meta["css"]["file"]], f"index.html CSS 引用不符: {css_refs}"

    for ref in re.findall(r'"\./assets/([^"?]+)', html):
        assert (ASSETS / ref).exists(), f"index.html 引用的 {ref} 缺失（新 worktree 先按 AGENTS.md 自举素材）"

    print(f"VERIFY OK files={m.get('file_count', len(m['files']))} "
          f"total={m['total_bytes']/1e6:.1f}MB viewer={meta['js']['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

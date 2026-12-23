"""Stamp built viewer JS/CSS names into index.html from the build metadata.

Usage: python3 tools/stamp.py
"""
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
TEMPLATE = ROOT / "templates" / "index.html"
META = ASSETS / "viewer-build.json"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if not META.exists():
        print("缺 assets/viewer-build.json，先运行: python3 tools/build_viewer.py")
        return 1
    meta = json.loads(META.read_text())
    files = {}
    for kind in ("js", "css"):
        item = meta.get(kind) or {}
        name = item.get("file")
        if not isinstance(name, str) or pathlib.Path(name).name != name:
            print(f"invalid viewer build metadata for {kind}")
            return 1
        path = ASSETS / name
        if not path.is_file():
            print(f"missing built viewer {kind}: {path}")
            return 1
        if sha256(path) != item.get("sha256"):
            print(f"stale viewer build metadata for {kind}: {name}")
            return 1
        files[kind] = name
    html = TEMPLATE.read_text()
    html = html.replace("{{VIEWER_JS}}", files["js"]).replace("{{VIEWER_CSS}}", files["css"])
    if "{{VIEWER_" in html:
        print("unresolved viewer placeholder in template")
        return 1
    (ROOT / "index.html").write_text(html)
    print(f"stamped index.html: {files['js']} {files['css']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

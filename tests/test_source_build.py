"""Source build and vendored viewer contracts (Task 1-2)."""
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"
ASSETS = ROOT / "assets"


def test_viewer_source_vendored():
    for rel in [
        "package.json",
        "pnpm-lock.yaml",
        "vite.config.ts",
        "src/main.ts",
        "src/App.vue",
        "src/components/SpineViewer.vue",
        "LICENSE",
        "UPSTREAM.md",
    ]:
        assert (VIEWER / rel).is_file(), f"missing vendored viewer file: {rel}"
    upstream = (VIEWER / "UPSTREAM.md").read_text()
    assert "b899b92" in upstream and "MIT" in upstream
    assert not (VIEWER / "src/assets/spines").exists()
    assert not (VIEWER / "src/assets/audios").exists()


def test_build_viewer_contract():
    script = (ROOT / "tools/build_viewer.py").read_text()
    assert "vue-tsc" in script and '"--build"' in script
    assert '"vite", "build"' in script
    assert "viewer-build.json" in script
    meta_path = ASSETS / "viewer-build.json"
    assert meta_path.is_file(), "run python3 tools/build_viewer.py first"
    meta = json.loads(meta_path.read_text())
    for kind in ("js", "css"):
        item = meta[kind]
        p = ASSETS / item["file"]
        assert p.is_file(), f"missing built viewer {kind}: {p}"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    assert meta["js"]["file"].endswith(".js")
    assert meta["css"]["file"].endswith(".css")
    chunks = meta.get("chunks")
    assert isinstance(chunks, list) and chunks, "viewer-build.json 缺动态分包清单"
    for item in chunks:
        name = item["file"]
        assert pathlib.Path(name).name == name and name.endswith(".js")
        p = ASSETS / name
        assert p.is_file(), f"missing built viewer chunk: {p}"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    viewer = (VIEWER / "src" / "components" / "SpineViewer.vue").read_text()
    assert "from 'mediabunny'" not in viewer and "import JSZip from 'jszip'" not in viewer
    assert "await import('mediabunny')" in viewer and "await import('jszip')" in viewer
    assert "chunks" in script and "remove_previous_build" in script


def test_makefile_viewer_target():
    makefile = (ROOT / "Makefile").read_text()
    assert "viewer:\n" in makefile
    assert "tools/build_viewer.py" in makefile
    assert "build: viewer" in makefile

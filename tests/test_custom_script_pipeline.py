"""Custom script load order, stamping, and generated asset contracts."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = (
    "bd2-now-playing.js",
    "bd2-audio-spectrum.js",
    "bd2-stage-decoration.js",
)


def test_custom_script_pipeline_contract():
    template = (ROOT / "templates" / "index.html").read_text()
    index = (ROOT / "index.html").read_text()
    stamp_source = (ROOT / "tools" / "stamp.py").read_text()
    verify_source = (ROOT / "tools" / "verify.py").read_text()
    readme = (ROOT / "README.md").read_text()
    ignore = (ROOT / ".gitignore").read_text()

    assert "{{VIEWER_JS}}" in template and "{{VIEWER_CSS}}" in template
    assert "viewer-build.json" in stamp_source and "{{VIEWER_JS}}" in stamp_source
    assert "{{VIEWER_" not in index and "?v=DEV" not in index
    meta = json.loads((ROOT / "assets" / "viewer-build.json").read_text())
    assert f'./assets/{meta["js"]["file"]}' in index
    assert f'./assets/{meta["css"]["file"]}' in index
    for name in SCRIPTS + ("bd2-data.js", "bd2-carousel.js", "bd2-fav-random.js"):
        assert name not in template, f"template must not load external script: {name}"
        assert name in verify_source, f"verify.py must reject legacy external script: {name}"
    assert "assets/index-*.js" in ignore and "assets/index-*.css" in ignore
    assert "viewer-build.json" in ignore
    assert "Wallpaper Engine" in readme and "wallpaperRegisterAudioListener" in readme, \
        "README must document the Wallpaper Engine-only audio source"
    assert "wallpaperRegisterMediaPropertiesListener" in readme, \
        "README must document the Wallpaper Engine media source"
    assert "卡片底部" in readme, "README must explain that the spectrum is embedded in the media card"

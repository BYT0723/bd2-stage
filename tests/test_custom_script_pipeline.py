"""Custom script load order, stamping, and generated asset contracts."""
import ast
import hashlib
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
    match = re.search(r"ASSETS\s*=\s*(\[[^\]]*\])", stamp_source)
    assert match, "stamp.py must declare the custom asset list"
    stamped_assets = ast.literal_eval(match.group(1))

    body_scripts = []
    body_start = template.index("<body>")
    body_end = template.index("</body>")
    body = template[body_start:body_end]
    for name in SCRIPTS:
        tag = f'./assets/{name}?v=DEV'
        assert tag in body, f"template must load {name} at body end"
        assert name in stamped_assets, f"stamp.py must copy {name}"
        body_scripts.append(body.index(tag))
        asset = ROOT / "assets" / name
        assert asset.exists(), f"stamped asset missing: {name}"
        version = hashlib.sha256(asset.read_bytes()).hexdigest()[:10]
        assert f"{name}?v={version}" in index, f"index.html has stale hash for {name}"
    assert body_scripts == sorted(body_scripts), "custom visual scripts must keep stable order"
    for name in SCRIPTS:
        assert name in verify_source, f"verify.py must validate {name}"
        assert f"assets/{name}" in ignore, f"generated runtime asset must be ignored: {name}"
    assert stamped_assets.index("bd2-now-playing.js") < stamped_assets.index("bd2-audio-spectrum.js"), \
        "media card must be stamped before its spectrum module"
    assert "Wallpaper Engine" in readme and "wallpaperRegisterAudioListener" in readme, \
        "README must document the Wallpaper Engine-only audio source"
    assert "wallpaperRegisterMediaPropertiesListener" in readme, \
        "README must document the Wallpaper Engine media source"
    assert "卡片底部" in readme, "README must explain that the spectrum is embedded in the media card"

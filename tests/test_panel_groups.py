"""Collapsible panel groups and keyboard-free search guard on source viewer."""
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"

NODE_SCRIPT = r"""
import assert from 'node:assert/strict'
import { createServer } from 'vite'

const server = await createServer({
  root: process.cwd(),
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'silent',
})
try {
  const groups = await server.ssrLoadModule('/src/utils/wallpaperGroups.ts')
  const picker = await server.ssrLoadModule('/src/utils/wallpaperPicker.ts')
  const memory = new Map()
  const storage = {
    getItem: key => memory.has(key) ? memory.get(key) : null,
    setItem: (key, value) => memory.set(key, String(value)),
  }
  assert.deepEqual(groups.loadWallpaperGroups(storage), { stage: false, sound: false, panel: false })
  groups.saveWallpaperGroups({ stage: true, sound: false, panel: true }, storage)
  assert.equal(memory.get(groups.WALLPAPER_GROUPS_KEY), '{"stage":true,"sound":false,"panel":true}')
  assert.deepEqual(groups.loadWallpaperGroups(storage), { stage: true, sound: false, panel: true })
  memory.set(groups.WALLPAPER_GROUPS_KEY, '{"stage":"bad","sound":true}')
  assert.deepEqual(groups.loadWallpaperGroups(storage), { stage: false, sound: true, panel: false })
  memory.set(groups.WALLPAPER_GROUPS_KEY, '{broken')
  assert.deepEqual(groups.loadWallpaperGroups(storage), { stage: false, sound: false, panel: false })

  assert.equal(picker.translate('zh', 'groupStage'), '舞台')
  assert.equal(picker.translate('ja', 'groupSound'), 'サウンドとフレームレート')
  assert.equal(picker.translate('en', 'groupPanel'), 'Panel')
  assert.equal(picker.translate('zh', 'expandLabel', { group: '舞台' }), '展开舞台')
  assert.equal(picker.translate('en', 'collapseLabel', { group: 'Panel' }), 'Collapse Panel')
  console.log('panel groups PASS')
} finally {
  await server.close()
}
"""


def test_collapsible_group_contract():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_SCRIPT],
        cwd=VIEWER,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"node failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    assert "panel groups PASS" in result.stdout
    panel = (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()
    groups = (VIEWER / "src" / "utils" / "wallpaperGroups.ts").read_text()
    css = (VIEWER / "src" / "assets" / "legacy.css").read_text()
    for token in [
        "WALLPAPER_GROUPS_KEY = 'bd2-wallpaper-groups'",
        "stage: false", "sound: false", "panel: false",
        "loadWallpaperGroups", "saveWallpaperGroups",
    ]:
        assert token in groups, f"missing groups helper token: {token}"
    for token in [
        'data-bd2-group-toggle="stage"', 'data-bd2-group-toggle="sound"',
        'data-bd2-group-toggle="panel"', 'data-bd2-group-member="stage"',
        'data-bd2-group-member="sound"', 'data-bd2-group-member="panel"',
        'bd2-group-toggle', 'bd2-toggle-chevron', 'aria-expanded',
        'aria-controls', 'bd2-group-start', 'store.nameLang',
        'translate(store.nameLang', 'saveWallpaperGroups',
    ]:
        assert token in panel, f"panel missing group contract: {token}"
    for token in [
        '.bd2-group-toggle[data-bd2-group-toggle="stage"][aria-expanded="false"]',
        '.bd2-group-toggle[data-bd2-group-toggle="sound"][aria-expanded="false"]',
        '.bd2-group-toggle[data-bd2-group-toggle="panel"][aria-expanded="false"]',
        '~ [data-bd2-group-member="stage"]{display:none!important}',
        '~ [data-bd2-group-member="sound"]{display:none!important}',
        '~ [data-bd2-group-member="panel"]{display:none!important}',
        '@media(max-height:800px)',
    ]:
        assert token in css, f"collapsible group CSS missing: {token}"
    assert "bd2-search" not in panel and "searchApi" not in panel


def test_no_search_module_in_pipeline():
    template = (ROOT / "templates" / "index.html").read_text()
    stamp_source = (ROOT / "tools" / "stamp.py").read_text()
    verify_source = (ROOT / "tools" / "verify.py").read_text()
    ignore = (ROOT / ".gitignore").read_text()
    for name in ("bd2-panel-search.js", "bd2-search.js"):
        assert name not in template
        assert name not in stamp_source
        assert name not in verify_source
        assert name not in ignore
    assert not (ROOT / "custom").exists(), "external custom scripts should be removed"
    assert "bd2-search" not in (VIEWER / "src" / "components" / "WallpaperControls.vue").read_text()

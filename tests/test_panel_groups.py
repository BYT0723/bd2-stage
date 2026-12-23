"""V2 panel: collapsible advanced settings groups and no keyboard-dependent search."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUSTOM = ROOT / "custom"
FAV = CUSTOM / "bd2-fav-random.js"


def test_collapsible_group_contract():
    s = FAV.read_text()
    for token in [
        "LS_GROUPS = 'bd2-wallpaper-groups'",
        "data-bd2-group-member",
        "data-bd2-group-toggle",
        "bd2-group-toggle",
        "bd2-toggle-chevron",
        "aria-expanded",
        "localStorage.setItem(LS_GROUPS",
        "localStorage.getItem(LS_GROUPS",
        ".wc-panel .wc-row.bd2-group-start::before{content:none!important",
        '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="stage"][aria-expanded="false"]',
        '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="sound"][aria-expanded="false"]',
        '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="panel"][aria-expanded="false"]',
        '~ [data-bd2-group-member="stage"]{display:none!important}',
        '~ [data-bd2-group-member="sound"]{display:none!important}',
        '~ [data-bd2-group-member="panel"]{display:none!important}',
        "toggleGroup",
        "syncGroupToggles",
        "aria-controls",
        "@media(max-height:800px)",
    ]:
        assert token in s, f"collapsible groups missing contract: {token}"
    assert "expandLabel:" in s and "collapseLabel:" in s, \
        "group toggle labels must localize"
    assert "bd2-search" not in s, "search UI hooks should not remain in the fav-random layer"


def test_no_search_module_in_pipeline():
    """WE web wallpapers cannot take keyboard input, so no text search module may ship."""
    template = (ROOT / "templates" / "index.html").read_text()
    stamp_source = (ROOT / "tools" / "stamp.py").read_text()
    verify_source = (ROOT / "tools" / "verify.py").read_text()
    ignore = (ROOT / ".gitignore").read_text()
    assert "bd2-panel-search.js" not in template
    assert "bd2-panel-search.js" not in stamp_source
    assert "bd2-panel-search.js" not in verify_source
    assert "bd2-panel-search.js" not in ignore
    assert not (CUSTOM / "bd2-panel-search.js").exists(), "search module must stay removed"
    assert "searchApi" not in FAV.read_text(), "searchApi export must stay removed"

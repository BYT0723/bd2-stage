"""跑全部测试（无 pytest 依赖）。用法: python3 tools/test.py"""
import sys, traceback

import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import tests.test_carousel as carousel
import tests.test_fav_random as fav
import tests.test_fps_mode as fps
import tests.test_full as full
import tests.test_audio_spectrum as audio_spectrum
import tests.test_now_playing as now_playing
import tests.test_stage_decoration as stage_decoration
import tests.test_custom_script_pipeline as script_pipeline
import tests.test_panel_groups as panel_groups

CASES = [
    carousel.test_script_contract,
    carousel.test_bundle_hooks_present,
    carousel.test_patch_points_declared,
    carousel.test_index_and_stamp,
    carousel.test_verify_gate,
    fav.test_characters_data,
    fav.test_npc_names_zh,
    fav.test_inject_script,
    fav.test_gilded_panel_contract,
    fav.test_logo_removed,
    fav.test_versions_stamped,
    fav.test_bg_theme_script,
    fav.test_dist_matches_live,
    fps.test_properties_shape,
    fps.test_scheduler_contract,
    fps.test_panel_rows,
    fps.test_integration,
    full.test_manifest_complete,
    full.test_atlas_pages_present,
    full.test_mirror_atlas_pages,
    full.test_mirror_upstream_pinned,
    full.test_gen_characters_creates_assets_dir,
    full.test_bundle_patched,
    full.test_voice_panel,
    full.test_voice_property,
    full.test_audio_patch_fingerprint,
    full.test_webgl_context_reuse,
    full.test_memory_patches,
    full.test_camera_resize_fix,
    full.test_gilded_we_defaults,
    full.test_bundle_offset_and_ball_geometry_patches,
    audio_spectrum.test_audio_spectrum_contract,
    now_playing.test_now_playing_contract,
    stage_decoration.test_stage_decoration_contract,
    script_pipeline.test_custom_script_pipeline_contract,
    panel_groups.test_collapsible_group_contract,
    panel_groups.test_no_search_module_in_pipeline,
]

def main():
    failed = 0
    for fn in CASES:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {fn.__name__}")
            traceback.print_exc(limit=2)
    print(f"{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())

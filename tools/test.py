"""跑全部测试（无 pytest 依赖）。用法: python3 tools/test.py"""
import sys, traceback

import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import tests.test_wallpaper_prefs as wallpaper_prefs
import tests.test_wallpaper_layers as wallpaper_layers
import tests.test_wallpaper_controls as wallpaper_controls
import tests.test_carousel as carousel
import tests.test_fav_random as fav
import tests.test_fps_mode as fps
import tests.test_full as full
import tests.test_audio_spectrum as audio_spectrum
import tests.test_now_playing as now_playing
import tests.test_stage_decoration as stage_decoration
import tests.test_wallpaper_stage as wallpaper_stage
import tests.test_custom_script_pipeline as script_pipeline
import tests.test_source_build as source_build
import tests.test_panel_groups as panel_groups

CASES = [
    source_build.test_viewer_source_vendored,
    source_build.test_build_viewer_contract,
    source_build.test_makefile_viewer_target,
    wallpaper_prefs.test_wallpaper_prefs_and_properties,
    wallpaper_layers.test_wallpaper_layers_behavior,
    wallpaper_layers.test_wallpaper_viewer_core_contracts,
    wallpaper_controls.test_wallpaper_controls_behavior,
    wallpaper_controls.test_wallpaper_controls_contracts,
    carousel.test_wallpaper_carousel_behavior,
    carousel.test_wallpaper_carousel_contracts,
    fav.test_wallpaper_picker_behavior,
    fav.test_wallpaper_picker_contracts,
    fav.test_timer_toggle_active_contrast,
    fav.test_favorite_list_matches_character_list_style,
    fav.test_favorite_mode_hides_list_pagination,
    now_playing.test_now_playing_behavior,
    now_playing.test_now_playing_contracts,
    audio_spectrum.test_audio_spectrum_behavior,
    audio_spectrum.test_audio_spectrum_contract,
    stage_decoration.test_wallpaper_decoration_behavior,
    stage_decoration.test_wallpaper_decoration_contracts,
    wallpaper_stage.test_wallpaper_stage_behavior,
    wallpaper_stage.test_wallpaper_stage_component_contract,
    wallpaper_stage.test_stage_hit_layer_and_lighting_contracts,
    fps.test_properties_shape,
    fps.test_scheduler_contract,
    fps.test_panel_rows,
    fps.test_integration,
    full.test_manifest_complete,
    full.test_atlas_pages_present,
    full.test_mirror_character_specs,
    full.test_mirror_input_validation,
    full.test_mirror_upstream_live,
    full.test_source_character_data,
    full.test_no_legacy_runtime_files,
    full.test_source_voice_panel_and_property,
    full.test_webgl_context_reuse_and_memory_patches,
    full.test_project_properties_gilded_and_layers,
    full.test_readme_and_commands,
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

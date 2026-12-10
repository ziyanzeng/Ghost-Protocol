# Campaign integration tools

These are editor-authoring and PIE validation scripts. The shipped game uses ordinary Blueprint assets and native SaveGame; Python is not required at runtime.

Run scripts in the integration checkout editor with GroupBEditor loaded. The existing serialized editor queue is `Saved/GroupB/command.py` (write a temporary file and rename it; never overwrite an in-flight command). Set Python search paths to `Tools/GroupB`, `Tools/Alpha`, and `Tools/Campaign`. Stop PIE before authoring assets.

## Authoring order

The committed assets are the usable integration. To regenerate the campaign on this project baseline:

1. `build_foundation.py`, `build_save_state.py`.
2. `build_campaign_flow.py`, `build_transition_ui.py`, `build_campaign_pulse.py`.
3. `build_archive_ui.py`, `build_combat_metrics.py`.
4. `build_weather_assets.py`, `build_weather_surfaces.py`, `build_weather.py`.
5. `integrate_campaign_copy.py`, `build_menu_focus.py`, `build_automatic_supply.py`.
6. With NewMap open: `retire_area_unlock.py` (idempotent map migration; removes old gates and preserves their spawn points).

The final `build_automatic_supply.py` pass removes legacy E/close actions after any supply UI rebuild. The controller flow and pulse generators rebuild functions; rerun the weather generator after them to restore weather hooks. If rebuilding the tactical HUD with `Tools/Alpha/build_awareness_hud.py`, rerun the existing lore presentation integration and `integrate_campaign_copy.py` afterward.

The map asset kit, five maps and overview textures originate from Claude's handoff. `Tools/Maps/build_levels.py` now copies nested Unreal structs before unloading its lighting template. `fix_map_postprocess.py` repairs the existing five maps using the source map's valid grade without saving NewMap. `prepare_map_climbs.py` adds collision-checked short mantles while preserving tagged jump-only perches. Run these passes after regenerating map geometry/navigation.

## PIE checks

Run each check separately and wait for its report under `Saved/Campaign` before running another:

- `check_campaign_smoke.py`: initial link check and logout gate.
- `check_campaign_route.py`: all 12 rounds, exact rosters, maps/minimaps, shop/F gate, retained loadout, damage accounting, per-round weather and final archive.
- `check_metrics_save.py`: damage and ammo semantics, fresh-session disk reload and actual equipped slot.
- `check_death_archive.py`: actual death, immutable terminated file, restart persistence and new-file-only play.
- `check_weather_maps.py`: six maps by six weather states with screenshots.
- `check_map_pursuit.py`: production melee enemies reaching high ground and unreachable-perch fallback.

These checks create test-only SaveGame records. Preserve any real user save before running them. For this integration all records in this checkout were fixtures; they are backed up under `Saved/Campaign` before returning a clean initial experience to the user. Historical player saves in other checkouts are untouched.

## Final native UI authoring

After the campaign, weather and supply passes:

1. `import_campaign_ui_v2.py`, `build_save_state.py`, `build_record_views.py`.
2. Reload `ui_v2_common` in an existing editor Python session after editing it.
3. `build_tactical_thumbnail_material.py`, `build_menu_v2.py`, `build_archive_foundation_v2.py`, `build_archive_card_v2.py`, `build_archive_v2.py`.
4. `build_loading_v2.py`, `build_ui_motion_v2.py`, `build_loading_readiness_v2.py`, `build_menu_focus_v2.py`, `build_supply_stat_grid_v2.py`, `build_campaign_pulse.py`.
5. `integrate_campaign_copy.py`, `build_automatic_supply.py`. Preserve weather hooks when regenerating controller functions.

`check_campaign_ui_v2.py` checks actual UMG bindings, all six tactical thumbnails, historical data, permanent-death restrictions and long-value text bounds. `check_open_areas.py` checks the retired unlock feature and automatic supply. Full route/death/metrics checks remain required after flow or save changes.

See `Docs/Campaign/UI_INTEGRATION_v2.md` for the final implementation and native adaptation decisions. The original design brief remains a reference, not a second source of runtime state.

`check_ui_composition.py` captures the nine screen groups and checks native text rectangles against foreground artwork, adjacent text and button bounds. `ui_geometry_audit.py` reads cached geometry through GroupBEditor because this engine's Python FGeometry wrapper does not preserve it reliably.

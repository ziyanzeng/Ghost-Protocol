# Campaign validation, 2026-12-09

The integration uses real PIE worlds. Controlled currency, direct lethal damage and explicit actor positioning accelerate regression checks; these do not establish normal-budget balance or player difficulty.

- Full campaign: 113 checks passed through all 12 real rounds and six worlds, including 332 confirmed kills, map-specific minimaps, exact rosters, retained loadout/upgrades, distinct weather pairs, shop gating and final persisted completion. The frame update snapshots its input mode so a transition cannot skip the center-out tile animation using the previous state's elapsed time.
- Weather: six actual map worlds, all six presets, 198 state checks passed. Lumen GI/reflection overrides and visible sun, sky, ambient and rain states were checked. All 36 captured frames contain visible scene pixels; daytime and nighttime examples were visually reviewed, including the Saltline photographic sky and visible wet-ground reflections. Rain gain 0.10, all sun/moon rotations and actual wet-material installation were checked in each profile.
- Weather selection: each map samples an ordered pair without replacement from six presets. Each first-round condition is uniform over six; the second is uniform over the remaining five. Different maps can repeat. Saved selections survive a fresh GameInstance and disk reload.
- High-ground pursuit: 36 checks passed across the five new maps. Both Basic and Tank enemies reached the elevated player via actual routes; the factory and military double-jump-only perches produced repeated attack attempts below the player. Fixture positions and invulnerability were used.
- Save/metrics: 29 checks passed, including real HP loss, overkill limits, shield accounting, per-weapon damage, empty-trigger exclusion, exact ammunition, currency, upgrades, selected slot AND actual equipped rifle after travel. Weather and historical records survive the same disk reload.
- Death/archive: 13 checks passed, including actual lethal damage, immediate debrief, TERMINATED file, invalid checkpoint, disabled Continue, direct-call no-resume, persistence after a fresh session, and new-file prologue with previous history retained. Prologue and paused time are excluded.

## Black-scene defect

The five generated maps contained invalid color-grading vectors in their PostProcessVolume settings. The level generator retained borrowed Unreal struct wrappers after the source settings/level were unloaded. Color contrast and saturation contained enormous values or zeros. Disabling the volume restored the scene, which isolated the problem from geometry, the HUD overlay and camera fade.

`Tools/Maps/build_levels.py` now takes owned `.copy()` values for nested structs before changing levels. `Tools/Campaign/fix_map_postprocess.py` repaired the five existing map assets using valid copies from NewMap. Post-processing remains enabled. The map validator now rejects non-finite or implausibly large grading vectors. The lighting repair only read NewMap as a template. A subsequent, separate area-unlock migration intentionally modified NewMap as described below.

Project ray-tracing/Lumen switches were already enabled. The runtime environment additionally overrides authored volume settings that previously disabled GI or selected screen-space reflections. The local UE 5.8 Metal SM6 runtime log reports ray tracing enabled. This is runtime evidence for this machine, not a claim about every platform.

## Presentation status

Claude's v2 art is now integrated as native UMG for all nine screen groups. The implementation and asset audit are recorded in `UI_INTEGRATION_v2.md`. The final UI passed a fresh 113-check full route, 29-check save/metrics run, 13-check permanent-death run and 16-check automatic-supply/open-map run. All six original tactical overview textures are bound into gallery cards and dossiers; the old street image's zero alpha is corrected in the UI material without changing its RGB artwork. Twenty-six native UI checks passed, including actual text desired-size bounds, seven-digit damage totals, hour-long durations and legacy data access. Seventeen final composition states passed at the actual 1280×720 viewport, covering start, controls, confirmation, pause, loading, denial, transfer, gallery cards, dossier, reveal, completion, death and help. Numeric telemetry now uses native GridPanels with separate, independently styled label/value TextBlocks and shared row centers. Browser-prototype counts are not treated as engine validation.

## Enemy footstep audibility

Claude's original cues were already imported and firing from actual ground movement. Live navigation counters and sound references confirmed that the issue was not a missing event hookup. The footstep SoundClass was only 0.5, compounded by occlusion gain 0.45.

The class gain is now 1.0 (+6.02 dB), full-volume radius 2 m, outer radius 25 m, and occluded gain 0.65. Stereo spatialization, distance falloff, no immediate repeated variant, and idle/stop silence remain intact. Weapon and impact classes are unchanged. Rain is independently reduced from 0.20 to 0.10.

All four production enemy classes passed actual navigation/idle/stop checks (15 assertions including mix settings). Four foreground Unreal mixer recordings contain real audio output with no clipped samples. These recordings establish actual sound output, not human listening approval. A prior background-window recording was silent because the editor was unfocused and is not used as acceptance evidence.

## Native input evidence

Native keyboard input verified initial loading, L logout failure, short F cancellation, held F departure, and archive button activation through Tab/Space. Transparent informational overlays and decorative menu images no longer participate in hit testing. Native CUA mouse-click checks did not activate either menu or archive buttons; keyboard activation of the same button works. The replacement native UI has bound Button hover/click delegates, and its start/archive/dossier keyboard paths were visibly exercised. CUA synthetic pointer events still did not establish ordinary mouse acceptance; do not equate that tool limitation with a confirmed user-mouse defect.

## Open maps and automatic supply

The 29 area-purchase actors and their 9 explicitly linked blockers were removed from NewMap. All 39 gated spawn positions became permanent spawn actors (72 total including the original 33). Twenty-three inherited positions were on disconnected navigation islands for one or both agent sizes; they were moved to nearby connected ground, up to 15.02 m, with before/after coordinates retained in SourceArt/Maps. All 39 migrated points now have complete paths for Standard and Tank agents. The wave director continues to reject invalid old spawn candidates.

Sixteen focused PIE checks pass: no gate actors, no purchase spend or reset, no duplicate spawns, automatic supply after clear, no E/close return-to-field path, independent live supply stat cells with the legacy rows hidden, short-hold cancellation and held-F advancement to round two. Legacy authoring scripts require an explicit opt-in before they can reintroduce area unlock.

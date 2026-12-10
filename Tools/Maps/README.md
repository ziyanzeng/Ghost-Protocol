# Ghost Protocol level maps (levels 2-6)

Generated levels that follow NewMap (level 1, station street). Everything here is
reproducible from scripts; do not hand-edit the generated `.umap` files and then
rerun the builders (they replace their own actors).

| Level | Map | Asset |
| --- | --- | --- |
| 1 | Station street (existing) | `/Game/map/NewMap` |
| 2 | Production factory | `/Game/map/Levels/L2_Factory` |
| 3 | Skyscraper street | `/Game/map/Levels/L3_SkyscraperStreet` |
| 4 | Shipyard | `/Game/map/Levels/L4_Shipyard` |
| 5 | Field | `/Game/map/Levels/L5_Field` |
| 6 | Military base | `/Game/map/Levels/L6_MilitaryBase` |

## Design metrics (measured from BP_ShooterCharacter, Dec 2026)

| Metric | Value | Design rule |
| --- | --- | --- |
| Jump apex | 420 cm/s, gravity 1.0 -> ~90 cm | "Jump-on" blocks are 60-80 cm |
| Double jump (purchased) | ~2 x 90 cm | "Double-jump" ledges are 120-160 cm |
| Step height | 45 cm | Kerbs/steps <= 40 cm are walked |
| Capsule | r 34, height 192 | Doorways >= 250 cm high, lanes >= 200 cm wide |
| Walk / dash | 600 cm/s / 1800 cm/s | Open crossings <= 12 m between hard cover |
| Enemy mantle (vertical pursuit) | < 230 cm | Sniper perches are reached by stairs, not mantles |
| Nav agents | Standard r34, Tank r44, h180 | Tank lanes >= 120 cm |

Cover vocabulary used in every map:
- **Hide** (full cover, >= 200 cm): walls, containers, machines, HESCO towers, buses.
- **Low** (shoot over, 75-110 cm): jersey barriers, sandbags, conveyors, planters, berms.
- **Jump-on** (60-80 cm) and **double-jump** (120-160 cm) surfaces chained toward high ground.
- **High ground** (>= 4 m) reachable by stairs, each with at least two ways down (stair + drop).
- **Concealment** (blocks enemy sight, not bullets or movement): bushes and tall grass.

Axes: north = world +X, east = world +Y (same as the NewMap tactical map).

## Pipeline

`sh Tools/Maps/build_all.sh [maps...]` runs steps 3-6. Run steps 1-2 first after kit changes.
Close other editors on this project first. Each `run_editor.sh` call is a fresh unattended
editor with the MCP toolsets disabled, and logs go to `Saved/Maps/<script>.log`.

1. `Blender --background --factory-startup --python Tools/Maps/blender_kit.py` -> `SourceArt/Maps/Kit/GP_LevelKit.glb` + manifest
2. `sh Tools/Maps/run_editor.sh Tools/Maps/import_kit.py` -> `/Game/map/LevelKit/*` and `Saved/Maps/kit_ue.json`
3. Geometry: `MAPS_STAGE=geometry sh Tools/Maps/run_editor.sh Tools/Maps/build_levels.py`
   - Places layout items, invisible outline walls, lighting copied from NewMap, PlayerStart and nav bounds.
4. Gameplay, run per level with the level as the startup map:
   `MAPS_STAGE=gameplay sh Tools/Maps/run_editor.sh Tools/Maps/build_levels.py /Game/map/Levels/<map>`
   - Builds navigation, sets the per-level 45 cm nav step, and places the director, spawns and covers.
   - Only accepts spawns and covers reachable from the PlayerStart.
   - Captures the base colour and depth overview into `Saved/Maps/Overviews/`.
5. `Blender --background --factory-startup --python Tools/Maps/minimap_post.py`
   - Linear-to-display lift, height shading, outline mask and stroke.
   - Output: `SourceArt/Maps/Overviews/T_<map>_Overview.png`.
6. `sh Tools/Maps/run_editor.sh Tools/Maps/import_overviews.py` -> `/Game/map/Levels/Minimap/T_<map>_Overview`
7. Verify each level: `sh Tools/Maps/run_editor.sh Tools/Maps/check_levels.py /Game/map/Levels/<map>` -> `Saved/Maps/check_levels.json`

`Blender --background --factory-startup --python Tools/Maps/preview_layouts.py` renders offline previews of `layouts.py` without the editor.

Handoff for the round/level flow and the tactical HUD: `Docs/Maps/CODEX_HANDOFF.md`.

## Navigation notes

- Steel and wooden stairs are cleated ramps (about 32 degrees), not 20 cm steps.
  - With stepped treads, Recast's result depended on where a stair fell on its voxel grid.
- Stairs are at least 1.6 m wide; use `K_StairSteel_4W` (2.2 m) where the navmesh strip comes out thin.
  - After the 34 cm agent erosion, a 1.6 m railed stair is only a few cells wide.
- A stair that runs alongside a roof needs a landing level with the roof (`stair7` in the city, container climbs in the shipyard).
  - Otherwise it only meets the roof at its last tread.
- `cover(..., jump=True)` marks a double-jump perch. It gets the `JumpPerch` tag, and the reachability checks skip it.

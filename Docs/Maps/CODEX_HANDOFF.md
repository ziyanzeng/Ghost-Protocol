# Levels 2-6: handoff for the round/level flow and tactical HUD

> Original map handoff, retained for provenance. Per-level HUD lookup, campaign flow, climb approaches, lighting repairs and PIE checks were subsequently integrated; see [campaign validation](../Campaign/VALIDATION.md).

Five standalone levels follow NewMap (level 1). Each one loads on its own with the
Alpha game mode, navigation for both enemy sizes, a wave director, 40 spawn points,
tactical cover points and a top-down tactical-map texture. Round flow, shop
return, "hold F to reboot" and level travel are **not** implemented here. They
belong to the flow logic.

Machine-readable data for everything below: `SourceArt/Maps/levels.json`.

## Level order (2 rounds per level)

| Level | Title | Map | Tactical map texture | Span (cm) | PlayerStart (cm) |
| --- | --- | --- | --- | --- | --- |
| 1 | Station street | `/Game/map/NewMap` | `/Game/Alpha/UI/T_NewMapOverview` | 14000 (center 0,400) | existing |
| 2 | Production Factory | `/Game/map/Levels/L2_Factory` | `/Game/map/Levels/Minimap/T_L2_Factory_Overview` | 11000 | (-4400, 0) |
| 3 | Skyscraper Street | `/Game/map/Levels/L3_SkyscraperStreet` | `/Game/map/Levels/Minimap/T_L3_SkyscraperStreet_Overview` | 13000 | (-5500, 0) |
| 4 | Shipyard | `/Game/map/Levels/L4_Shipyard` | `/Game/map/Levels/Minimap/T_L4_Shipyard_Overview` | 15000 | (-6400, 0) |
| 5 | Field | `/Game/map/Levels/L5_Field` | `/Game/map/Levels/Minimap/T_L5_Field_Overview` | 19000 | (-6800, 0) |
| 6 | Military Base | `/Game/map/Levels/L6_MilitaryBase` | `/Game/map/Levels/Minimap/T_L6_MilitaryBase_Overview` | 16000 | (-6600, 0) |

For levels 2-6, `MapWorldCenter` is (0, 0, 0). Each level's play area is irregular,
except the square shipyard. The outline polygon is `outline_cm` in `levels.json`,
and the textures already darken everything outside it.

## Tactical map (top-left HUD)

The textures use the same convention as `T_NewMapOverview`:
- 1024 x 1024, top-down orthographic.
- Image up is world +X (north), image right is world +Y (east).
- The texture covers `MapWorldCenter ± MapWorldSpan / 2` on both axes.
- UI texture group, no mips, sRGB, clamp.

`BP_TacticalAwarenessHUD` is currently NewMap-only, through `MapSupported`, the
current-level-name check and the hard-coded `MapWorldCenter` / `MapWorldSpan` /
overview texture. The needed change is a per-level lookup keyed by level name
(`L2_Factory` ... `L6_MilitaryBase`) that sets texture, center and span, with
`MapSupported = true` for these five. The values are in the table above.

## Gameplay actors in each level

- **Game mode:** `BP_AlphaGameMode` (world settings override). `kill_z` is −1500.
- **`<Level>_StageDirector`** (`BP_AlphaWaveDirector`):
  - `AutoStart = false`, so the flow decides when a round begins.
  - `UseVariantSizes = true`.
  - `StandardNav` and `TankNav` are bound to this level's navmeshes.
- **`<Level>_Spawn_01..40`** (`BP_EnemySpawnPoint`):
  - Ground level, at least 15 m from the PlayerStart.
  - Each has a complete Tank-agent path from the PlayerStart.
- **`<Level>_Cover_NN`** (`BP_TacticalCoverPoint`):
  - `HighPoint = true` marks sniper perches.
  - Every cover point has a complete Standard-agent path from the PlayerStart. The exceptions are covers tagged `JumpPerch` (factory container stacks, bunker roof). Those are double-jump perches the player reaches. AI can start there but never paths up.
- **Navigation:** `RecastNavMesh-Standard` (r34) and `RecastNavMesh-Tank` (r44) per level.
  - The per-level step height is 45 cm (the characters' step), so AI uses every stair.
  - `DefaultEngine.ini` is unchanged.

**Recommended next step:** run your climb-approach generator (`BP_ClimbApproach`, used for
NewMap's vertical pursuit) on these five levels. The high ground is stairs-first,
but drops and double-jump ledges are everywhere, and the approach data is per map.

## Verification done (Dec 9, 2026)

`Tools/Maps/check_levels.py` passed on all five levels, each in a fresh editor
session. It checked game mode, both navmeshes, the PlayerStart on both, the
director bindings, 40 reachable spawns, reachable covers and the overview texture.
Map check reported 0 errors and 0 warnings.

**Not done:** a PIE playtest of any level. Spawning waves, the HUD and enemy
pursuit on these maps are untested in play.

## Regenerating

`sh Tools/Maps/build_all.sh` rebuilds everything (see `Tools/Maps/README.md`).
The builders own every actor in these levels. Change the scripts, not the levels.

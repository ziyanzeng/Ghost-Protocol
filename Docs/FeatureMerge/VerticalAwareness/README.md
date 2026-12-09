# NewMap vertical pursuit and enemy awareness

Implemented on top of main `1f37638`, Unreal Engine 5.8, December 9, 2026.

## Player-visible behavior

Enemies first use a complete path to the player's floor, including existing
stairs. If the floor is unreachable, they search nearby low ledge approaches.
A mantle requires a complete path to the entry, a rise below 230 cm and two
clear capsule sweeps. Movement remains swept and can be interrupted by hits,
death or blockers. Failed entry validation triggers replanning. If no climb is
available, enemies gather at reachable ground beneath the player and repeatedly
play their attack animation. These presentation-only attempts do not apply
melee damage through a floor. Returning to reachable ground restores pursuit.

The ring now includes transparent, softly glowing blue combat readouts. The
left arc displays current health and the actual upgraded maximum. The right
arc represents magazine ammo / capacity, with the unbounded reserve shown as
an exact count beside it. Reloading adds a progress arc and percentage; empty
ammo and critical health use warm warning colors. Pistol, rifle, shotgun and
machine gun each have a distinct transparent line glyph, with live weapon and
fire-mode labels. The previous corner health/ammo panels are suppressed at
runtime using opacity, while wave/currency/prompts remain. Disabling the ring
restores the original panels. No teammate UMG asset was edited.

The glow is a translucent, antialiased material with a bounded soft halo, not
an opaque wide line. A separate dynamic material instance is retained for each
arc so deferred Canvas drawing cannot reuse another bar's parameters. Labels
use the engine distance-field font for legibility. Pause, shop and run-end
states hide the combat readout.

The center ring shows heading-relative enemy bearings: top is forward, right
is right, bottom is behind. It now has **three times the initial diameter**
(672 logical pixels at a 1080-pixel viewport height), leaving the aiming area
open. Red marks indicate enemies within 15 m; amber marks indicate farther
ones. Height chevrons appear beyond 180 cm vertical separation. The distance
label uses full 3D distance, including enemies on another floor. Dead enemies
are excluded. The ring scales with the viewport and follows control yaw.

The top-left minimap shows a baked, north-up overview of NewMap, a rotating
player arrow and living enemy markers. North is world +X and east is +Y.
The map spans 140 m, centered at X=0, Y=400 cm. Markers outside its extent clamp
to the edge. This overview is displayed only in NewMap. The gameplay flow
controls visibility, and the existing inventory/HUD remains owned by the
original player controller.

## Editable runtime assets

| Asset | Change |
| --- | --- |
| `/Game/GroupB/Enemies/BP_EnemyBase` | Adds `UpdateVerticalPursuit`, planner, bounded mantle and threat-presentation helpers; appends to the source pursuit and robot tick graphs |
| `/Game/GroupB/AI/BT_Enemy` | Preserves tree topology; MoveTo arrival tolerance becomes 20 cm, excluding agent/goal radii, so actors actually reach a narrow ledge entry |
| `/Game/GroupB/AI/BP_ClimbApproach` | Hidden actor carrying a world-space landing point |
| `/Game/map/NewMap` | Adds 313 geometry-validated approach markers; existing geometry and navigation are retained |
| `/Game/Alpha/UI/BP_TacticalAwarenessHUD` | Canvas ring and minimap; `BaseRingRadius`, `RingEnabled`, `MinimapEnabled`, map center/span are editable defaults |
| `/Game/Alpha/UI/M_TacticalArcGlow` | Translucent unlit signed-distance arc and soft blue halo |
| `/Game/Alpha/UI/T_NewMapOverview` | Imported 1024 x 1024 top-down base-color image; opaque draw avoids scene-capture alpha hiding the image |
| `/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode` | Assigns the additional HUD class |

The locked teammate player-controller asset is unchanged. No shop, weapon or
audio assets are changed. All original node IDs across 64 enemy graphs remain.
Existing melee/ranged damage, stagger, Tank and Sniper behavior remains in the
source graphs. The existing jump clip presents a mantle; no bespoke climbing
animation is included.

## Authoring and map maintenance

Runtime uses saved editable Blueprints, with no Python queue or GroupBEditor
plugin dependency. `Tools/Alpha/build_vertical_pursuit.py` and
`build_awareness_hud.py` (using `combat_ring.py`) are one-time authoring scripts for these assets, not
startup scripts. `build_hud_glow_material.py` authors the glow material. They replace their own named helper graphs: do not rerun them
over later manual changes without reviewing a Blueprint diff first.

`prepare_vertical_newmap.py` scans obstacle geometry, validates low ledges and
bakes the map overview. It replaces only actors prefixed `NewMap_Climb_`.
`SourceArt/UI/NewMapClimbApproaches.json` records the delivered markers.
If level geometry changes, review/rebake affected approaches and the overview;
the current image and markers are not dynamically regenerated in gameplay.

The 230 cm mantle limit is deliberate. Tall walls are not free-climb surfaces,
and disconnected multi-ledge chains without navigation are not a new full
parkour route graph. These cases fall back to gathering below. Each enemy's
own capsule and navigation agent are checked, including the larger Tank.

## Verification and evidence limits

- [NewMap runtime acceptance](newmap-runtime.json): **21 passed**. Production
  enemies actually ascend an existing elevated stair route, mantle the taxi
  roof and deal genuine melee damage there. Hits cancel a mantle without
  cancelling the original stun; death does not revive movement. Three enemies
  gather under a real unreachable roof and repeatedly swing without damaging
  through it. Returning to the street restores pursuit. The larger ring,
  NewMap gating, 3D distance, living markers and death removal are checked.
- [Combat readout acceptance](combat-ring-runtime.json): **33 passed**. Four
  weapon types, actual firing and reload timers, empty magazines, 12,345 reserve
  rounds, real player damage, upgraded maximum health, critical health, legacy
  panel restore/suppression, pause/resume, shop open/close and run end.
- [Existing pursuit regression](pursuit-regression.json): **63 passed**,
  including Basic/Fast hit stun, Tank movement, Sniper ascent/locked attack,
  and a real mixed 40-enemy batch in the legacy Alpha test map.
- [Blueprint compatibility](blueprint-compatibility.json): eight affected
  Blueprints compile with zero errors and zero warnings. Existing source
  graphs retain all original nodes. Redundant-cast informational notes remain.
- Authored asset language audit: 168 assets / 153 widget nodes passed. The
  broad source audit only flags the pre-existing Chinese design-gap document
  `Docs/FeatureMerge/FINAL_DESIGN_GAPS_2026-12-06.zh-CN.md`; no new source file
  adds a language violation.
- Computer Use: NewMap normal gameplay was entered through the menu; keyboard
  movement and firing were exercised. Five live enemy markers, approach and
  melee, the 3x ring and minimap terrain were visibly observed. The ring was
  also inspected across different headings during controlled NewMap tests.

Runtime fixtures explicitly place actors and grant test health; they do not
prove a full ordinary-economy run, every one of the 313 entries, dynamic blocker
permutations, or packaged cross-platform performance. The mixed-batch regression
is separate from the NewMap geometry tests. No performance benchmark is claimed.

![Blue combat ring and NewMap overview](newmap-large-ring.png)

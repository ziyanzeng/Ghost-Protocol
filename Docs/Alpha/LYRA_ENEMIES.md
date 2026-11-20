# Lyra enemy presentation

## Asset origin and ownership

Alpha uses Epic's stock Lyra Starter Manny mesh, not the downloaded robot mesh.
The imported mesh, skeleton and LOD settings retain their Lyra package paths.
[Import provenance](Validation/lyra-source-assets.json) records the source file
hashes before project-specific material, socket and compatibility metadata edits.
Epic authored the character geometry. Alpha role configuration, animation hookup
and hit-region integration are separate work; they must not be credited as newly
modeled team characters.

## Blueprint structure

The four assets under `GroupB/Enemies/Alpha` inherit the existing role Blueprints:

| Alpha child | Existing parent | Color | Base health |
| --- | --- | --- | ---: |
| `BP_AlphaEnemyBasic` | `BP_EnemyBasic` | Blue | 100 |
| `BP_AlphaEnemyFast` | `BP_EnemyFast` | Green | 70 |
| `BP_AlphaEnemyTank` | `BP_EnemyTank` | Yellow | 300 |
| `BP_AlphaEnemySniper` | `BP_EnemyShooter` | Red | 80 |

Each child sets the stock mesh, its role material and `ABP_LyraEnemy`. Existing
navigation, role behavior, damage/death interfaces, gun/shield posing and timers
remain inherited. No original enemy or director graph node was deleted by this
migration. `LyraPresentation` defaults to false in the source parent, preserving
legacy map configuration; it is true in the four Alpha children.

`BP_WaveDirector` gains four editable enemy-class references with the original
classes as defaults. Its existing `SpawnKind` nodes use those references.
`BP_AlphaWaveDirector` supplies the Alpha children and a maximum of 40 live enemies.
This presentation migration alone does not implement the multi-batch stage loop.

## Reading and editing the presentation

1. `RobotInitialize` retains its original setup and calls
   `ConfigureLyraPresentation` before its final hit-region update.
2. `ConfigureLyraPresentation` applies the role color, disables the eight extra
   legacy limb boxes and shows `HeadHit`, `TorsoHit`, and `LegsHit`.
3. `RobotUpdateHitZones` selects `UpdateLyraHitBoxes` for Alpha children, then
   resumes the original weapon/shield pose logic. The legacy path is retained.
4. `UpdateLyraHitRegion` encloses a configured bone list with padding. It updates
   the real query collision component; the visible wireframe is the same box.
5. The original sniper debug-line node remains. Alpha selects thickness 0.5;
   legacy actors retain the source thickness.

The animation Blueprint reuses existing project Manny locomotion and enemy pose
clips. Skeleton compatibility metadata is additive; the player's mesh geometry,
sockets, animation assets and Control Rig are not modified by this migration.
Bone lists, box padding, materials and child defaults are editable in Unreal.

## Verification and limitations

[Presentation fixture](Validation/lyra-presentation-check.json) verifies all four
runtime classes, stock mesh, animation class, role materials, base health and
exactly three visible query hit boxes. The authoring report verifies retention
of every original enemy and director graph node. The fixture uses the team's
unchanged FirstPerson level, explicitly places enemies, stops AI and hides the
player's hands. It is a models-only check, not a normal-economy playthrough or
navigation/weapon-presentation acceptance. Sniper aiming-line visibility during
active combat and all three hit-region damage multipliers still require an
active-combat integration check.

Authoring: `Tools/Alpha/import_lyra_assets.py` followed by the one-time guarded
`Tools/Alpha/build_lyra_presentation.py`. Do not rerun a migration over subsequent
manual Blueprint edits. Runtime gameplay executes ordinary Blueprint assets and
does not require the Python authoring scripts or editor helper plugin.

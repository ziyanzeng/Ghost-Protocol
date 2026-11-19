# Robot enemy presentation

Work stays on `featur/enemies`. The merge commit `a3778d9` brings in main at `4eaa95d`; this work does not merge back into main.

`Play-Enemy-Lab.command` opens the existing Group C test map (`/Game/GroupC/Testing/L_ShopTest`). It keeps the teammate HUD/shop, one of each enemy, no wave replacement, default invulnerability (`I` toggles), and Enter restart. Mouse defaults remain 0.1 on both axes. Ordinary wave maps keep their separate wave policy and economy defaults.

## Models and collision

| Role | Robot | Standing reference height | Movement radius / half-height |
| --- | --- | --- | --- |
| Basic rifle | Cap | 180 cm | 34 / 90 cm |
| Fast pistol / knife | Crimson | 180 cm | 30 / 90 cm |
| Tank shield | Titan | 180 cm | 44 / 90 cm |
| High-point sniper | Vision | 180 cm | 32 / 90 cm |

Each character has its own skeletal mesh, skeleton, IK Rig, IK Retargeter, material and animation Blueprint under `Content/GroupB/Robots`. Standing height is measured from imported reference mesh bounds; aiming and crouching naturally lower the animated silhouette. Armor proportions are preserved. Standard navigation uses radius 34 / height 180 cm; Tank uses 44 / 180. Spawn preflight, the movement agent and the Director use matching navigation data.

Head, torso (including arms/pelvis), and legs retain multipliers 2.0 / 1.0 / 0.6. Eleven query boxes follow evaluated bone positions. Movement capsules and rendered meshes do not intercept projectiles or Visibility traces. `BPI_HitZones.GetHitMultiplier(HitComponent)` and the projectile's upstream one-hit guard are unchanged. A foreground arm or shield can legitimately block a shot aimed toward the head.

Animation initialization is guarded until all actor components exist. Death still disables actor collision and stops AI/attacks before feedback; a death sequence then plays for up to three seconds. Animation events never apply damage or grant rewards. `StartRun`, `StopRun`, `ResetRun`, wave events and the unique Director `OnEnemyDied` signature are preserved.

## Animation and local binding

Binding is local Blender work; no Mixamo account or cloud auto-rigger is required. The pipeline fits a separate Manny-compatible hierarchy, warps a mannequin weight donor, transfers surface-interpolated weights, rejects cross-limb contamination using geodesic distance along the robot surface, sharpens plate interiors and limits vertices to four influences. Coordinates are exported in centimetres with a unit-scale root; FBX wrapper transforms are removed before fitting.

Existing Epic mannequin rifle/pistol idle, walk, jog, fire, hit and death clips are retargeted through a per-model IK Retargeter. Local supplemental crouch, cover lean, shield-upper-body and knife clips are derived from the project's existing idle poses. These supplemental clips are authored poses, not additional downloaded mocap. All four animation Blueprints are built from the same rules: speed-based locomotion, native crouch, upper-body shield blend, feedback montage slot and bounded aim pitch. Native crouch performs standing-space checks. Existing AI attack timing remains authoritative, including sniper direction lock and knife windup/recovery.

Each mesh includes WeaponSocket, KnifeSocket and ShieldSocket. Existing project weapon meshes are used. The barrel (+Y in those meshes) follows the saved aim direction, or actor heading before the first aim; it is independent of retargeted hand-axis conventions. The shield remains a separate query-only actor with 150 HP; its presentation follows the left hand while keeping its blocking panel upright. Three skeletal LODs are generated per mesh. Bone evaluation remains enabled offscreen so damage boxes continue to match the pose.

## Provenance

**Humanoid Robot Pack by Sotudios**, [author page](https://sotudios.com/Assets/Humanoid-RobotPack/), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Model selection: Cap, Crimson, Titan, Vision. Changes: height normalization, local skeleton fitting and skin weights, materials, LOD generation, retargeting and gameplay attachment/hit-query setup. License, original third-party notice, source URL and hashes are retained in `SourceArt/Robots`.

The Epic mannequin and weapon assets already in this project retain their original Epic licensing; the robot CC BY license does not relicense them. Local supplemental animations derive from those existing project animations.

## Rebuild

Normal teammates need only `git lfs pull` and UE 5.8. Saved gameplay assets have no dependency on GroupBEditor, Python or Blender at runtime.

For source rebuilding:

1. Run `python3 Tools/GroupB/fetch_robot_source.py` to download and verify the pinned archive.
2. Build the editor-only `Tools/GroupBEditor` plugin and launch UE with Python/EditorScripting enabled. Run `robot_prepare.py` in a renderer-enabled editor (FBX mesh export cannot run with `-NullRHI`).
3. Run Blender with `--background --factory-startup --python-exit-code 1 --python Tools/GroupB/robot_blender.py -- cap` and repeat for crimson, titan and vision. Run `robot_poses.py` similarly without a model argument.
4. Run `robot_assets.py` in Unreal to import materials/meshes, generate LODs and retarget clips. `ROBOT_NAMES` can restrict the operation to one model. Checked-in rigged FBX files provide a fallback when local generated files are absent.
5. Run `build_robot_integration.py` to update Blueprint presentation and size-aware spawn/navigation references without rebuilding map geometry. For weights-only edits use `reimport_robot_meshes.py` instead of regenerating all animations.
6. Run `bake_revision_navigation.py` with `ROBOT_NAV_MAP` set to the map being tested, and wait for its navigation result before PIE. `build_combat_revision.py` reapplies robot presentation after enemy/hit-region rebuilding when robot assets exist.

`run_robot_checks.py` checks the real loaded meshes, projectiles, bone queries, death/rewards and a 40-character batch. `run_tactical_checks.py` checks role decisions and the existing shop/restart loop. `run_robot_stress_checks.py` adds a 40-Tank batch and navigation check; `run_robot_regression.py` runs these together with the retained shop, settings, reload and recoil suites. Evidence and visual limitations are recorded separately in [Validation/Robots](Validation/Robots/README.md).

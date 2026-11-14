# Group B: Enemy / Wave Lab

The combat/economy baseline was integrated into `main` through PR #1/#2. Robot presentation is developed on `featur/enemies`, after merging main at `4eaa95d`. UE 5.8 project, validated on macOS UE 5.8.2.

The current demo is **`GroupC/Testing/L_ShopTest`**, using Matthew's HUD and shop with one enemy per role and no wave respawns. Double-click `Play-Enemy-Lab.command`. **I** toggles invulnerability (ON in this observation mode), **Enter** restores the four enemies, **E** opens the terminal shop (150 demo tokens), **Q** swaps, **R** reloads, **B** cycles rifle modes, and **Esc** opens Settings. See [the tactical prototype and current tuning](TacticalDemo.md). The old ring and original lab below remain as regression fixtures; they are no longer the demo launcher entry.

The current branch uses four separately rigged, 180 cm robots: Cap, Crimson, Titan and Vision. See [model, animation and source details](RobotEnemies.md) and [current robot validation](Validation/Robots/README.md).

This runnable Blueprint lab includes Basic, Fast, Tank and Shooter enemies, Behavior Tree pursuit/attacks, wave spawning, breaks, scaling and a unique death notification. Enemy/wave and integration logic lives in `Content/GroupB`; shared weapon changes live in `Content/Variant_Shooter`. All gameplay remains Blueprint-based. The original First Person map, player assets and default startup map are retained.

## Original lab reference (legacy controls)

1. After first pulling the branch, run `git lfs pull` and confirm that `.uasset` and `.umap` files have downloaded.
2. Open `Ghost_Protocol_Game.uproject`, then open `GroupB/Testing/L_GroupB_AITest` in the Content Browser.
3. Press Play and click the game viewport to capture input. The root `Play-Enemy-Lab.command` now launches the teammate ShopTest observation map. Set `UE_ENGINE` if the engine is not installed at `/Applications/UE_5.8`.

| Input | Action |
|---|---|
| WASD / Mouse / Space | Move, look and jump using the team template |
| Left mouse button | Temporary hitscan gun, 25 damage per shot |
| 1 / 2 / 3 / 4 | Add Basic / Fast / Tank / Shooter on the NavMesh ahead; still subject to the alive cap |
| I | Toggle test invulnerability, off by default |
| G | Swap north/south gate states; one route must remain open |
| R | Reload the lab and start a new run |
| F5 | Run the death notification/reset contract test; press R afterward for a new run |
| P (editor) | Show NavMesh; in PIE use the console command `show Navigation` |

For a first inspection, press I and watch enemies navigate around the wall, then disable invulnerability to test attacks. The HUD shows HP, wave, alive, pending, death notifications, break time, failed spawns and stuck diagnostics. Enemy labels show state and HP; the red line indicates Shooter windup. The original cube presentation has been replaced by robot meshes and animations on this branch; audio remains unchanged.

## Assets and Default Parameters

| Asset | Responsibility |
|---|---|
| `Enemies/BP_EnemyBase` | Character capsule, movement, target tracking, damage, death and presentation events |
| `Enemies/BP_EnemyBasic/Fast/Tank/Shooter` | Subclass parameters and independent robot presentation |
| `AI/BP_EnemyController`, `BB_Enemy`, `BT_Enemy` | Controller and single behavior tree: stop -> attack -> pursue along a complete path |
| `AI/BTS_UpdateIntent`, `BTT_Attack` | Blueprint Service / Task checking target, distance, visibility and attack cooldown |
| `Waves/BP_WaveDirector` | Run/wave state, spawn budget, deduplicated registry and reward event source |
| `Waves/BP_EnemySpawnPoint` | Placeable, disableable spawn points with validity checks |
| `Testing/BP_TestPlayer`, `BP_TestGameMode`, `BP_DebugHUD` | Lab-only gun, health and debug display |
| `Testing/BP_TestGate` | Collision gate + NavModifier for rerouting tests |
| `Testing/FT_DeathAndReset` | Native Blueprint Functional Test |

Adjust enemy attributes in subclass Class Defaults. Select `GroupB_WaveDirector` in the map to adjust wave attributes. Both use the **Group B** category.

| Type / Kind | HP | Damage | Speed cm/s | Reach / range cm | Recovery s |
|---|---:|---:|---:|---:|---:|
| Basic / 0 | 100 | 10 | 300 | 75 capsule-surface gap | 1.0 after 0.5 windup |
| Fast / 1 | 70 | 7 | 450 | 75 capsule-surface gap | 1.0 after 0.5 windup |
| Tank / 2 | 300 | 20 | 180 | 100 capsule-surface gap | 1.0 after 0.5 windup |
| Shooter / 3 | 80 | 8 | 280 | 1400 | 1.5 recovery, plus 0.5-second tracking and 1-second locked aim |

- Wave 1 has 5 enemies, then +3 per wave; whole wave commits simultaneously, capped at 40 from wave 13 onward; break 10 seconds.
- Spawn points must be at least 1000 cm from the player, on the NavMesh, with capsule clearance and a complete path to the player.
- Each wave adds 10% HP, 8% damage and 2% speed, linearly relative to wave 1. The speed multiplier is capped at 1.25.
- Wave 1 is Basic only. Waves 2-3 use `EarlyFastPercent`, default 25%. From wave 4, `BasicWeight/FastWeight/TankWeight/ShooterWeight` default to 55/25/12/8. Negative weights count as 0; all-zero weights fall back to Basic.
- `MixedWaves=false` spawns Basic only; `RandomSeed=415` supports reproducibility. Debug spawns enter the current registry without consuming the normal wave budget.
- `Phase`: 0 stopped, 1 combat, 2 break, 3 preparing/retrying a complete batch. A wave clears only when `PendingSpawns==0` and the registry is empty.

`ActiveEnemies` is an Actor array maintained with AddUnique / RemoveItem and used as a set. Failed spawns preserve the budget. Unexpected destruction stops the run with a failure diagnostic, without rewarding a kill or clearing the wave. Death removes the enemy from the registry immediately; the corpse is cleaned up after 1.5 seconds. An enemy stuck for about 5 seconds retries pathfinding and displays diagnostics; it is not automatically killed.

## Cross-Group Interfaces

**A: Damage and presentation.** Use standard `Apply Damage` on enemies; `Event AnyDamage` handles health and death. Enemy attacks also use `Apply Damage`. The integrated player capsule must block Visibility traces. Enemy dispatchers `OnAttackFeedback`, `OnHurtFeedback` and `OnDeathFeedback` are animation/audio hooks. The temporary gun, 0.2-second damage protection and test player health are lab-only. The game flow must call `StopRun` when the integrated player dies.

**C: Currency and HUD.** Award rewards only from WaveDirector's `OnEnemyDied(RunNumber:int, Number:int, EnemyKind:int, Killer:Controller)`, not Actor Destroyed or enemy presentation events. `(RunNumber, Number)` identifies an enemy within a run; Killer may be null. The Director validates the current run, alive registry and actual death state, removes the enemy, then broadcasts. Duplicate damage/reports, stale notifications and reset cleanup do not broadcast extra events. Subscribers unbind in their own EndPlay and rebind when replacing the Director. Group C determines reward amounts.

The HUD can read `WaveIndex`, `ActiveEnemies.Length`, `PendingSpawns`, `BreakRemaining` and `Phase`, or subscribe to `OnWaveStarted(WaveNumber)` and `OnWaveCleared(WaveNumber)`.

**D: Levels and flow.** Place a Director, SpawnPoints and a NavMeshBoundsVolume covering the arena. Disable `AutoStart` for external control. `StartRun(TargetPlayer)` clears the old run and increments RunId; `StopRun()` stops spawning and all enemy attacks; `ResetRun()` clears the arena and remains stopped. Use one Director per production map. `SpawnKind`, `TrySpawn` and `ReportEnemyDeath` are internal/debug entry points; level flow should use the first three methods.

Gates switch NavModifier areas between Null and Default; gate mesh collision does not participate directly in baking. Modifiers cover the entire opening with capsule clearance. `Config/DefaultEngine.ini` adds `RuntimeGeneration=DynamicModifiersOnly`, the branch's only shared configuration change. New maps need navigation built in advance. If production levels move geometry rather than only switching navigation areas, Group D must decide whether full Dynamic mode is required. Complete blockage is a failure case; the level must restore a route.

These interfaces and test doubles are implemented. The ring integrates Group A's Shooter player/weapons foundation. Enemy presentation and Group D's production map/lockdown still require their owners' integration. Group C integration status is documented separately for each branch; lab results do not establish completion of the team's Final regression.

## Validation and Collaboration

See [acceptance and TDD coverage](TESTING.md) and measured results under `Validation/`. Group B maintains the checklist and balance records; each group runs its own checks and fixes its own defects.

Prefer subclass or Director Defaults for tuning values, and Blueprint graphs for behavior changes. Avoid simultaneous edits to the same `.uasset` / `.umap`; retain the repository's Git LFS rules.

## Optional Development Tools and References

`Tools/GroupBEditor` is a local editor asset-generation tool using C++ and Unreal's Blueprint editing APIs. It generates ordinary Blueprint/Behavior Tree assets only, contains no runtime gameplay logic and is not enabled in `.uproject`. Playing or editing existing Blueprints does not require compiling it.

`Tools/GroupB/build_all.py` can rebuild these assets; **it overwrites manual edits to Group B graphs and test maps**. Commit changes before running it. `editor_session.py` is a local development Python command queue and does not run during normal startup.

```sh
# Optional: build the editor tool only to regenerate assets. Close this project's editor first.
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Build/BatchFiles/RunUAT.sh" BuildPlugin \
  -Plugin="$PWD/Tools/GroupBEditor/GroupBEditor.uplugin" \
  -Package="$PWD/Saved/GroupB/EditorPlugin" -TargetPlatforms=Mac -Rocket
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/EditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/build_all.py" -unattended
```

- [Epic Behavior Tree Quick Start](https://dev.epicgames.com/documentation/en-us/unreal-engine/behavior-tree-in-unreal-engine---quick-start-guide): reference for Controller / Blackboard / BT / NavMesh structure. This project implements its own service, attack task and spawn accounting.
- [Matt Aspland: Enemy Horde Wave System](https://www.youtube.com/watch?v=gP2ozW0dLZ0): wave-loop reference. No tutorial assets were imported; retry, deduplication, caps and reset were implemented separately.
- [Epic First Person Template](https://dev.epicgames.com/documentation/en-us/unreal-engine/first-person-template-in-unreal-engine): the original lab inherits the repository template. This integration uses the player and weapons from Michael's Arena Shooter addition. Wave enemies retain the Group B Behavior Tree; template StateTree/EQS NPC spawners are not enabled.
- [Epic Functional Testing](https://dev.epicgames.com/documentation/en-us/unreal-engine/functional-testing-in-unreal-engine): native Blueprint FunctionalTest.
- [Team TDD](https://docs.google.com/spreadsheets/d/1jspS4jMX-dfv03hyrFvjCi13FWNVDR6P/edit) and [responsibility assignments](https://docs.google.com/document/d/1b2jffKBwP_tv8FVHfJ04r-YDaNc05RkH/edit).

Robot model/animation integration and rebuilding: [RobotEnemies.md](RobotEnemies.md).

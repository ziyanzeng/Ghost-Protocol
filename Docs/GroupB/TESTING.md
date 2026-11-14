# Acceptance and Balance Records

## Current feature branch: Robot Enemies

`featur/enemies` uses four independently bound robots at a common 180 cm reference height. Current tests and explicit visual/performance limits are in [Validation/Robots](Validation/Robots/README.md); rebuild instructions are in [RobotEnemies.md](RobotEnemies.md). `run_robot_regression.py` runs fresh PIE worlds for robot, tactical, shop, weapon, recoil and Tank stress checks. Legacy cube dimensions in earlier reports are historical.

## Previous main: Enemy Behavior and Gun Feel

Current controls, tunables and reproducible checks: [COMBAT_REVISION.md](COMBAT_REVISION.md). Latest evidence: [Validation/CombatRevision](Validation/CombatRevision/README.md). Automated logic/trajectory checks and default-paced automated aim are separate from human feel/balance acceptance.

## Previous Baseline: Combat and Economy Loop

Controls and interfaces are in [ECONOMY_INTEGRATION.md](ECONOMY_INTEGRATION.md); historical evidence is in `Validation/Economy/`. Existing waves, weapons, Dash and ring navigation are retained. Economy adds kill rewards, the 150-token rifle terminal, balance/purchase feedback and reset to zero.

- Economy: 27/27, covering 149/150 boundaries, duplicate purchases, actual equipment, refunds, distance/occlusion, four rewards, duplicate/stale/invalid killers, death and restart.
- Combat: 40/40, adding pistol-only startup, two-weapon regression after an E purchase, and ten-wave reward reconciliation.
- Ten waves: 185 deaths and 2735 total rewards, matching balance and deduplication records. This test accelerates waves and directly applies test damage.
- Fresh-start compilation: 63 Blueprints, 0 errors and 0 warnings.
- Default-paced three-wave, UI interaction and standalone launch results are in this validation archive. Automated results do not replace human balance acceptance.

The first combat regression found that the terminal visual blocked projectiles. Correcting BodyInstance collision, disabling terminal collision at runtime and moving the terminal beside spawn resolved the failure; combat regression then passed.

## Historical Baseline: Shooter and the 100 m Ring

See [COMBAT_RING.md](COMBAT_RING.md) for entry points and controls. These independent checks use the real Shooter player, pistol/rifle projectiles and static ring map, with no gate cases. Results are in `Validation/CombatRing/`; old lab reports remain as historical baselines.

- Automated regression 38/38: real keyboard input, both weapons killing all four enemy types, occlusion, attack cooldown/windup, navigation in both directions, 16 spawn points, ten waves/185 enemies, death and restart in three phases.
- Native `FT_DeathAndReset` passed on a temporary ring instance; the actual dispatcher delivered one event with a valid payload. The temporary instance was not saved in the demo map.
- Compilation of 36 relevant Blueprints: 0 errors and 0 warnings.
- The ten-wave test shortens spawn/break times and applies lethal damage automatically. Real projectile kills with both weapons are tested separately. These results are not human balance feedback.

This integration fixed Shift triggering both switching and Dash, delayed input-context addition by the parent controller, duplicate instances from generation scripts, and asynchronous map-loading locks preventing navigation builds or persistence. Input contexts are replaced after parent initialization. Navigation waits for the lock to clear, builds, saves after completion, and is verified after reload.

## TDD Coverage

The following groups cover 14 sub-features from the team plan. Implementation does not imply acceptance of integration with other groups' production systems.

| TDD | Branch implementation | Acceptance evidence |
|---|---|---|
| F003a, b, c, d, h (5) | Shared enemy attributes, player tracking, NavMesh pursuit, melee, damage/death/cleanup and presentation hooks | Wall navigation, cooldowns, wall occlusion, death deduplication and stopped attacks |
| F003e, f, g (3) | Fast, Tank and Shooter subclass configuration; Shooter windup/hitscan | Mixed variants, Shooter hits and occlusion |
| F004a, b, c, e (4) | Valid spawning, budget/registry, wave start/clear, scaling/breaks and concurrency cap | Invalid spawns, no premature clear with pending enemies, ten-wave counts, cap saturation and reset |
| F004d (1) | Configurable composition weights and fixed random seed | All four types, specified weights and identical sequences across two seeded runs |
| F010f (1) | This checklist, real PIE regression scripts, Blueprint Functional Test and interface documentation | Group B checks completed; team-wide flow and human three-wave acceptance still require participation |

## Reproduce the Checks

Automated tests invoke Blueprints in real UE PIE with actual NavMesh, collision, traces and timers, not an external algorithm simulation. The ten-wave test uses a 0.06-second spawn interval, 0.2-second breaks and automatic lethal damage. It validates counts/state transitions rather than normal-paced human combat balance.

Run in a fresh editor session on macOS; close the project's existing editor first:

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" /Game/GroupB/Testing/L_GroupB_AITest \
  -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_checks.py" -unattended
```

This entry point enables only built-in engine tools, without GroupBEditor. Results go to the ignored `Saved/GroupB/runtime-checks.json` and `functional-result.json`; exceptions go to `runtime-checks-error.txt` / `checks-launch-error.txt`. Tests take about 1-2 minutes and leave a playable new run with invulnerability enabled.

In normal PIE, press **F5** to run the map's `FT_DeathAndReset` independently. Success stops the run; press **R** to restart. This Blueprint binds the actual `OnEnemyDied` dispatcher and checks received counts and Run/Enemy/Kind payloads, not just the Director's internal count.

## Human Play Checklist (Old AI Lab)

These items require a person to play and verify them. Automated results do not check these boxes.

- [ ] Complete three consecutive waves with default parameters; assess pressure, damage feedback and the 10-second break rhythm.
- [ ] Toggle gates with G and follow enemies through both routes; inspect openings with P/navigation debugging.
- [ ] Stay in narrow spaces and corners; confirm no persistent crowding or attacks through walls with 20 enemies.
- [ ] Move behind cover or out of range during Shooter windup; confirm no hits through walls.
- [ ] Press R during spawning, combat and breaks; confirm initial wave, health and counts are restored.
- [ ] Die with invulnerability disabled; enemies stop and resume correctly after restart.
- [ ] Pull LFS and open the lab on another machine; verify input, rendering and navigation.

## Production Cross-Group Integration Checklist

- [x] A: Shooter weapons damage all four enemy types through Apply Damage; the player receives melee/hitscan damage with correct Visibility collision (automated regression).
- [ ] A: Attack, hurt and death feedback trigger the correct animation/audio without duplicate damage.
- [x] C: One lethal hit awards once; repeated lethal damage, corpse destruction and ResetRun do not duplicate rewards (automated regression).
- [x] C: HUD provides Pending, Alive, BreakRemaining and balance; stop/restart clears events and economy state (automated regression).
- [ ] D: All production arena spawn points pass distance, clearance and complete-path checks.
- [ ] D: Lockdown leaves a route open; navigation recovers afterward; complete blockage reports failure explicitly.
- [ ] D: Production player death/level exit calls StopRun; retry calls StartRun or ResetRun followed by StartRun.
- [ ] Everyone: Regress the full loop of weapon upgrades, rewards, gates and mixed waves. Each group fixes its own defects.

## Initial Balance Baseline

Initial values validate behavior, not final difficulty. The test gun takes 4 hits for Basic, 3 for Fast, 12 for Tank and 4 for Shooter, increasing as wave HP scales. Wave 1 has 5 enemies; Fast joins in waves 2-3 and Tank/Shooter from wave 4. Recalibrate time to kill once production weapon damage is settled.

Record wave, weapon damage/upgrades, enemy weights, average clear time, minimum HP, cause of death and stuck positions when tuning. Establish correct navigation/counts before adjusting pacing. Do not automatically remove stuck enemies to make acceptance pass.

## Issues Fixed During Development

- Gate meshes baked into static navigation left routes closed after opening: disable mesh navigation influence and use a NavModifier covering the entire doorway.
- Navigation remained Static at runtime: explicitly configure DynamicModifiersOnly in shared settings and verify after reload.
- Re-evaluating pure random nodes made selection unstable: cache one random draw per selection and retest with a fixed seed.
- Reset left corpses awaiting delayed destruction: ResetRun clears all EnemyBase instances, including dead actors not yet destroyed, without rewards.
- Positional Rotator arguments pointed the screenshot camera at the sky: use explicit pitch/yaw/roll keywords and correct spawn orientation and light angles. Lab lights are Movable and do not require baking.
- A 1.1-second cooldown-test wait could precede the next Behavior Tree refresh: wait 1.5 seconds while still checking that damage cannot repeat within the same cooldown window.
- Calling the FunctionalTestingManager CDO directly from Python triggered a UE 5.8 world-context assertion: automation uses native `ftest start`; manual testing uses the Blueprint F5 entry point.

# A+B Combat Ring Integration

Demo map: `/Game/GroupB/Testing/L_GroupB_CombatRing`. Open the project in UE 5.8 and press Play in this map, or run `Play-Enemy-Lab.command` from the repository root.

| Input | Action |
|---|---|
| WASD / Mouse / Space | Move, look, jump |
| LMB | Fire real projectiles using the Shooter template |
| Q | Switch between owned pistol and rifle |
| R / B / Esc | Timed reload / rifle fire mode / paused mouse settings |
| E | Buy the rifle for 150 tokens within 3 m of the terminal with clear line of sight |
| Left Shift | Horizontal dash at 1800 cm/s; recharge after 2 seconds once both uses are spent |
| I | Test invulnerability, off by default |
| Enter | Clear and reload the current demo map; available after death |

Current main starts with a pistol and 0 tokens. Earn tokens from kills and buy the rifle at the terminal; see [economy integration](ECONOMY_INTEGRATION.md). Player health remains 500 HP. Pistol/rifle magazines are 18/40; both reload in 2 seconds. See [combat revision](COMBAT_REVISION.md) for body damage, modes, recoil and sensitivity settings. The ring does not expose the old lab's debug hitscan gun or gate controls.

## Map and Waves

The playable area has an outer diameter of approximately 100 m and a central obstacle diameter of 20 m, giving the ring a radial width of 40 m. Outer walls and the central obstacle are 5 m tall. Four fixed cover clusters leave wide routes around them. The floor extends beneath the outer walls to avoid gaps at the cylinder mesh edge; the walls define the playable boundary.

Sixteen spawn points are distributed evenly at a radius of 44 m and use the existing distance, collision and complete NavMesh path checks. The map has one Director with AutoStart disabled; the initialized, possessed player starts it once.

Each wave now commits simultaneously: 5 enemies in wave 1, +3 per wave, capped at 40 from wave 13 onward. Breaks remain 10 seconds; existing weighted composition and attribute scaling remain. The UI retains Shooter health/ammo and adds wave, alive, pending, break and test status.

## Integration Boundaries

- `BP_CombatPlayer` inherits from the Shooter player. Invulnerability filters damage before the parent AnyDamage handler; normal damage remains with the parent. Death stops the weapon and Director before running the parent's death presentation.
- `BP_CombatController` retains Shooter BeginPlay, UI and firing input but does not subscribe to the callback that respawns the original Shooter player after pawn destruction. The controller handles Enter independently of whether the player pawn still exists.
- Shooter originally binds weapon switching to Left Shift, conflicting with Dash. The separate `IMC_CombatWeapons` changes only keyboard weapon switching to Q. It replaces the original weapon context without editing the team's template input assets.
- `BP_CombatGameMode` inherits from GameModeBase. It does not spawn template NPCs, create team scoring or add local players.
- The `StartRun / StopRun / ResetRun` and unique `OnEnemyDied` contracts are unchanged. Both sides use standard Apply Damage / AnyDamage.
- Dash in the shared First Person base was fixed separately, preserving input and the two-use, 2-second recharge rule. Normalize horizontal movement and multiply by DashSpeed, override XY and preserve Z; use facing direction while stationary.

Restart calls ResetRun and reloads this map, destroying the previous world's player, enemies, weapons, projectiles and UI. RunId identifies runs within a world and starts at 1 after a map reload. The demo does not persist economy state across worlds.

## Validation Entry Points

The `Validation/CombatRing/` results below are historical evidence for the A+B two-weapon version. Current enemy/gun revision results are in `Validation/CombatRevision/`; `Validation/Economy/` records the previous economy baseline.

`Tools/GroupB/run_combat_checks.py` validates weapon projectiles, input, enemy attacks, navigation, waves and restart in real PIE. Enable Python, EditorScriptingUtilities and the optional GroupBEditor test tools; gameplay does not depend on them. Checks do not modify content assets or run gate cases.

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/CombatEditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_combat_checks.py" -unattended
```

Build the tools using the README's BuildPlugin command, with Package set to `Saved/GroupB/CombatEditorPlugin`. Reports go to `Saved/GroupB/combat-checks.json`; exceptions go to `combat-checks-error.txt`. The ten-wave check shortens timings and automatically applies damage, proving counts and state only. Real weapon checks run separately, and normal-paced playthroughs are recorded separately.

`Tools/GroupB/run_combat_playthrough.py` also provides a default-paced three-wave check using only built-in Python/editor scripting. For the archived CombatRing run, it aimed automatically and fired the real rifle without invulnerability, direct damage, or changes to timings or health. It completed three waves and 24 kills. This is still automated evidence; human three-wave play and balance feedback remain unchecked. See [Validation/CombatRing](Validation/CombatRing/README.md) for evidence and limitations.

## Incremental Editing

`build_dash.py` replaces only the base class Dash graph branch. `build_combat_ring.py` generates the integration subclasses, separate input configuration and ring map. Both use editor tools to generate ordinary Blueprints without adding runtime C++ dependencies. Rebuilding overwrites manual edits to these target assets; commit first. Do not use `build_all.py` to overwrite existing enemies and the old lab wholesale.

Existing LFS assets may be read-only. Ensure target assets are writable before editing and coordinate with teammates who own the same assets. Normal play does not require rebuilding assets.

# A+B+C Combat and Economy Integration

Play `/Game/GroupB/Testing/L_GroupB_CombatRing` on main, or run `Play-Enemy-Lab.command` from the repository root. The original First Person template remains the project default map.

Start with 500 HP, 0 tokens and a pistol only. Basic/Fast/Tank/Shooter kills award 10/15/30/20 tokens respectively. The graybox terminal ahead and to the right of spawn sells a rifle for 150 tokens. While alive in an active run, press **E** within 300 cm with clear line of sight to buy it. Purchasing does not pause waves; success equips the rifle immediately. **Q** switches weapons, **Shift** dashes, **I** toggles test invulnerability (off by default), and **Enter** restarts. F7/F8 economy debug inputs are disabled.

## Integration and Ownership

- `BP_CombatGameMode.PlayerStateClass` points to Group C's `BP_PlayerState`. Group C continues to own the wallet, catalogue, spending, ownership records, refunds and purchase events.
- `BP_CombatController` waits for the wallet, Director and terminal, then binds death and wave-start events once. The player waits for `EconomyReady` before receiving the pistol and starting waves once.
- `OnEnemyDied(RunNumber, Number, EnemyKind, Killer)` is the sole reward source. It accepts only valid kills by the current controller, the current run number, valid enemy kinds and unprocessed enemy IDs. Null killers, other controllers, stale runs, duplicate notifications and cleanup award nothing.
- Reward values live in the controller's `KillRewards` array. `TokensEarned` and `RewardedEnemyIds` support diagnostics and reconciliation. Wave 1 calls `ResetWallet`, clears deduplication records and records the new world-local RunId. The HUD reads the actual wallet balance every frame rather than accumulating event deltas.
- Group C's `IMC_ShopTerminal` / `IA_Interact` responds only to **Started**, preventing repeated interaction while held. The terminal visual has no collision; existing walls, the central obstacle and cover still block characters, projectiles and interaction sight lines.
- `TryBuyItem("Rifle")` retains the original transaction flow. An incremental postcondition in `GiveWeaponToPlayer` confirms that the equipped weapon has the requested class, is a valid Actor and actually exists in inventory. Failure follows the existing refund branch without recording ownership.
- Death calls StopRun and rejects purchases/rewards, retaining the final balance for inspection. Enter clears the wallet, calls ResetRun and reloads the world, destroying the old player, weapons, projectiles, HUD and event bindings. The new run starts at wave 1 with full health, zero tokens and a pistol only.

`ResetWallet` resets economy data only; it does not remove weapons. A full new run uses Enter's world-reload flow. Reward deduplication does not persist across worlds. Multiplayer economy, upgrades, a production shop UI, gate/lockdown behavior and final balancing are outside this increment.

## Incremental Editing and Validation

`Tools/GroupB/build_economy_integration.py` updates only the integration player/controller/HUD/GameMode, wallet postcondition and one terminal. It does not rebuild enemies, waves, map geometry or navigation. `build_combat_ring.py` includes the same connections so a later rebuild will not restore the free rifle. Do not run `build_all.py` to overwrite other assets wholesale.

The optional editor tools now support Enhanced Input event nodes. Gameplay has no runtime C++ or GroupBEditor dependency. First use the README's BuildPlugin command to build into `Saved/GroupB/EconomyEditorPlugin`, then launch:

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/EconomyEditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_economy_checks.py" -unattended
```

Replace the final script path with `run_combat_checks.py` for combat regression; run each suite in a separate fresh PIE session. `run_combat_playthrough.py` needs only built-in Python/editor scripting. It aims automatically and uses real projectiles, earns tokens with the starting pistol, and buys the rifle through the controller's terminal distance/visibility checks. It does not inject tokens, apply direct damage, teleport or enable invulnerability.

Results go to the ignored `Saved/GroupB/` directory; this run's archive is in `Validation/Economy/`. Automated regression, automated three-wave play, UI interaction checks and human balance acceptance are recorded separately.

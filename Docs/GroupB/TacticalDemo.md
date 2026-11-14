# Four-role tactical observation prototype

Launch `Play-Enemy-Lab.command` into Matthew's `/Game/GroupC/Testing/L_ShopTest`, with his gameplay HUD and shop. This replaces the old standalone ring demo entry. His map was a copy of the ring; its geometry is retained, with a reachable sniper platform, ramp and additional cover. The historical Group B map remains for regression; the team's default startup map is unchanged.

The placed Director enables `ObservationMode`: exactly one Basic, Fast, Tank and Shooter (displayed as Sniper) is validated and spawned together. There are no subsequent waves or replacements. Invalid spawns retain all four pending enemies and retry with a diagnostic. Enter reloads this map and restores the four roles.

Observation defaults: invulnerability ON (`I` toggles), one pistol, 150 explicitly provided demo tokens. `E` opens the existing terminal shop to buy a rifle; `Q` swaps, `R` reloads, `B` changes rifle mode, Esc opens Settings. Both default sensitivity axes remain 0.1. Ordinary wave maps retain zero starting tokens and normal vulnerability.

## Policies and playtest starting values

| Role | Prototype policy |
| --- | --- |
| Basic / rifle | 100 body HP, 300 cm/s. Within 30 m with sight, fire three shots spaced 0.15 s apart, 6 damage each; 0.35 s tracking, 0.18 s direction lock, 0.8 s recovery. |
| Fast / flanker | 70 HP, 450 cm/s. Plan a reachable goal 6.5 m behind and 5.5 m beside the player, preferring a concealed waypoint behind the player. Move in bounded flanking intervals, then fire a pistol inside 18 m (8 damage). At capsule surface gap <= 1 m, switch to knife: 0.5 s windup, fresh range/sight check, 1 s stationary recovery. |
| Tank / riot shield | 300 body HP. Normal movement 300 cm/s; first clear sight deploys a separate 150 HP shield, reducing speed to 140 cm/s. Shield turning is capped at 90 degrees/s. Front hits land on the shield's physical collider; rear hits hit the existing body regions. Breaking the shield restores normal movement and does not heal or kill the body. Melee retains its windup/recovery. |
| Shooter / sniper | 80 HP. Starts on the authored high point, 100 m range, 18 damage. Track for 0.5 s, lock the ray for 1 s, fire along the saved ray, recover 1.5 s. Does not chase the player down from the platform. |

On nonlethal damage, choose once between return fire and seeking the nearest reachable, occluded cover marker; reaction cooldown is 3 s. If no valid cover exists, return fire is the fallback. Sniper cover candidates must be elevated and within 14 m of its home. An already locked sniper shot completes its locked attack before moving. `ReactionPolicy` is -1 for random, 0 for return-fire, 1 for cover, allowing deterministic tests. These are prototype choices, not trained or predictive AI.

All runtime logic is saved Blueprint. The existing Behavior Tree moves toward a non-colliding goal actor and invokes attack tasks; no second movement controller runs alongside it. Spawn preflight and cover/flank planning use the same Standard/Tank navigation data. Stalled movement reports a navigation failure and retries; it never silently kills an enemy.

The template projectile Character-only damage path now also accepts a riot shield on its cast-failure branch; the original one-hit guard remains upstream. Body-region multipliers (head 2 / torso 1 / legs 0.6), death collision release, the unique Director death event, wallet ownership/deduplication and normal wave mode remain shared. `StartRun / StopRun / ResetRun` and event signatures are unchanged. Shields and goal actors are destroyed on enemy death, StopRun and EndPlay. Reset cleanup earns no tokens.

## Rebuild and integration

- `fix_shop_input.py`: shop and Settings share explicit input ownership. Opening the shop stops held fire and blocks new trigger presses, including a weapon bought while the menu is open. Esc closes the shop before opening Settings. Closing Settings returns to gameplay. Reload state is not lost through menu transitions.
- `revise_enemies.py` and `revise_waves.py`: opt-in wrappers keep ordinary wave behavior available.
- `revise_tactics.py`: goal/cover/shield assets and tactical functions; key tuning fields are in `BP_EnemyBase`, role tuning values in each enemy subclass Class Defaults and role selection in `TacticalInitialize`.
- `build_tactical_demo.py`: observation Director/HUD hooks and tagged map additions. Rerunning the map builder removes only `GroupB.TacticalDemo.Generated` actors. Navigation is rebuilt and saved after editor ticks.
- `build_combat_revision.py`: reapplies tactical/observation functions after legacy enemy rebuilding, and shop fixes after weapon/settings rebuilding. It does not regenerate the teammate's map.
- `run_tactical_checks.py`: real PIE checks, including physical player projectiles against the shield/body, dodges, reaction decisions and movement, rewards, shop and restart.

The optional GroupBEditor plugin is an editor authoring/test aid only; saved gameplay does not depend on it. Visual behavior and combat balance still require the user's playtest feedback.

Robot model/animation integration and rebuilding: [RobotEnemies.md](RobotEnemies.md).

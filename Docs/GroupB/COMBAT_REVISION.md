# Combat playtest revision

Current demo: `/Game/GroupB/Testing/L_GroupB_CombatRing`, UE 5.8.2. Run `Play-Enemy-Lab.command`. The 100 m ring, 20 m central obstacle, economy, 150-token rifle purchase, Dash, death and Enter restart remain. Gameplay is saved Blueprint content; the editor authoring plugin is not a runtime dependency.

## Controls and defaults

| Input | Behavior |
|---|---|
| LMB | Pistol/semi: one shot per press; burst: one two-shot group; automatic: hold |
| R | Reload a partial or empty magazine; empty also starts reload automatically |
| B | Rifle cycles semi → two-round burst → automatic; starts automatic |
| Q | Swap owned weapons; cancels unfinished reload/burst |
| Esc | Pause and open mouse settings; Esc or Save and resume closes |
| E | Buy rifle within 3 m and line of sight, while alive in a running game |
| Shift / Space | Dash / jump |
| I | Test invulnerability, off by default |
| Enter | Reset the run and reload map, including after pawn destruction |

Pistol: 18 rounds; rifle: 40. Both reload in 2 seconds, with unlimited reserve ammunition. Reload completion never resumes held fire. Swapping preserves remaining ammunition and cancels partial reload progress; equipping an empty weapon starts a fresh reload. Each weapon owns `ReloadSeconds`, so a future machine gun can take longer without changing the shared system.

Settings are UMG sliders for horizontal/vertical mouse input, from 0.1× to 2× the former effect, default 0.1× each (updated after the November 13 playtest). `BP_PlayerPreferences` saves to `GhostProtocolPlayerPreferences`. Closing saves; mouse capture end and restoring defaults also save. Settings survive map restart and game relaunch. Existing saved preferences are preserved; Restore defaults sets both axes to 0.1×. The [default-change regression](Validation/SensitivityDefaults/README.md) records the focused 21-check rerun. Recoil is applied through ControlRotation, independent of mouse scaling. Pausing freezes world time and reload/attack timers; opening settings cancels firing/bursts.

## Enemies and atomic waves

Shooter tracks for 0.5 s (yellow line), saves world origin/direction, then locks for 1 s (red line). It stops movement and fires only that saved ray, against the first Visibility blocker. Recovery is 1.5 s. Loss of range/visibility before lock returns it to pursuit. After lock, player motion does not alter the ray.

Melee stops for 0.5 s, rechecks capsule-surface distance, height and line of sight, strikes once, leans forward briefly, then stays still for 1 s. Leaving reach or moving behind cover makes it miss. Death/StopRun interrupts both attacks. Death disables all actor collision immediately, stops movement/AI intent, topples the graybox over 0.15 s and removes it after 1.5 s. Existing attack/hurt/death dispatchers remain animation/sound hooks.

| Variant | Capsule radius / half height (cm) | Width / height scale | Base speed (cm/s) |
|---|---|---|---:|
| Basic | 34 / 88 | 1 / 1 | 300 |
| Fast | 22.7 / 58.7 | 2/3 / 2/3 | 450 |
| Tank | 68 / 176 | 2 / 2 | 180 |
| Shooter | 27.2 / 88 | 0.8 / 1 | 280 |

Navigation has Standard (34 radius / 176 total height) and Tank (68 / 352) agents. The Director's explicit nav references select the same dataset for spawn preflight as the enemy's navigation properties use. Capsules block movement but ignore Visibility/projectiles. Query-only body boxes block those channels; the separate graybox meshes have no collision.

Head is yellow (2× damage), torso retains variant color (1×), legs are dark gray (0.6×). `BPI_HitZones.GetHitMultiplier(HitComponent) -> Multiplier` is the new optional projectile contract. The original projectile first-hit guard invokes `ApplyLocalizedHit`, then `ApplyPointDamage`. **Only EnemyBase AnyDamage subtracts health.** Generic damage and explosive impacts use the torso baseline. Death/reward notifications retain their old signatures and attribution guards.

Wave count is `min(5 + 3*(WaveIndex-1), 40)`. Wave 13 onward stays at 40 while attributes keep scaling. `MaxAlive`/`SpawnInterval` remain legacy serialized fields; current ring spawning uses `MaxWaveEnemies=40` and no per-enemy interval.

Sixteen anchors each offer five candidate offsets. The whole roster is retained across retry; each candidate must have 10 m player clearance, variant capsule clearance, a complete matching-nav path, and spacing from other batch reservations. Preparation/commit run in one game frame. All successful spawns register before AI activation. `OnWaveStarted` fires once after roster preparation and before spawning, retaining Group C's run-ledger initialization order; retries do not repeat it. Any commit failure destroys the inactive batch without rewards, retains the whole budget, and retries after 0.5 s. After 5 s the HUD shows a concrete last blocking reason. Pending budget or live actors prevent clear. Unexplained actor disappearance stops the run with a failure diagnostic; it is never a kill or an implicit clear. Breaks remain 10 s.

## Fire modes, recoil and spread

| Weapon / mode | Interval | Pitch / horizontal kick | Recovery delay / rate | Spread half angle |
|---|---|---|---|---|
| Pistol | 0.25 s | 1.20° / ±0.15° | 0.18 s / 6°/s | 0.20° |
| Rifle semi | 0.25 s | 0.65° / ±0.10° | 0.12 s / 8°/s | 0.10° |
| Rifle burst | 0.12 s within group; 0.30 s after last | 0.85° / ±0.16° | 0.20 s / 6°/s | 0.15° |
| Rifle auto | 0.15 s (~400 RPM) | 1.00° / ±0.20° | 0.35 s / 3°/s | 0.20° |

The weapon's mode arrays centralize these tunables. Automatic vertical kick ramps from ×1 to ×1.6 by shot 9. A gap of at least 0.35 s resets the streak. Switching weapon/mode does not erase recoil debt or existing firing cooldown. A burst completes on release, but reload/swap/mode/death/menu interrupts remaining bullets. An empty last round starts reload; a held trigger cannot queue another shot after it.

Each shot uses current control aim and a separately sampled angular cone, traces from the camera, and launches the real projectile from the weapon muzzle toward that point. Then it applies view recoil, affecting the following shot. Recovery removes only remaining system-added pitch/yaw debt, at degrees per second; opposite player input consumes that debt. It does not target an old world heading. Template AI weapon owners retain their supplied target transform.

`LastMouseYaw/Pitch`, `LastAppliedRecoilPitch/Yaw`, `RecoilDebtPitch/Yaw`, `LastAimDirection`, `LastSpreadDirection`, `LastShotAimPoint` and projectile `LastImpactPoint` support Blueprint inspection. Optional `DebugCombatTrace` flags on the combat player, weapon and projectile emit separate mouse, recoil, aim/spread and actual-impact log entries; they default off.

These are project-specific trial values, not PUBG data. Parameter separation was informed by PUBG's official [31.1](https://pubg.com/en-asia/news/7582), [42.1](https://pubg.com/en/news/10179) and [15.1](https://pubg.com/en/news/1727) discussions. No models or animations were imported.

## Rebuild and verification

Use `Tools/GroupB/build_combat_revision.py` with `REVISION_STAGE='all'` for an incremental graph rebuild. Stages `enemies`, `hitzones`, `weapons`, `recoil` are also supported; enemy and weapon stages reapply dependent layers. This does not regenerate map geometry. Run `bake_revision_navigation.py` after changing navigation agents/geometry. The older full and ring generators reapply current combat rules so they cannot silently restore instant reload or old spawning. They still overwrite their explicitly owned graphs/actors: commit hand edits first.

`run_revision_regression.py` runs each suite in a fresh PIE world and saves separate JSON evidence under `Saved/GroupB`. Archived current evidence is in [Validation/CombatRevision](Validation/CombatRevision/README.md). Count tests use fixtures/direct damage; projectile tests use real guns; the default three-wave check uses automated aim and real damage/currency. These prove different things. Human dodge success, reload exposure, kill ammunition and recoil feel still require playtesting before tuning values further.

# November 20 playtest follow-up

Historical checkpoint: the cover policy and price table below are superseded by
[the pursuit, recoil and Vitality update](PURSUIT_RECOIL_VITALITY.md). Its original
validation remains evidence of that earlier revision only.

## Published baseline and scope

Before any changes in this follow-up, `alpha-version` was pushed and its remote
SHA verified as `c2757fbdbc5b0b061d60e84d311f49920f77eefa`. Tom reported
approximately one hour of play and described the prototype as broadly playable.
He specifically requested automatic reload on an empty magazine, reliable
pursuit/cover movement, and a modest reduction to later Damage upgrade prices.
This is a user-reported play session, not evidence of specified stage clears,
continuous ten-stage acceptance, or comparative build balance.

This follow-up is INT-009 maintenance of the already merged work. No additional
team branch is merged and no teammate's contribution is reattributed. The team
weapon component, inventory, animations, map, HUD, shop, wallet, behavior tree,
attack graphs, shield and death ledger remain authoritative. The original local
experimental checkout is unchanged. No new third-party assets are imported.

## Automatic empty reload

`BP_WeaponMaster.EnsureAlphaAutomaticReload` starts the existing `BeginReload`
after the last accepted shot. A component update also catches an equipped empty
weapon receiving new reserve ammunition. The guard requires a live Alpha run,
a living owner, the equipped component, positive reserve and a closed shop.
The magazine stays empty until ordinary reload completion transfers the actual
deficit from current reserve. The existing paired animation, audio phases and
reload-speed upgrades are retained.

Holding the trigger in automatic mode resumes shooting after completion.
Release, holster and death clear that intent. Single/burst modes require a new
press after reloading. R remains available for a partial magazine. Firing can
still interrupt a loaded-magazine reload; an empty reload cannot be interrupted.

The new fixture exposed an existing lifecycle omission: presentation cleanup
after death did not necessarily cancel the component's pending transfer timer.
`CancelAlphaReloadAfterRun` now clears that timer, reload state and trigger when
the owner dies or the Alpha run ends. It does not cancel a living holstered
weapon's already-started reload.

## Enemy diagnosis and movement policy

Three source behaviors could look like enemies giving up:

- The original actor-goal MoveTo has an 85 cm acceptance radius, while ordinary
  melee adds only 75 cm beyond capsule surfaces. With overlap radii included,
  navigation can report arrival while the attack range check still fails. The
  fixture reproduces the boundary using the source move parameters and then
  verifies that the corrected policy closes the gap and attacks.
- Tactical Snipers explicitly returned to `HomePosition` and held there, even
  without a useful line of sight. This was a deliberate old policy that does
  not match the requested Alpha behavior.
- The old no-progress branch called StopMovement without selecting an alternate
  reachable destination. Attack actions also disable movement temporarily;
  idle movement now repairs an accidentally retained disabled movement mode.

All four Alpha roles now use the retained zero-radius `BP_TacticalGoal` actor.
The original behavior tree continues to run its service, MoveTo and attack
task. Historical callers stay on their original policy unless they opt into
`AlphaContinuousMovement` through the formal Alpha initializer.

The only movement intentions are `0 = CHASE` and `1 = SEEK COVER`. Each enemy
randomly reconsiders them every 3-6 seconds. Cover must be reachable on the
matching Standard/Tank NavMesh, occluded from the target, and farther than
250 cm; otherwise the enemy pursues the player. Reaching cover immediately
requests another decision instead of entering a permanent cover-idle state.
Snipers move for at least 1.25 seconds after each completed attack/recovery.

Melee windup, locked sniper warning and recovery remain bounded attack actions;
they intentionally stop movement briefly. Four-sniper lock admission and
locked shot direction remain unchanged. Taking damage requests a future
movement decision without introducing a stationary return-fire mode.

`PulseAlphaMovement` checks independently of the behavior-tree service. After
two seconds without position progress, `RecoverAlphaNavigation` aborts the old
path and chooses a reachable local detour before resuming pursuit. A live idle
enemy in disabled movement returns to walking. Dead/stopped enemies are never
reactivated. There is no teleport, wall bypass, collision disable or map rebuild.

## Damage price adjustment

Only Damage changes from `ceil(120 * 1.65^owned / 10) * 10` to
`ceil(120 * 1.60^owned / 10) * 10`. Its +12% base damage per level and ten-level
cap are unchanged. Every other item's price/effect, the 150-token rifle,
rewards, affordability checks and refunds remain unchanged.

| Purchased level | Previous cost | New cost |
| --- | ---: | ---: |
| 1 | 120 | 120 |
| 2 | 200 | 200 |
| 3 | 330 | 310 |
| 4 | 540 | 500 |
| 5 | 890 | 790 |
| 6 | 1,470 | 1,260 |
| 7 | 2,430 | 2,020 |
| 8 | 4,000 | 3,230 |
| 9 | 6,600 | 5,160 |
| 10 | 10,880 | 8,250 |

`rules.price` takes an explicit upgrade category so Health, which also has a
120-token base price, is not accidentally discounted. Only ten existing
`DT_AlphaShopItems` Cost cells change; row IDs and the transaction graph remain.

## Blueprint reading and durable authoring records

1. `BP_WeaponMaster`: `EnsureAlphaAutomaticReload`,
   `CancelAlphaReloadAfterRun`, then retained `BeginReload` / `CompleteReload`.
2. `BP_EnemyBase`: `InitializeAlphaMovement`, `SelectAlphaMovement`,
   `SelectAlphaCover`, `RefreshAlphaMovement`, `RecoverAlphaNavigation`,
   `PulseAlphaMovement` and `RequestAlphaMovementReaction`.
3. `BP_WaveDirector.InitializeAlphaEnemyCombat`: the existing role/scale path
   now also initializes the Alpha movement policy.
4. `DT_AlphaShopItems`: the ten existing `Damage_Lxx` costs.

One-time migration records are
`Tools/Alpha/add_empty_reload_and_retune_damage.py`,
`Tools/Alpha/cancel_reload_after_run.py` and
`Tools/Alpha/maintain_enemy_pursuit.py`. They add named, commented Blueprint
functions and splice the existing graphs while retaining original node IDs.
Do not rerun migrations over later teammate edits. Python and the authoring
plugin are not required at runtime.

## Validation

The follow-up's controlled reports and limitations are archived under
[`Validation/PlaytestFollowup`](Validation/PlaytestFollowup/README.md). The
65-check movement fixture, 27-check automatic reload fixture and affected
regressions all passed. Blueprint compilation reports 105 assets, zero errors
and six existing warnings in the unused legacy animation character. These
results are separate from the user's hour-long baseline session and historical
native-input runs. The development follow-up is authorized for branch
publication; remaining release acceptance gates stay explicit.

# Run attributes and confirmed-kill settlement

## Ownership and interfaces

The player remains Michael's `BP_ShooterCharacter` and `_Weapons` Map. Guns remain
his `BP_WeaponMaster` component children. Currency remains Matthew's
`BP_PlayerState`, using its existing `AddCurrency` function and change event.
All original player and director graph nodes are retained. The new
`BP_AlphaGameMode` inherits the existing Shooter game mode and selects the Group C
PlayerState; the formal menu/map/controller integration is implemented.

## Attribute functions

`InitializeAlphaRun` establishes 500 health and zero upgrade levels. Movement
captures the source walking speed once per pawn. `RecalculateAlphaAttributes`
computes maximum health, movement and weapon multipliers from bases and levels;
it does not add the same bonus twice or implicitly heal the player.
`ApplyAlphaWeaponStats` iterates the existing component inventory. A successful
`GrantComponentWeapon` invokes it so a newly bought gun inherits current growth.

The nine named level variables are DamageLevel, HealthLevel, SpeedLevel,
FireRateLevel, ReloadLevel, HealLevel, BounceLevel, PierceLevel and VitalityLevel. Bounce and Pierce feed the implemented [damage chain](DAMAGE_AND_TARGETING.md). Prices, caps
and purchase transactions use the [preserved shop flow](SHOP.md). Editing levels
in a fixture remains separate from purchasing them through the wallet and UI.

Walking speed uses the source base with +5% per speed level. Shift selects a
first-pass sprint multiplier of 1.5 over that result. Damage/rate/reload use
+12%/+10%/+15% per level, with the already-implemented weapon cadence and reload
duration divided by their speed multipliers. Maximum health is 500 + 100 per
health level. Health-purchase healing must be applied by the transaction once;
recalculation itself only clamps to maximum health.

`RecalculateAlphaVitality` derives recoil multiplier and HP/s from VitalityLevel.
The player Tick calls `UpdateAlphaVitality` after recoil recovery: active living
runs gain 1 HP/s per level, up to maximum health. Pause freezes game time;
shopping remains an active break. This is separate from confirmed-kill healing.
`InitializeAlphaRun` clears Vitality and recoil debt. See
[the complete upgrade guide](PURSUIT_RECOIL_VITALITY.md).

## Single settlement path

The original `ReportEnemyDeath` authenticates the dead enemy, current run ID,
enemy ID, kind and active-list membership. After removing the enemy and emitting
the existing `OnEnemyDied` notification, it invokes `SettleAlphaKill`.

Settlement requires an active Alpha run, a living Alpha player, the player's
controller as killer, a valid wallet, matching run IDs, a valid kind and an
unseen positive enemy ID. It records that ID before performing all three effects:

- Basic/Fast/Tank/Sniper awards 30/35/60/45 tokens through the existing wallet.
- `SupplyCarriedWeapons` adds 10 reserve rounds to each component in `_Weapons`.
  This includes holstered guns; magazine contents and reload progress are unchanged.
- `HealFromConfirmedKill` restores 0.5% of maximum health per heal level, up to
  maximum health, and never revives a player whose health is zero.

The ledger is cleared by `ResetRun` through `ResetAlphaStages` and initialized
with the new run ID at stage one. Batch/stage transitions do not grant ammunition
or healing. New guns receive only their configured initial ammo. Reserve remains
uncapped. The source reload function settles the actual current deficit and
reserve when its timer completes.

The source player damage/death graph is retained. Alpha selects a zero-clamped
health value after subtraction so overkill cannot display negative health;
legacy maps keep the source value. The formal death UI and fresh-run retry are implemented.

## Validation and boundaries

[Kill settlement fixture](Validation/kill-settlement-checks.json) passed 24 checks,
including actual enemy deaths, currency, single/dual/holstered reserve supply,
new-gun growth without historical ammo credit, reload during a kill, healing
amount/cap, duplicate death, corpse damage, cleanup, stopped/dead player,
attribute recalculation/reset, run-ID reset/reuse and unattributed deaths.
It explicitly grants equipment and sets upgrade levels; it does not prove normal
economy, shop interaction, bounce multi-kills, complete retry or final weapon visuals.

Fixture setup must not use `StopEnemy` before damage: the original enemy correctly
rejects damage while stopped. Runtime component ammo is changed by firing/reload
functions, not `set_editor_property`, which can reconstruct editor-owned components.
Temporary editor actors are removed after PIE has fully ended; no fixture is saved
into the team level.

One-time migrations: `extend_run_attributes.py`, `harden_run_reset.py`, then
`clamp_alpha_health.py`. Runtime uses the resulting editable Blueprint assets.

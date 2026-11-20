# Damage chains and enemy targeting

Status: controlled mechanic fixtures pass. Normal-input combat balance, visual
readability and full-run acceptance remain pending.

## Preserved interfaces

The active weapon remains Michael's `BP_WeaponMaster` component. Its source
models, attachment, animation assets and inventory are unaffected by this change.
The Alpha-owned `FireFromCamera` extension now calls `ResolveProjectileHit`.
Existing enemy `ApplyDamage`, shield damage/break, hurt, death and
`ReportEnemyDeath` paths remain responsible for their original behavior.

`BP_WaveDirector.InitializeAlphaEnemyCombat` now restores Basic/Fast to the
source dodgeable melee policy. Only Tank/Sniper call `TacticalInitialize` before
stage scaling. The earlier all-role tactical initialization was an integration
defect, corrected in the [combat/UI maintenance](COMBAT_UI_CORRECTIONS.md).
Calling `ApplyAlphaEnemyScaling` again does not recreate tactical goal actors.

The source player capsule ignores the Visibility channel by default. The enemy
sight/ranged traces use that channel, so an unadapted source player was invisible
to those checks. `BP_ShooterCharacter.ConfigureAlphaTargetCollision` sets that
single response to Block during `InitializeAlphaRun`. Source class defaults and
movement collision remain unchanged for historical callers.

Tank shielded movement uses an editable immutable `AlphaBaseShieldSpeed` of 140
cm/s. The latest pursuit update applies a 0.90 factor to both Tank speed bases,
then the stage speed multiplier with its 20% maximum. The resulting shielded
base is 126 cm/s. Stage health and damage remain unchanged.

Formal Alpha now bypasses cover selection. Basic/Fast/Tank pursue; Sniper
initially approaches a reachable high point but stops for a valid attack.
Basic/Fast positive damage adds a renewable 0.25-second hit stagger; Tank and
Sniper are immune. Read [the current behavior and recoil guide](PURSUIT_RECOIL_VITALITY.md).

## Weapon Blueprint reading order

| Function | Responsibility |
| --- | --- |
| `FireFromCamera` | Perform the existing camera visibility trace and pass base weapon damage times the run damage multiplier into one chain. |
| `ResolveProjectileHit` | Reset per-shot state, read current upgrade levels, apply the initial hit and perform at most three additional hits. |
| `ApplyAlphaHit` | Apply an initial body-region multiplier or divide one shield hit budget; call the original damage callbacks. |
| `RememberChainEnemy` | Record each enemy once and ignore that visited enemy and its own shield when tracing away from it. |
| `FindNextRicochetTarget` | Select the nearest living, unvisited enemy within 600 cm whose torso trace reaches its body or its own shield. |

These are ordinary Blueprint functions under the `Alpha | Damage Chain` data
category. Per-shot arrays and intermediate budgets are visible for debugging.
The chain is synchronous, with no timers, recursive projectiles or new death
dispatcher. A shield-first initial hit cannot start ricochet. A secondary hit on
a shield stays inside the existing bounded chain.

Ricochet levels allow 1/2/3 additional targets and retain 50%/55%/60% damage per
hop. The initial head multiplier affects only the first enemy; subsequent hits
use the decaying base damage. Visibility-blocking geometry and intervening
unvisited actors prevent selecting an occluded candidate. A visited corpse
cannot receive a second hit or restart the chain.

For shield penetration fraction `p`, incoming damage `D` and remaining shield
health `S`, the allocation is:

```
shield_absorbed = min(max(S, 0), D * (1 - p))
body_damage = D - shield_absorbed
```

Fractions are 0%, 25%, 40% and 55% for levels 0 through 3. Budgets are stored
before invoking shield damage because the original callback mutates shield
health. This includes shield-break overflow in the same budget and never
applies a head multiplier to a shield hit. For example, a 100-damage hit against
20 shield health deals 20 to the shield and 80 to the body, regardless of whether
the chosen penetration fraction would otherwise leave more than 20 for the shield.

## Sniper lock limit

`CanEnterAlphaSniperLock` gates the original tracking-to-lock transition in
`BP_EnemyBase.TacticalUpdateAttack`. It counts living, active Alpha snipers
actually in `AttackState == 3`. At four, another sniper keeps tracking and retries
after 0.15 seconds through `DeferAlphaSniperLock`. The source one-second sniper
lock warning and saved shot direction remain unchanged. Recovery, death and stop
release capacity automatically because no separate reservation ledger exists.

Other roles and historical non-Lyra enemies bypass this Alpha-only quota. The
existing thin Alpha aim-line selection remains in place; the quota does not
replace or shorten the telegraph.

## Evidence and limits

- `check_damage_chain.py`: 25 controlled PIE checks cover hop limits/decay,
  initial head damage, six-meter cutoff, nearest reachable selection, blocking
  geometry, deduplication, every piercing level, shield overflow, secondary shield
  hits, no second chain, multi-kill currency/ammo/healing and repeat corpse hits.
- `check_sniper_locks.py`: 10 checks run the original range/aim/lock graph on ten
  real snipers, verify the four-lock cap and original warning, preserve aim after
  player movement, and release slots on recovery/death/stop.
- `check_stages.py` additionally verifies source tactical-role initialization,
  unchanged goal identity after rescaling, and shield movement at stages 1, 5,
  10, 20 and 30.

Damage fixtures freeze actors above the team map and explicitly configure health
and upgrade levels. Sniper fixtures freeze movement and control tracking
deadlines. These tests isolate mechanics; they do not establish normal combat
completion, player evasion, map navigation, economic balance or final weapon
appearance. Reports live in `Docs/Alpha/Validation/`.

Authoring migrations are `extend_damage_chain.py`, `limit_sniper_locks.py` and
`connect_alpha_combat.py`. They preserve source graph nodes and modify only named
integration edges or Alpha-owned functions. The first migration can resume an
incomplete unsaved authoring attempt using its local pre-migration snapshot; a
completed migration refuses to overwrite later teammate edits.

## Alpha movement follow-up

The formal Alpha now opts into two random movement intentions, pursuit and
seeking cover, through `InitializeAlphaMovement`. The original behavior tree
still executes movement and attacks. Each live idle enemy reconsiders its
intention every 3-6 seconds and immediately after arriving at cover. No valid
reachable occluded cover means pursuit. Snipers no longer hold HomePosition;
after each shot/recovery they relocate for at least 1.25 seconds.

Melee windup, locked sniper aim and recovery are bounded attack actions and
still briefly stop movement. A two-second no-progress watchdog requests a
reachable detour without teleporting. Details, the arrival-radius defect and
verification limits are in [the playtest follow-up](PLAYTEST_FOLLOWUP.md).

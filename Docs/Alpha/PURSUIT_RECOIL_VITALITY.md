# Pursuit, tested recoil and Vitality

This November 20 maintenance follows `17b58a7074825502b9cce15d593736d255384ef6`
on `alpha-version`, at Tom's request. It supersedes the random chase/cover policy
and prices in [the previous follow-up](PLAYTEST_FOLLOWUP.md). It is not a new
teammate merge, a release acceptance record or a course submission.

## Enemy behavior

- Basic, Fast and Tank pursue the player. Formal Alpha no longer selects cover.
- Sniper selects a reachable existing high-point marker after spawning and
  approaches it. A visible target within attack range can interrupt that travel:
  the sniper stops for the original tracking, lock warning, shot and recovery.
  It resumes travel when it cannot attack. After reaching the point, normal
  pursuit applies when no shot is available. The four-lock limit remains.
- A surviving positive-damage hit staggers Basic/Fast for 0.25 game seconds.
  It stops navigation, velocity and any melee windup. Further hits renew the
  deadline. Pursuit resumes after the latest deadline. Death stays authoritative.
- Tank and Sniper do not receive that hit stagger. Tank's unshielded and
  shielded speeds are 90% of the prior values, still derived from immutable
  bases and the existing stage multiplier. Base shielded speed is now 126 cm/s.
- The existing stalled-path watchdog remains, including bounded local detours.
  Intentional attacks and hit stagger do not count as a navigation stall.

`BP_EnemyBase.InitializeAlphaPursuit`, `SelectAlphaSniperHighPoint`,
`RefreshAlphaPursuit` and `ApplyAlphaHitStagger` are the reading entry points.
`BP_WaveDirector.ApplyAlphaTankMovementScale` applies the Tank adjustment.
The original behavior tree, attack graphs, Lyra model children, hit regions and
map are retained. Historical cover functions remain editable but are bypassed
by the formal Alpha policy. Both branches of `InitializeAlphaMovement` enter
that policy: Tank/Sniper already have a goal from `TacticalInitialize`, while
the melee path may create one. Missing the existing-goal branch initially left
Tank/Sniper on the older policy; the regression exposed and corrected that error.

## Recoil source and adaptation

The approved source is `FabAssetLab/Tools/GroupB/revise_recoil.py`, also retained
at `Tools/GroupB/revise_recoil.py` in this repository. Its SHA-256 is
`beaa9341dc6dc43626f7b89af5d66ecf5870729777f0814ee9adc6e444d937a0`.
The experiment uses the Group B `BP_CombatPlayer` recoil implementation.
Only its camera-debt, manual-compensation, recovery and shot-profile behavior
is adapted here; its pawn, inventory, controller and map are not imported.

| Weapon/mode | Pitch kick | Random yaw | Recovery delay | Recovery rate | Spread |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pistol, all modes | 1.20 degrees | +/-0.15 degrees | 0.18 s | 6 degrees/s | 0.20 degrees |
| Rifle, single | 0.65 degrees | +/-0.10 degrees | 0.12 s | 8 degrees/s | 0.10 degrees |
| Rifle, burst | 0.85 degrees | +/-0.16 degrees | 0.20 s | 6 degrees/s | 0.15 degrees |
| Rifle, automatic | 1.00 degree | +/-0.20 degrees | 0.35 s | 3 degrees/s | 0.20 degrees |

Automatic rifle pitch grows by 7.5% per successive shot, capped at eight extra
steps (+60%). A gap over 0.35 seconds resets the streak. A shot traces from the
pre-kick camera direction, then changes actual view rotation; subsequent shots
follow that raised view. Recovery returns only unpaid recoil debt. Opposing
mouse movement pays off debt, avoiding a second downward correction. Recoil
is independent of mouse sensitivity, which remains 0.1. Vitality scales pitch
and yaw kick, not spread, cadence or the chosen mouse sensitivity.

Read the named `AlphaRecoil...ByMode` arrays on Michael's pistol/rifle component
children, `BP_WeaponMaster.PrepareAlphaShotAim` / `NotifyAlphaShotRecoil`, then
`BP_ShooterCharacter.ApplyAlphaShotRecoil`, `UpdateAlphaRecoil` and
`ResetAlphaRecoil`. Fire/reload/presentation still use the existing component
inventory. The player Tick explicitly invokes its parent before the new update.
No model, hand attachment, reload animation, audio or muzzle asset is replaced.

## Vitality and the revised shop

`VITALITY` has five levels. Each adds 1 HP/s and subtracts 8% of the original
pitch/yaw kick: levels 1-5 use 92%, 84%, 76%, 68%, 60% recoil and 1-5 HP/s.
It does not heal immediately on purchase. Regeneration uses game time, is
clamped to maximum HP, works during active combat and shopping breaks, freezes
with pause and stops with the run or player death. It cannot revive the player.
Kill healing remains a separate effect. Retry clears both Vitality and recoil
debt. The shared player multiplier applies to both carried and future weapons.

The existing wallet and shop widgets now show the rifle plus nine upgrade
categories, backed by 52 table rows. Original debit/refund, ownership,
notifications, designer trees and row widgets remain. Vitality rows show both
before/after effects; capped rows use the existing disabled state.

Prices are rounded upward to a multiple of ten using decimal arithmetic.
`price = ceil(base * growth^owned_levels / 10) * 10`.

| Category | First price | Growth | Cap | Prices by purchased level |
| --- | ---: | ---: | ---: | --- |
| Rifle | 150 | — | 1 | 150 |
| Damage | 100 | 1.50 | 10 | 100, 150, 230, 340, 510, 760, 1140, 1710, 2570, 3850 |
| Max health | 120 | 1.50 | 6 | 120, 180, 270, 410, 610, 920 |
| Move speed | 90 | 1.50 | 6 | 90, 140, 210, 310, 460, 690 |
| Fire rate | 110 | 1.55 | 8 | 110, 180, 270, 410, 640, 990, 1530, 2370 |
| Reload speed | 70 | 1.50 | 6 | 70, 110, 160, 240, 360, 540 |
| Heal on kill | 240 | 1.55 | 4 | 240, 380, 580, 900 |
| Ricochet | 500 | 1.60 | 3 | 500, 800, 1280 |
| Shield pierce | 360 | 1.55 | 3 | 360, 560, 870 |
| Vitality | 200 | 1.55 | 5 | 200, 310, 490, 750, 1160 |

This is a first balance pass. Stage one still earns exactly enough for the
rifle; cheaper attributes provide alternatives. Max health provides an immediate
100 HP and a larger ceiling. Vitality costs more for sustained healing and
recoil control, while kill healing remains useful for rapid kills in dense
batches. Fire rate's higher starting price reflects its direct DPS benefit.
Damage's later costs fall substantially, addressing the user's prior feedback.
Enemy rewards, progression and all existing upgrade effects/caps are unchanged.
Comparative normal-budget clear times, damage taken and subjective recoil feel
still require playtesting; the price table alone does not establish balance.

## Authoring and validation

One-time, guarded editor migrations are `add_pursuit_and_hit_stagger.py`,
`fix_pursuit_initialization.py`, `integrate_tested_recoil.py` and
`add_vitality_upgrade.py` under `Tools/Alpha`. `blueprint_patches.py` supplies
small, readable graph joins and verifies existing node GUID preservation.
Existing source nodes remain; the documented execution/data edges change.
Saved Blueprint assets implement runtime behavior without Python.

`check_pursuit_vitality.py` runs the focused regressions sequentially. Results
and explicit fixture limitations are recorded in
[the evidence directory](Validation/PursuitVitality/README.md). Enemy checks
use test positions/damage and temporary quarter-speed game time to observe the
0.25-second stagger without editor callback timing hiding it. Actual production
stagger remains 0.25 seconds. Recoil/shop checks grant fixture ammo/currency;
none of these reports represents a normal-economy three-stage clear or a
human judgment of the new recoil feel.

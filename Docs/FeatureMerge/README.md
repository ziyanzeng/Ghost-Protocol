# Weapon and movement integration history

> Historical implementation record. Final startup, controls and campaign behavior are in the [current README](../../README.md). E-to-open supply, area purchases and death/retry flows described here have been superseded.

December 8 update: **`main` is now the shared development baseline**, incorporating
this branch through `ba389da`. Use `main` for subsequent integrations. The actual
November 20 Alpha demo used `test/feature-merge` at
`bc416be7c209d8310321a1392d7e17aea9edb025`; `release/alpha` preserves the earlier
`c2fc79f` baseline. See the [repository branch guide](../../README.md).

December 6 update: Matthew's [PR #5](https://github.com/ziyanzeng/Ghost-Protocol/pull/5)
adds a 250-token, one-time **DOUBLE JUMP** purchase for the current run. It is
locked at the start and reset on retry/new-run initialization. This supersedes
the November 20 baseline-ability description below. See [the PR5 review](PR5_REVIEW.md)
and [remaining design conditions](FINAL_DESIGN_GAPS_2026-12-06.zh-CN.md).

This work began as an isolated integration test of MichaelCyrwus's `Weapons_System`
commit `33fd007` (the source branch is now named `feature/weapon_system`; November 20, 2026) on the playable Alpha commit
`c2fc79f0e59570a235e51059f5c6b84527c7b0a1`.

- Preserved baseline: `release/alpha`, renamed from `alpha-version` without changing
  its commit, content, or existing `Ghost-Protocol-Alpha` checkout.
- Former integration/demo branch: `test/feature-merge`, with the separate
  `Ghost-Protocol-Feature-Merge` checkout. Its integrated work now lives on `main`;
  `release/alpha` remains unchanged.
- This is a genuine two-parent Git merge, with reviewed binary resolutions.
  Inclusion of source history does not mean every prototype path is active.

For standalone play on this Mac, double-click `Play-Feature-Merge.command`.
For editing, open `Ghost_Protocol_Game.uproject` in UE 5.8. The default map remains
`/Game/FirstPerson/Lvl_AlphaPrototype`. Press Play and Enter to start.
Gameplay requires no custom editor plugin or Python process. The Mac launcher
skips editor automation toolsets during standalone play to avoid their game-mode
Python startup errors; project/editor plugin settings are unchanged.

| Control | Behavior |
| --- | --- |
| WASD / mouse | Move / look; existing 0.1 mouse multiplier |
| Shift / Alt | Sprint / dash; two dash charges, two-second refill |
| Space | Ground jump; after buying DOUBLE JUMP, one airborne second jump; holding is not a second press |
| LMB / R | Fire / timed reload; existing automatic empty reload |
| 1 / 2 / Q | Select owned pistol / owned rifle / swap |
| B | Existing single / burst / automatic modes |
| E / held F | Existing break shop / next-stage confirmation |
| Esc / Enter after death | Existing pause / fresh run |

## What is actually merged

The new source parent `BP_FirstPersonCharacter` supplies the double-jump
functions and movement graphs. Its duplicate IA_Jump binding is consolidated;
its unfinished delayed velocity experiment is retained but bypassed because it
would discard the Y velocity component. Alpha mouse sensitivity is restored.
The legacy Shift dash binding conflicted with Alpha sprint and did not match
the on-screen Alt control: the test branch now uses Alt explicitly.

The source `Enum_WeaponClass` now names slot 1 PISTOL and slot 2 ASSAULT_RIFLE.
The component children are migrated to those slots; existing Q swapping is
symmetric and retains the same inventory, weapons, magazines and reserves.
The source skeleton, animation assets, NPC and test-player package updates
are included. Source `BP_KA47_X` / `BP_SKM_Pistol` presentation and Alpha tuning
are reconciled on the existing Alpha children, rather than wholesale replacement.

The source's four new shooter functions are imported with original node GUIDs:
`Get Current Weapon`, `Set Weapon Visibility`, `Ammo Manager`, `Ammo Reload`.
`Get Current Weapon` and `Set Weapon Visibility` operate on the shared map.
Numeric selection uses the source visibility function and the retained Alpha
attachment/presentation path. It never grants an unowned weapon.

`CurrArAmmo`, `CurrPistolAmmo` and `Current Weapon Type` are synchronized views
of the component inventory. `CurrShotgunAmmo` remains zero because the demo has
no carried shotgun. HUD and the mirrors read the same authoritative magazines.
The incoming source calls the actual asset `BP_ShooterCharacter`; no
`BP_ShooterVariant` asset was added by this commit.

## Conflict decisions and repairs

Six files conflicted: FirstPerson character, Shooter character, legacy actor
weapon base, and the three component weapon Blueprints. The movement parent
uses incoming source plus the documented patches. Shooter/component conflicts
retain Alpha as the baseline and import the new source contracts. The legacy
actor weapon base stays at Alpha; it is not the formal demo inventory.

The incoming source firing graph ends at a line trace with an explicit
"Add Damage and Effects here!!" placeholder. Its ammo manager mutates character
counters and prints debugging strings; its reload function instantly restores
16/30 rounds. Running it alongside Alpha would double-debit ammunition, bypass
finite reserves and upgrades, and duplicate input handling. These prototype
paths are not connected to formal combat. The copied helper nodes remain
reviewable, with the following explicit compatibility entries:

- `Ammo Manager` reports availability without debiting; the component's
  `TryFire` alone owns the shot, cadence, damage and ammunition debit.
- `Ammo Reload` invokes the equipped component's timed `BeginReload` and cannot
  manufacture rounds. The instant refill and debug-print nodes are bypassed.
- `SetTeamFireMode` accepts the teammate's existing Semi/Full enum and maps it
  to Alpha's single/automatic modes. The existing integer mode is retained
  because Alpha additionally supports burst. Rifle default remains automatic.

Alpha's 18/180 pistol and 40/400 rifle starting ammo, approved reload assets,
recoil/Vitality, damage traits, confirmed-kill reward path, shop, health/death,
enemy pursuit, map, stage flow and presentation are preserved. The merge does
not claim that upstream had already implemented damage or full-auto firing.

## Reproduction and review

Authoring scripts under `Tools/FeatureMerge` are one-time migrations, not game
startup scripts. `integrate_team_update.py` guards the isolated checkout and
refuses duplicate integration. Run `fix_dash_binding.py` after it, then the optional
`layout_compatibility_graphs.py` readability pass. The source
helper export is retained under `Tools/FeatureMerge/Source` with its input SHA.
The optional GroupBEditor helper adds guarded graph import and export; it has no runtime gameplay role.

Review `BP_FirstPersonCharacter` double-jump input and `AttemptDash`,
`BP_ShooterCharacter.RefreshTeamWeaponState` / `SelectTeamWeapon`, the four
source helpers, then `BP_WeaponMaster.SetTeamFireMode`. Existing Alpha shooter
and weapon node GUIDs are preserved. The two removed input nodes are the
redundant IA_Jump event and the legacy Shift Dash event; their replacements
and reasons are documented above.

Validation results are in `Validation`. Fixture tests explicitly grant weapons
or set ammo/positions; they do not certify human control feel, normal-economy
three-stage completion, ten-stage balance, or release readiness.

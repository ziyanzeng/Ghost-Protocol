# Ghost Protocol

Unreal Engine 5.8 project. Download binary assets with `git lfs pull` before opening `Ghost_Protocol_Game.uproject`.

## Current shared version

Use **`main`** for the shared game and as the base for subsequent feature branches
and integration PRs. On December 8, 2026, `main` was fast-forwarded to
`test/feature-merge` at `ba389da4cd95343eab9fe7e2a08cf792a045b1bf`; the only follow-up
changes are branch and startup documentation.

| Reference | Purpose |
| --- | --- |
| `main` | Current shared game, including the Alpha demo integration and Matthew's purchased double-jump update |
| `test/feature-merge` | Former integration/demo branch; its work through `ba389da` is included in `main` |
| `release/alpha` at `c2fc79f` | Preserved earlier Alpha baseline, originally named `alpha-version` |
| `bc416be7c209d8310321a1392d7e17aea9edb025` | Historical **November 20 Alpha demo** version, used from `test/feature-merge` |

The historical demo commit is fixed; later commits on `test/feature-merge` and
`main` include additional work. The earlier `release/alpha` baseline is a
separate snapshot. Both existing branches are retained.

## Open the current game

1. Check out `main`, run `git pull --ff-only`, then `git lfs pull`.
2. Open `Ghost_Protocol_Game.uproject` in Unreal Engine 5.8. The editor and game
   default map is `/Game/FirstPerson/Lvl_AlphaPrototype`.
3. Press Play, then Enter at the instructions screen.

On macOS, `Play-Feature-Merge.command` launches the current checkout directly;
its historical filename does not select or switch Git branches.

See [current controls and integration details](Docs/FeatureMerge/README.md).
Double jump costs **250 tokens**, lasts for the current run, and resets on retry.
The original First Person template and the Group B lab below remain available
as separate historical/testing maps.

## Validation and remaining work

This consolidation preserves the gameplay/assets from `ba389da` without merging
conflicting Blueprints or changing gameplay. December 6 validation recorded
17 passing suites / 762 runtime assertions and zero Blueprint compile errors;
normal-economy playthrough and final balance acceptance remain outstanding.
See the [PR #5 review and editor-session limitations](Docs/FeatureMerge/PR5_REVIEW.md)
and [remaining design checklist](Docs/FeatureMerge/FINAL_DESIGN_GAPS_2026-12-06.zh-CN.md).

[Alpha source provenance and maintenance notes](Docs/Alpha/README.md) retain
historical implementation details and original branch names where appropriate.

## Historical Group B combat lab

Open `/Game/GroupB/Testing/L_GroupB_CombatRing` and press Play. On macOS, `Play-Enemy-Lab.command` opens this map directly. Start with a pistol, earn tokens from kills, and press **E** within 3 m of the terminal to buy a rifle for **150**. **Q** switches weapons, **Shift** dashes, **Enter** restarts with zero tokens and a pistol.

- [Controls, Blueprint assets and cross-group interfaces](Docs/GroupB/README.md)
- [Combat, economy and restart integration](Docs/GroupB/ECONOMY_INTEGRATION.md)
- [TDD coverage, regression tests and human acceptance checklist](Docs/GroupB/TESTING.md)

Integrated on `main` through PR #1 (enemies) and PR #2 (economy). The old `/Game/GroupB/Testing/L_GroupB_AITest` remains available for isolated AI debugging.

# main Combat/Economy Validation - 2026-11-09

UE 5.8.2 / macOS. PR #1 and #2 were merged into main with merge commits; source branches were retained. See [PR_REVIEW.md](PR_REVIEW.md) for review scope and merge SHAs.

| Evidence | Results and limitations |
|---|---|
| `economy-checks.json` | 27/27: wallet, 149/150 boundaries, purchase/refund/inventory, real E/Q, distance/occlusion, four rewards, deduplication, attribution and restart; boundary tests use explicit token/damage fixtures |
| `combat-checks.json` | 40/40, about 87 seconds: both weapons kill all four types with real projectiles; input/Dash, attacks, occlusion, navigation both ways, spawning and restart |
| Ten waves (in combat report) | Seed 415, 185 deaths, 2735 rewards, matching balance/deduplication records and effective cap; accelerated timing and direct test damage, not balance evidence |
| `blueprint-compile.json` | Fresh-start compilation of 63 final Blueprints: 0 errors and 0 warnings |
| `three-wave-playthrough.json` | About 77.6 seconds, 24 real kills and 186 observed projectiles; pistol-only start, rifle purchased in wave 3 for 150 from 155 earned tokens; 270 total earned, 120 remaining, no navigation failures |
| `ui-checks.json` / `ui-purchased.png` | CUA keyboard input/screenshots: E purchase, correct owned label, Q switching, death view and Enter reset to zero; token/death fixtures were used, not a full human playthrough |
| Launcher | `Play-Enemy-Lab.command` opens standalone play; UI observations confirmed zero-token pistol start, enemy pursuit/damage, E insufficient-funds feedback and Enter restart after death |
| Project checks | Git LFS fsck, diff whitespace, Python syntax and optional editor plugin build passed |

The default-paced three-wave run does not load GroupBEditor. Built-in Python aims automatically and fires at the weapons' cadence; purchases use the controller's terminal interaction checks. There are no injected tokens, direct damage, invulnerability, teleports or shortened timings. It proves the loop runs, **not human three-wave acceptance or subjective balance**. Template 500 HP and automatic magazine refill remain; minimum HP in this automated-aim run was 500.

The initial regression fixed the terminal blocking projectiles. After the three-wave report, UI inspection found an item-name lookup error in the owned label. An explicit Name constant fixed the HUD, followed by fresh-start compilation and a real E-purchase screenshot check. The HUD fix does not change transactions, waves or damage. Only the corrected UI screenshot is archived.

## Known Environment Issues

- Tests, fresh-start play and UI checks produced no `Accessed None` or Blueprint Runtime Error.
- Editor exit triggered a native Slate/ICU teardown crash; closing the standalone window directly triggered a `FSceneViewport::Destroy` assertion. Both occur during exit. Their cause is undetermined and they are not claimed as fixed.
- Standalone play exits cleanly by opening the console with backtick, typing **`quit`** and pressing Enter. `LogExit: Exiting` and normal log closure were verified; see `standalone-exit.txt`.
- The local `/Engine/BasicShapes/Cube` references another project's missing `/Game/InfiniteMatrix/Materials/M_EnemyRed`, causing a material-reference warning on load. The shared engine installation was not modified. Graybox visuals use component materials/fallback rendering.
- The optional editor-tool build still emits existing UE API deprecation notices. Zero Blueprint compilation warnings does not mean all engine logs are warning-free.

See `environment-observations.json`. Teammates still need human three-wave, pressure/handling and balance checks on their machines, plus full upgrade/production-level regression.

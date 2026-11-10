# Combat revision validation

UE 5.8.2 on macOS; `/Game/GroupB/Testing/L_GroupB_CombatRing`. These reports validate the saved Blueprint assets and incremental authoring scripts. They supersede the earlier dual-weapon/instant-reload/staggered-wave assumptions for this demo. Engine build and compilation scope are in [compilation.json](compilation.json).

## Automated evidence

| Report | Result | What it establishes |
|---|---:|---|
| [enemies-waves.json](enemies-waves.json) | 48/48 | Tracking/locked ray, dodgeable melee and recovery, collision-free death, atomic 18/20/21/40 spawning, partial rollback/retry, blocked-spawn diagnostics, ten-wave ledger, waves 13–15 capped at 40, attack timing at 30/60/120 FPS |
| [hitzones.json](hitzones.json) | 20/20 | Actual pistol projectiles at all three regions of all four variants, damage/death guards, variant capsule geometry, Tank navigation around the central obstacle and 40-Tank pressure |
| [settings-reload.json](settings-reload.json) | 21/21 | Input-driven reload, empty/swap/death/restart boundaries, paused world/reload, actual UMG slider/reset/resume event bindings, independent X/Y input scaling and SaveGame persistence across map reload |
| [fire-modes-recoil.json](fire-modes-recoil.json) | 25/25 | Real input routes for semi/burst/auto, one-round burst, interrupted burst/mode changes, actual aim kick/spread, manual compensation, sensitivity independence and 30/60/120 FPS cadence/recovery |
| [combat.json](combat.json) | 40/40 | Real pistol/rifle damage, Q inventory route, Dash, cover, pursuit in both directions, count ledger and restart phases |
| [economy.json](economy.json) | 27/27 | Kill attribution/deduplication, 149/150 purchase boundary, duplicate rejection, grant-failure refund, distance/occlusion/death restrictions, clean restart |
| [compilation.json](compilation.json) | 70 Blueprints | Cold commandlet: 0 errors, 0 warnings, 0 failed loads |
| [navigation.json](navigation.json) | Both agents | Saved Standard and Tank navigation data and their actual configuration |

Total: **181 passing assertions**. Fixture-based tests intentionally isolate boundaries using direct damage, controlled ammunition/currency, positions and time limits. They are not a human playthrough or a performance benchmark. The 40-Tank pressure check is a short navigation/collision stress check, not proof of sustained frame-rate targets.

## Default three-wave combat loop

[three-wave-playthrough.json](three-wave-playthrough.json) uses real projectiles, default wave/reload timing, earned currency and the normal validated shop interaction. It uses automated aim; no invulnerability, direct-damage calls, fixture currency or teleports.

- Completed waves 1–3 and entered wave 4 after approximately 73.05 seconds.
- 24 unique deaths; 260 tokens earned; rifle purchased for 150 during wave 3; final balance 110.
- 141 successful shots: 74 pistol, 67 rifle; roughly 9.93 seconds spent reloading.
- No navigation-failure diagnostic; minimum player HP was 500.

The stationary automated aimer's accuracy, ammunition use and lack of received damage are **not balance or difficulty acceptance**. Human dodge success, kill ammunition, reload vulnerability and recoil-control difficulty remain playtest measurements. Current numeric settings remain the approved trial values.

## Reproduction and fixes covered

Run `Tools/GroupB/run_revision_regression.py` through the editor Python queue for isolated fresh-PIE suites. Individual scripts listed in that runner can be used for targeted checks. Reports go to `Saved/GroupB`; archive only completed reports. Compile the project asset allowlist with `-run=CompileAllBlueprints -AllowListFile=Saved/GroupB/compile-allowlist.txt` in a cold process.

Follow-up fixes caught during validation:

- Emit `OnWaveStarted` once after roster preparation and before spawning so Group C resets its run ledger before any kill can arrive, including explicit `SpawnKind` calls.
- Reject early/stale reload completion, duplicate burst presses, and firing without a valid weapon owner; cancel timers on EndPlay.
- Preserve compatibility with template AI weapon owners; apply regional multipliers only to nonexplosive localized impacts.
- Make Tank test placement respect actual capsule height; use Q for equipment tests so the inventory's current-weapon reference stays authoritative.
- Reapply dependent revision layers from legacy generators, preventing a rebuild from restoring obsolete attacks, spawning or reloads.

## Visible interaction checks

[native-interaction.json](native-interaction.json) records standalone launch, real LMB/R/Esc/W/Enter interaction, both UMG sliders and buttons operated through native keyboard navigation, and persistence across a full process exit/relaunch. X/Y were changed to 0.67/0.83, saved through the actual button, and visibly restored in a new process. Restore defaults then returned both to 0.5. Screenshots: [persisted values](settings-persisted.png), [restored defaults](settings-defaults.png).

Native mouse dragging remains **unverified**: automation clicks did not update the Unreal Mac mouse coordinates, although keyboard control and actual UMG delegate bindings worked. Physical-mouse confirmation was requested and is not recorded here. This is a test-tool limitation, not a confirmed widget defect. No human three-wave balance conclusion is claimed.

No runtime `Accessed None` was observed. This local engine installation has an existing missing `InfiniteMatrix` material reference inside Engine/BasicShapes/Cube; per-component materials render correctly, and the project Blueprint compile reports zero failed loads. The engine installation was left untouched.

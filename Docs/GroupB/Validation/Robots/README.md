# Robot integration validation — 2026-11-13

Branch: `featur/enemies`, after merge `a3778d9` of main `4eaa95d`. Platform: macOS, UE 5.8.2, Blender 5.2.1. These records describe the robot build, not the older cube dimensions.

## Automated results

**158 / 158 assertions passed**. The six-suite fresh-world runner passed 150 checks in about 128 seconds; the native ceiling/stand suite was subsequently run separately and passed eight checks. The runner now includes that seventh suite for future runs. [Summary](summary.json).

| Suite | Passed | Evidence |
| --- | ---: | --- |
| Individual robots, actual projectiles, bone queries, feedback clips, death/rewards, 40 mixed actors | 55 | [robots-checks.json](robots-checks.json) |
| Rifle bursts, flanking/pistol/knife, shield front/rear/break, sniper lock/dodge, cover, reset | 30 | [tactical-checks.json](tactical-checks.json) |
| Teammate shop/HUD and input ownership | 13 | [shop-input-checks.json](shop-input-checks.json) |
| Settings, sensitivity, reload, equipment/death boundaries | 21 | [weapons-checks.json](weapons-checks.json) |
| Fire modes, recoil, actual aim and 30/60/120 FPS timing | 25 | [recoil-checks.json](recoil-checks.json) |
| Forty Titan robots: atomic spawn, clearance, navigation and cleanup | 6 | [robot-stress-checks.json](robot-stress-checks.json) |
| Four native crouch capsules refuse standing under a ceiling and stand after removal | 8 | [robot-clearance-checks.json](robot-clearance-checks.json) |

Head multiplier fixtures shoot from above, with body/leg shots from behind, to isolate each region from raised arms and the shield. Frontal shield occlusion is independently tested. Animation continues to evaluate during damage checks; fire/hurt feedback must keep the head query at a plausible height. Temporary fixtures and ceilings are not saved into maps.

[Asset audit](robot-asset-audit.json): **83 Blueprint classes compiled, zero errors**. Each robot has an independent 180 cm reference mesh, skeleton/IK assets, 14 animation sequences, three LODs and three attachment sockets. Blender reports show 89 bones, zero unweighted vertices and at most four influences. Standing animation poses need not have the same apparent height as the unposed reference mesh.

Both the teammate map and the retained ring regression map have rebuilt Standard 34/180 cm and Tank 44/180 cm navigation. The final regression log has no `Accessed None`, Blueprint compile error or missing skeletal-material usage flag. A pre-existing Engine Cube dependency on absent `InfiniteMatrix/M_EnemyRed` remains an environment warning; it is outside this change.

## Runtime and visual evidence

The standalone `-game` launch used the saved assets without GroupBEditor. Native keyboard/screenshot checks verified four enemies, the teammate HUD, I toggling vulnerability, Enter restoring the initial state and X/Y sensitivity 0.1. [Standalone record](standalone-check.json). It was left paused in Settings; Esc resumes.

These are actual PIE screenshots of one robot at a time:

| Cap | Crimson |
| --- | --- |
| ![Cap](Game_Cap.png) | ![Crimson](Game_Crimson.png) |
| Titan | Vision |
| ![Titan](Game_Titan.png) | ![Vision](Game_Vision.png) |

Observed prototype presentation: textured bodies, rifle/pistol alignment, shield pose, common height and distinct silhouettes. The shield and knife still use simple project geometry. Crouch, cover, shield and knife additions are locally authored supplemental poses/clips; they are not a complete motion-capture library. Extreme shoulder/finger poses, exact support-hand contact and foot planting can still benefit from art iteration. This is not a claim of COD-level animation polish or human gameplay/balance approval.

## Performance sample

In the renderer-enabled offscreen Mac editor, over approximately eight seconds:

- 40 mixed robots: mean frame **17.77 ms**, maximum **31.10 ms**, 451 samples.
- 40 Titans: mean frame **16.79 ms**, maximum **44.45 ms**, 478 samples. The synchronous 40-actor spawn call took **36.30 ms**.

These include editor overhead and local hardware conditions. They are not packaged-build frame-rate guarantees or a shipping performance acceptance result. Bone evaluation stays enabled offscreen so body queries remain correct.

## Reproduction

Follow [RobotEnemies.md](../../RobotEnemies.md). Run `run_robot_regression.py` from the optional authoring/editor session for all current suites; run `audit_robot_assets.py` with PIE stopped for compilation/import checks. Normal play only requires LFS assets and UE 5.8. Playing does not require Blender, Python, Mixamo or GroupBEditor.

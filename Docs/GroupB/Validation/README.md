# Validation Record - 2026-11-05

Environment: macOS / Apple Silicon, Unreal Engine 5.8.2, team UE 5.8 project.

- [Real PIE regression](runtime-checks.json): **30/30 passed**. Covers wall navigation, gate switching, complete blockage, melee/Shooter occlusion, damage cooldown, death deduplication, failed spawning, cap saturation, weights/seeds, reset and attacks stopping on player death.
- Fixed-seed ten waves: **5, 8, 11, 14, 17, 20, 23, 26, 29, 32** enemies, **185** total and **185** death notifications. Automated kills and shortened intervals support count regression.
- [Blueprint Functional Test](functional-test.json): **Succeeded**, with **1** event received through an actual subscription and valid Run/Enemy/Kind payload. Repeated lethal damage, duplicate reports and stale-run notifications caused no extra events.
- Tests loaded saved assets in a fresh editor session without `GroupBEditor`. Standalone `-game` startup was also verified.
- Python tool syntax, launcher syntax and `git diff --check` passed. The editor generation plugin compiled successfully; final gameplay assets have no custom runtime module dependency.

After the last logic regression, screenshot camera/spawn rotations and dynamic map lighting were corrected. Enemy/wave logic did not change. Standalone display and final screenshots were used for visual inspection.

Automation did not complete normal-difficulty human three-wave play, Windows validation or production A/C/D system integration. See the [pending human/cross-group checklist](../TESTING.md).

The image below is actual PIE. These four enemies were temporarily stopped for visual inspection; normal startup uses their behavior tree to pursue and attack. Left to right: Shooter, Tank, Fast, Basic.

![Graybox enemies and test HUD](lab-preview.png)

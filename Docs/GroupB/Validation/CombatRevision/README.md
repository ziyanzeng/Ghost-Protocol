# Combat revision validation

## Enemy attacks and full-wave spawning

`enemies-waves.json`: 17 actual PIE checks passed. Includes melee windup/miss/recovery, moving shooter telegraph, immutable lock and dodge, corpse collision/death deduplication, 18/20/21/40-enemy atomic batches, failed preflight preservation/recovery, unexpected destruction and StopRun cancellation.

The measured synchronous spawn call for 40 basic enemies was about 13 ms in the first profiling run; the JSON records the latest run. This is not a frame-time or human balance acceptance result. Graybox head/torso/legs, Tank navigation, settings and gun handling are validated separately as subsequent batches land.

## Hit zones and size-aware navigation

`hitzones.json`: 19 actual PIE checks passed. Twelve tests fire real pistol projectiles at each region of all four variants (50/25/15 damage), alongside capsule/query-channel checks, Tank pursuit around the central obstacle and a forty-Tank atomic spawn pressure check. `navigation.json` records the two baked navigation datasets (34/176 cm and 68/352 cm radius/height). Blueprint hit handling retains one health mutation and the original projectile first-hit guard.

# Combat revision validation

## Enemy attacks and full-wave spawning

`enemies-waves.json`: 17 actual PIE checks passed. Includes melee windup/miss/recovery, moving shooter telegraph, immutable lock and dodge, corpse collision/death deduplication, 18/20/21/40-enemy atomic batches, failed preflight preservation/recovery, unexpected destruction and StopRun cancellation.

The measured synchronous spawn call for 40 basic enemies was about 13 ms in the first profiling run; the JSON records the latest run. This is not a frame-time or human balance acceptance result. Graybox head/torso/legs, Tank navigation, settings and gun handling are validated separately as subsequent batches land.

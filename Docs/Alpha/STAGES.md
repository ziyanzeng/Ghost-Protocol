# Stages and batches

## Existing implementation retained

`BP_WaveDirector` remains the lifecycle authority. `StartRun`, `StopRun`,
`ResetRun`, `StartNextWave`, `Pulse`, `SpawnKind` and the single authenticated
`ReportEnemyDeath` interface retain their names. All original graph nodes remain.
`AlphaStages` selects new functions in the Alpha child; it defaults to false in
the original parent. Historical test maps retain their original lifecycle.

The existing `TrySpawn` reserves a complete batch using the source navigation,
clearance and overlap checks, then commits the batch atomically. Failure rolls
back the partially spawned batch. The Alpha extension supplies its `WaveKinds`
roster and reuses this implementation. `MaxAlive` and `MaxWaveEnemies` are 40.

## Blueprint reading order

| Function | Responsibility |
| --- | --- |
| `ResetAlphaStages` | Clear batch counters, shop state and timers on reset |
| `StartAlphaStage` | Increment `WaveIndex` once, emit the original stage-start event, initialize batch one |
| `BuildAlphaRoster` | Query a stage/batch composition without modifying live stage state |
| `PrepareAlphaBatch` | Supply the exact roster to original batch preparation |
| `PulseAlphaStage` | Advance preparation, combat, batch warning or stage break |
| `ClearAlphaBatch` | Emit a batch event; emit original stage-clear only after the final batch |
| `RequestNextStage` | Accept confirmed progression during a live, closed-shop stage break |
| `ApplyAlphaEnemyScaling` | Recompute spawned enemy values from bases and stage |

Phases remain 0 stopped, 1 combat, 2 stage break, 3 source batch preparation;
4 adds the six-second batch warning. Batch transitions do not call `ResetRun` or
emit stage-start/clear events. They do not touch the player's equipment, health,
ammunition or wallet. Whole-stage breaks now wait indefinitely for a 1.2-second
F hold. `AlphaRequireReadyConfirmation` prevents the old 30-second countdown
path from advancing the stage. `AlphaShopOpen` also rejects progression while
shopping. E opens the shop anywhere in this phase, never between batches.

## Configuration

Stages 1..7 contain 5, 8, 11, 18, 24, 32 and 40 enemies. Stages 8..11 have two
40-enemy batches; stage 12 onward has three. The four role-count arrays hold
11 rows: seven early stages, then Assault, Armored, Sniper and Balanced at 40.
These rows use largest-remainder integer allocation from the approved ratios.
Equal remainders resolve in Basic/Fast/Tank/Sniper order. `rules.py` records the
approved arithmetic and builds these configuration defaults; it is not required
at runtime. Altering balance means editing the documented configuration and
reviewing the resulting Blueprint defaults, not adding opaque runtime scripts.

Odd batches use the stage theme. Even batches use Balanced, except a Balanced
stage uses Assault. The first three rosters are fixed at 5/0/0/0, 6/2/0/0 and
7/2/1/1 in Basic/Fast/Tank/Sniper order.

Health uses integer basis points and half-up rounding:
`(BaseHealth * (10000 + 1000*d + 50*d*d + 1600*max(Stage-10,0)) + 5000) / 10000`,
where integer division is used and `d=min(Stage-1,9)`. Damage grows by 4% of base
per additional stage. Movement grows by 1% per stage, capped at 20%. Values are
recomputed after source initialization, not repeatedly multiplied.
`ApplyAlphaShieldHealth` applies the stage-scaled 150-point shield when the
original Tank deploy function creates it. The original shield actor remains.

## Evidence and remaining work

[Stage checks](Validation/stage-checks.json) passed 275 assertions: stage/batch
rosters through stage 30, preview isolation, real spawned health/damage/speed,
actual Tank shield health, single stage-start/clear semantics, warning boundaries,
player-controlled breaks, closed-shop confirmation and cleanup without death rewards.
The additional checks cover corrected melee/Tank/Sniper role initialization, unchanged
tactical goal identity after rescaling, and scaled shield movement.
[Preservation check](Validation/stage-preservation-check.json) confirms that all
original enemy and director graph nodes inspected before these migrations remain.

The state-machine fixture explicitly simulates clearing and elapsed time. It is
not a 40+40 or 40+40+40 combat/navigation acceptance run. Normal gameplay,
map navigation coverage and continuous ten-stage playtesting remain pending.
Shop transaction/widget checks and the sniper-lock limit have separate evidence
in [shop integration](SHOP.md) and [damage/targeting](DAMAGE_AND_TARGETING.md).
No test bypass belongs in the formal player flow.

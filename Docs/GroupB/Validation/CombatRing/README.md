# Combat Ring validation — 2026-11-07

UE 5.8.2 / macOS, `featur/enemies`, integrating main `531fc9e`.

| Evidence | Result |
|---|---|
| `runtime-checks.json` | 38/38 real PIE checks passed, about 87 seconds |
| `functional-test.json` | Native Blueprint Functional Test passed; one received death event, valid payload |
| `blueprint-compile.json` | 36 relevant Blueprints, zero errors and warnings |
| `three-wave-playthrough.json` | Three waves at default timings, 24 kills using 315 real rifle projectiles; about 75 seconds, no navigation failures |
| `gameplay.png` | Captured at the start of wave 4, after those three waves |

The three-wave test uses automated aim and firing with the original rifle, normal 500 HP, default spawn/difficulty/break settings, no invulnerability and no direct ApplyDamage calls. It runs in a fresh editor process **without GroupBEditor**. It proves the saved Blueprint combat loop; it does not assess human aim, movement, pressure or fun. Minimum HP was 500 with automated aim, which is not a human difficulty recommendation.

The separate ten-wave test accelerates spawning/rest and directly applies lethal damage to validate exactly 185 spawns/death notifications and the concurrency cap. The eight weapon/variant combinations are independently tested using real projectiles.

A fresh standalone `-game` process without authoring/Python plugins was also opened through the UI. Shooting, Q weapon switching, damage, death stopping the run, and Enter restart were exercised. No Blueprint runtime errors or Accessed None were found in the standalone log. Normal three-wave **human** play and subjective balance remain unchecked; the UI smoke test is not claimed as a three-wave human playthrough.

No gate checks ran. No temporary functional-test actor was saved into the demonstration map. Old lab evidence remains in the parent directory and is not relabeled as this integration's results.

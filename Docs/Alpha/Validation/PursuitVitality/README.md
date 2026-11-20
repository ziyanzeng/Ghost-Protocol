# Pursuit, recoil and Vitality evidence

Baseline `17b58a7074825502b9cce15d593736d255384ef6`; November 20 follow-up.
These reports validate saved runtime Blueprints with controlled PIE fixtures.
They do not certify subjective recoil feel, normal-budget balance or a new
normal-input three-stage clear. No fixture actor, grant or test damage is saved
into the formal map. The user's earlier hour of play predates these changes.

| Report | Result | Boundary |
| --- | --- | --- |
| `pursuit-stagger-checks.json` | 63 passed; 40 actors and 640 observations | Formal map; explicit positions, health upgrades and damage. Quarter-speed game time temporarily exposes the 0.25-second stagger to editor callbacks. Production timing is unchanged. |
| `recoil-vitality-checks.json` | 32 passed | Explicit ammo/funds and controlled airborne view; real component shots, held trigger, camera kick/recovery, manual counter-steering, purchases, game-time regeneration, pause/death/reset guards. |
| `shop-transaction-checks.json` | 84 passed | All nine upgrade categories, exact prices, caps, inheritance, invalid requests, refund, reset; granted funds. |
| `shop-widget-checks.json` | 8 passed | Ten existing category widgets, Vitality text, notifications and reopen/debit; no mouse input claim. |
| `stage-checks.json` | 275 passed | Curves, rosters, source role initialization, new Tank speeds and lifecycle. |
| `automatic-reload-checks.json` | 27 passed | Actual component reload timers and injected fire with explicit ammo. |
| `combat-input-feedback-checks.json` | 50 passed | Melee roles, 0.1 sensitivity, retained FX/audio and partial-reload interruption. |
| `sniper-lock-checks.json` | 10 passed | Four-lock admission and defer logic. |
| `damage-chain-checks.json` | 25 passed | Shield damage conservation, ricochet obstruction and duplicate-hit exclusion. |
| `alpha-flow-checks.json` | 35 passed | Formal start/pause/shop/held-F/death/retry using injected keys and explicit fixture damage. |
| `team-navigation-checks.json` | 45 passed | Both agent sizes, valid map paths, 40+40 and 40+40+40; controlled clearing. |
| `blueprint-compilation.json` | 105 assets; 0 errors | Six known unused AnimStarterPack input warnings; compilation only. |
| `english-asset-check.json` / `english-source-check.json` | Passed | Authored labels, widgets, documentation and script names; targeted language guard. |
| `vitality-shop-preview.json` and PNG captures | Formal shop before/after purchase | Fixture kills, added currency, injected Enter/E, programmatic scrolling and direct wallet purchase. |

The sequence report records the initial 31 recoil/Vitality assertions. A later
focused rerun added explicit pause coverage and passed 32; the archived focused
report and `evidence-index.json` reflect that final check. Runtime assets were
unchanged between these tests.

The four authoring reports record original node retention, the source recoil
hash, preserved row identities and compiler results. The initialization repair
joins the previously missed existing-goal branch for Tank/Sniper. Initial
failed fixture attempts are described in the design guide; passing reports
are from the corrected saved assets.

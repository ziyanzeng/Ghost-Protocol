# Playtest follow-up evidence

Baseline published before implementation:
`c2757fbdbc5b0b061d60e84d311f49920f77eefa` on `origin/alpha-version`.
Tom's approximately one-hour baseline play report is recorded separately in
[the follow-up guide](../../PLAYTEST_FOLLOWUP.md). No stage-clear count is
inferred from that report.

| Report | Result | What was exercised |
| --- | ---: | --- |
| `enemy-pursuit-checks.json` | 65 passed | Formal-map arrival-gap reproduction, recovery, both agent sizes, all four roles, reachable cover, stopped guards, actual 40-enemy movement |
| `automatic-reload-checks.json` | 27 passed | Both guns' last-shot reload, empty interruption rejection, partial cancel, reserve supply, automatic trigger continuation, holster/equip, shop and death |
| `damage-price-checks.json` | 8 categories passed | Damage reduced; all other generated prices unchanged |
| `combat-input-feedback-checks.json` | 50 passed | Melee attacks, 0.1 input, accepted shot effects, audio phases and reload interruption |
| `shop-transaction-checks.json` | 77 passed | Actual wallet debit/delivery/refund, revised prices, caps and ownership |
| `shop-widget-checks.json` | 7 passed | Preserved widget rows, next price and wallet notifications |
| `sniper-lock-checks.json` | 10 passed | Four locks, deferred admission, fixed shot direction and release |
| `damage-chain-checks.json` | 25 passed | Ricochet obstruction/deduplication and shield damage conservation |
| `alpha-flow-checks.json` | 35 passed | Start, HUD, pause, anywhere shop, held F, marked kills, purchase and retry |
| `team-navigation-checks.json` | 45 passed | Baked Standard/Tank paths and atomic 40+40 / 40+40+40 batches |
| `blueprint-compilation.json` | 105 assets, 0 errors | Six existing warnings remain only in unused `AnimStarterPack/Ue4ASP_Character` |
| `english-asset-check.json` | Passed | Authored Blueprint/widget English audit |

The mixed movement fixture sampled 40 live enemies 32 times at approximately
half-second intervals, recording 1,280 actor observations. Each enemy traveled
at least 1,921.9 cm during this segment; the largest sampled non-attack idle
streak was 0.5 seconds. Both movement intentions appeared. This short fixture
does not prove an hour-long absence of every possible navigation stall.
The sample timing is game-time based and includes normal frame granularity.

The arrival-boundary reproduction stops the test brain and issues the same
source MoveTo parameters directly, removing momentum overshoot as a variable.
At approximately 148.12 cm separation, the old arrival rule accepted the goal
while melee reach remained 75 cm beyond approximately 68 cm combined capsule
radii. Re-enabling the corrected behavior-tree policy closed to approximately
106.26 cm and began an attack. A separate zero-speed obstruction was held long
enough for the two-second no-progress guard, then removed; actual movement
resumed. No production teleport or collision bypass was introduced.

The first automatic-reload run exposed an existing death cleanup omission:
the reload timer could outlive presentation cleanup. The final 27-check report
includes the fix. Earlier movement-fixture setup was adjusted to use six legal
health-upgrade applications because the source maximum-HP property is not
instance-editable, and to stop velocity when injecting a zero-speed stall.
These are test setup changes, not production tuning or hidden invulnerability.

The isolated attack fixture disables the new continuous movement policy only
on its deliberately airborne, brain-stopped actors. Otherwise the production
watchdog would correctly restore walking and invalidate those fixed placements.
The formal-map movement fixture independently exercises the enabled policy.

`playtest-followup-sequence.json` records the successful sequential rerun of
the ten affected existing/new mechanics, flow and audit scripts. The 65-check
movement fixture and eight-category Decimal price check are separate runs.
Authoring reports retain compilation and original-node-preservation evidence.

All fixtures declare their grants, placements, injected input or forced damage.
None is normal-economy physical-input gameplay. Subjective audio loudness,
continuous ten-stage balance, and specified first-three-stage acceptance are
not newly certified by these reports.

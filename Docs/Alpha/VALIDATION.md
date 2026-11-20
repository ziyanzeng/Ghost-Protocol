# Alpha validation register

This register describes what each retained report proves. It does not combine
fixture checks into a claim of human playability. Counts refer to assertions,
not independent play sessions. The report files retain their own fixture limits.

The November 20 [playtest follow-up](PLAYTEST_FOLLOWUP.md) follows the user's
approximately one-hour review of published `c2757fb`. That report is separate
from the controlled evidence below and does not assert unspecified stage clears.

## Current pursuit, recoil and Vitality revision

[Current evidence](Validation/PursuitVitality/README.md) supersedes the prior
cover-policy and price checks. It contains 63 pursuit/stagger checks with 640
movement samples, 32 actual-view recoil/Vitality checks, 84 wallet checks and
eight widget checks. Affected stage, automatic-reload, combat/input, lock,
damage-chain, lifecycle and multi-batch navigation regressions also pass.
Compilation covers 105 Blueprints with zero errors and six known legacy input
warnings. Historical results below remain evidence for their named revisions.

| Area | Result | Evidence | Boundary |
| --- | --- | --- | --- |
| Automatic empty reload and run-end cancellation | 27 passed | [Automatic reload](Validation/PlaytestFollowup/automatic-reload-checks.json) | Explicit ammo/inventory setup; actual fire/reload timers, no physical-input claim |
| Pursuit, cover and stall recovery | 65 passed | [Movement fixture](Validation/PlaytestFollowup/enemy-pursuit-checks.json) | Formal map, controlled positions/health/stall; 40 live enemies and 1,280 movement samples, not an hour-long soak |
| Component weapons and LMB/R/Q/B routes | 18 passed | [Component checks](Validation/component-weapon-checks.json) | Explicit fixture grants; no final visual acceptance |
| Stage rosters, curves and lifecycle | 275 passed after corrections | [Stage checks](Validation/stage-checks.json) | Includes melee role selection and no automatic stage start; not normal combat |
| Actual map paths and large batches | 45 passed | [Navigation checks](Validation/team-navigation-checks.json) | Both agent sizes and 40+40 / 40+40+40; enemies frozen after spawning, explicit test damage |
| Wallet, caps, prices, delivery and refunds | 77 passed | [Transactions](Validation/shop-transaction-checks.json) | Isolated transaction fixture; not mouse shopping |
| Source shop category rows | 7 passed | [Widget checks](Validation/shop-widget-checks.json) | Widget state and bindings; not pointer acceptance |
| Kill currency, reserve supply and healing | 24 passed | [Settlement](Validation/kill-settlement-checks.json) | Explicit valid/invalid death events |
| Ricochet, obstruction and shield conservation | 25 passed | [Damage chain](Validation/damage-chain-checks.json) | Controlled geometry and hit scenarios |
| Four concurrent sniper locks | 10 passed | [Sniper locks](Validation/sniper-lock-checks.json) | Admission/defer behavior; not human dodge difficulty |
| Start, pause, shop ownership, death and retry | 35 passed after corrections | [Formal flow](Validation/alpha-flow-checks.json) | Includes ported HUD, anywhere shopping, held-F confirmation and pause cancellation; marked test damage and direct wallet purchase |
| Melee roles, 0.1 mouse input, feedback and reload interruption | 50 passed | [Correction checks](Validation/Corrections/combat-input-feedback-checks.json) | Isolated placements, injected input, explicit grants/ammo; no subjective sound or normal-play claim |
| Authored English content | Passed after corrections | [Source](Validation/Corrections/english-source-check.json), [assets](Validation/Corrections/english-asset-check.json) | 108 assets / 104 widgets; custom authored text, not a proof of all possible localization paths |
| Blueprint compilation | 105 assets, 0 errors after corrections | [Compiler report](Validation/Corrections/blueprint-compilation.json) | Six legacy input warnings in unused `AnimStarterPack/Ue4ASP_Character`; no compiler warnings on the formal Alpha modules |
| Source node and designer preservation | Passed | [Flow authoring](Validation/flow-authoring.json), [UI authoring](Validation/ui-readability-authoring.json) | Original node IDs and designer definitions retained; guarded execution edges and new functions are documented changes |
| Native-input weapons, earned purchases and retry | Observed in normal-economy runs | [November 20 review](NATIVE_PLAYTHROUGH.md) | Pause-assisted native macOS input; no grants or forced kills; observed poses and actions only |
| First three stages cleared | New corrected-build run pending | [Earlier attempts and raw events](NATIVE_PLAYTHROUGH.md) | Earlier runs used the incorrect ranged Basic/Fast policy; development checkpoint publication was later explicitly authorized |

The transaction, settlement, damage-chain and sniper-lock checks were rerun
after adding the formal controller. Isolated tests use a clearly named mechanics
test game mode so the start coordinator cannot reset their explicit setup.

## Visible review

Native screen inspection showed English instructions, controls, HP, ammunition,
tokens, stage/batch counts, supply preview, wrapped upgrade descriptions and the
death summary. The four Alpha roles use the Lyra model and requested colors.
The source shop's Designer hierarchy remains intact; Alpha layout adjustments
are applied at runtime only.

An earlier game window accepted Enter and Esc, but Computer Use pointer events
did not update Unreal's polled mouse coordinates. The November 20 review used
explicitly authorized native macOS cursor and AppKit events. Aiming, shooting,
shop scrolling and purchases then worked. The earlier input limitation is not
evidence of a shop-only defect. See [the exact input method](NATIVE_PLAYTHROUGH.md).

The original hand-alignment investigation was superseded by Tom's explicit
request to import the local Epic Library/Fab test project's paired reload
presentation. [INT-007](RELOAD_PRESENTATION.md) now selects the matching hand,
weapon and animation configurations on the source components. Both reloads and
pistol return to idle were reviewed with native input in an explicit-loadout
fixture. Subsequent normal-economy combat showed both guns, reloads and Q
switching; earned purchases and death/retry were also observed. The required
three-stage clear did not pass. These observations do not close the release gate.

The [byte-preservation check](Validation/source-presentation-check.json) compares
the original eight protected level/mesh/pose/rig assets directly with the weapon source
commit's Git LFS hashes. The shared skeleton is explicitly excluded: Lyra
integration adds compatible-skeleton metadata, as documented in
[the enemy guide](LYRA_ENEMIES.md). The check verifies the listed assets'
preservation, not visual correctness or the modified skeleton's socket metadata.

A clean game launch without a map argument selected `Lvl_AlphaPrototype` and
`BP_AlphaGameMode`. Native Enter and Esc showed stage 1, five enemies, 500/500 HP,
zero tokens and pistol 18/180 ammunition. See the [launch record](Validation/default-game-launch.json),
[instructions screenshot](Validation/Screenshots/default-launch.png) and
[paused initial-state screenshot](Validation/Screenshots/default-pause.png).
The game ran without the optional GroupBEditor authoring helper.

## Remaining acceptance work

- Clear stage 3 after stages 1-2 through ordinary input and earned currency.
  Both recorded attempts died in stage 3. Purchases, upgrades and death/retry
  were observed; retain the failed runs when repeating this gate.
- Extend the observed weapon poses/actions to continuous player review and
  broader interruption/movement cases. Native runs used Esc between tool calls.
- A pointer click on Close remains unverified; scrolling and Buy clicks passed,
  and E closed the shop during the recorded gameplay.
- Complete at least ten consecutive stages without test damage, invulnerability,
  direct currency changes, teleportation or shortened timers.
- Compare equal-budget damage, sustain, crowd-clear and shield-pierce purchases.
  Record stage/batch composition, purchase costs, clear time, damage taken and
  each weapon's starting/ending loaded and reserve ammunition. Keep failed runs.
- Exercise the explicitly labeled late-stage fixture separately from normal
  gameplay; never present its forced clears as a playthrough.
- Recheck clean-launch defaults and shared-machine/LFS setup at the fixed release
  commit; record the remote SHA only after publication.

## Known environment messages

This workstation reports a missing material dependency from its installed
`/Engine/BasicShapes/Cube` and a missing template material on `BP_WobbleTarget`.
Neither is repaired by editing the installed engine. Keep these environment
messages separate from gameplay checks; verify the final project on another
team member's installation before distribution. Historical test-map warnings
must not be silently relabeled as formal Alpha failures or successes.

## Reload import checkpoint

See [the reload presentation guide](RELOAD_PRESENTATION.md) for 26 focused
checks, native mouse-click/R/Q review, and 12 protected-file hashes. The
confirmed-kill settlement regression passed all 24 checks after integration.
The final configuration also passed 27 formal-flow checks and compiled all
104 Blueprint assets without errors. Its English asset audit inspected 107
assets and 80 widget instances without authored-text violations.
The resumed first-three-stage playthrough did not pass on November 20.
Publication remains withheld under the user's acceptance condition; fixture
results do not replace the failed normal-economy gate.

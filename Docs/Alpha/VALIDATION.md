# Alpha validation register

This register describes what each retained report proves. It does not combine
fixture checks into a claim of human playability. Counts refer to assertions,
not independent play sessions. The report files retain their own fixture limits.

| Area | Result | Evidence | Boundary |
| --- | --- | --- | --- |
| Component weapons and LMB/R/Q/B routes | 18 passed | [Component checks](Validation/component-weapon-checks.json) | Explicit fixture grants; no final visual acceptance |
| Stage rosters, curves and lifecycle | 272 passed | [Stage checks](Validation/stage-checks.json) | Queried/simulated state plus actual scaling; not normal combat |
| Actual map paths and large batches | 45 passed | [Navigation checks](Validation/team-navigation-checks.json) | Both agent sizes and 40+40 / 40+40+40; enemies frozen after spawning, explicit test damage |
| Wallet, caps, prices, delivery and refunds | 77 passed | [Transactions](Validation/shop-transaction-checks.json) | Isolated transaction fixture; not mouse shopping |
| Source shop category rows | 7 passed | [Widget checks](Validation/shop-widget-checks.json) | Widget state and bindings; not pointer acceptance |
| Kill currency, reserve supply and healing | 24 passed | [Settlement](Validation/kill-settlement-checks.json) | Explicit valid/invalid death events |
| Ricochet, obstruction and shield conservation | 25 passed | [Damage chain](Validation/damage-chain-checks.json) | Controlled geometry and hit scenarios |
| Four concurrent sniper locks | 10 passed | [Sniper locks](Validation/sniper-lock-checks.json) | Admission/defer behavior; not human dodge difficulty |
| Start, pause, shop ownership, death and retry | 27 passed after reload import | [Formal flow](Validation/Reload/alpha-flow-checks.json) | Input events through the formal controller; stage cleared with marked test damage and purchase called through the wallet |
| Authored English content | Passed after reload import | [Source](Validation/Reload/english-source-check.json), [assets](Validation/Reload/english-asset-check.json) | CJK guard and inspected custom Blueprint/widget/table text; not a proof of all possible localization paths |
| Blueprint compilation | 104 assets, 0 errors after reload import | [Compiler report](Validation/Reload/blueprint-compilation.json) | Six legacy input warnings in unused `AnimStarterPack/Ue4ASP_Character`; no compiler warnings on the formal Alpha modules |
| Source node and designer preservation | Passed | [Flow authoring](Validation/flow-authoring.json), [UI authoring](Validation/ui-readability-authoring.json) | Original node IDs and designer definitions retained; guarded execution edges and new functions are documented changes |

The transaction, settlement, damage-chain and sniper-lock checks were rerun
after adding the formal controller. Isolated tests use a clearly named mechanics
test game mode so the start coordinator cannot reset their explicit setup.

## Visible review

Native screen inspection showed English instructions, controls, HP, ammunition,
tokens, stage/batch counts, supply preview, wrapped upgrade descriptions and the
death summary. The four Alpha roles use the Lyra model and requested colors.
The source shop's Designer hierarchy remains intact; Alpha layout adjustments
are applied at runtime only.

A separate game window accepted Enter to start and Esc to pause. Automated
pointer events did not change look direction or activate the shop, and also
failed to activate the editor's own Stop button. This session therefore cannot
certify mouse input. It is not evidence of a shop-only defect. A focused source
Close button accepted native Space input.

The original hand-alignment investigation was superseded by Tom's explicit
request to import the local Epic Library/Fab test project's paired reload
presentation. [INT-005](RELOAD_PRESENTATION.md) now selects the matching hand,
weapon and animation configurations on the source components. Both reloads and
pistol return to idle were reviewed with native input in an explicit-loadout
fixture. Full combat, mouse aiming and normal-economy acceptance remain pending.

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

- Play stages 1-3 through ordinary input, real shot damage and earned currency.
  Buy the rifle and an upgrade, then demonstrate death and retry.
- Extend the focused imported-presentation review to ordinary combat with both
  weapons, including equip, movement, fire, reload and switching.
- Validate pointer-driven scrolling, purchasing and closing in a game window.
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
The earlier first-three-stage playthrough and publication work was paused at
the user's request; fixture results do not replace it.

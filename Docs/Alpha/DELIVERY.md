# Alpha course handoff

> Historical implementation record. Final startup, controls and campaign behavior are in the [current README](../../README.md). E-to-open supply, area purchases and death/retry flows described here have been superseded.

**Status: preparation draft. Gameplay acceptance, publication and submission are
not complete.** This document is an evidence map, not a grading prediction or
submission receipt.

The [November 20 native-input review](NATIVE_PLAYTHROUGH.md) cleared stages 1-2
in two attempts, demonstrated earned rifle/upgrades and death/retry, and died
in stage 3 both times. Publication is withheld. The runs used ordinary Esc
pauses between tool operations and are not continuous playability certification.

The [Canvas Alpha Prototype assignment](https://canvas.illinois.edu/courses/70592/assignments/1645216)
allocates 10 points to playability, 10 to the original High-priority features and
5 to the meeting/documentation requirement. The recorded deadline is November
20, 2026 at 11:59 PM America/Chicago. The assignment calls for a team meeting in
the November 16-20 window, lasting at most 30 minutes with all members present.
No completed meeting or Canvas submission is asserted here.

## Prototype summary and vision update

Ghost Protocol's Alpha is a first-person survival shooter with a repeated
combat-to-shopping loop. A stage contains one to three batches, each capped at
40 enemies. Players retain health, carried weapons, ammunition and purchased
growth between batches. A full stage clear opens a player-controlled break.
Press E anywhere to shop and hold F when ready to continue. The shop preview
shows the next stage's enemy composition so players
can choose damage, survival, mobility, weapon speed, healing, ricochet or shield
penetration. Every confirmed kill supplies ten reserve rounds to each currently
carried weapon. Death ends the run; retry restores the initial pistol, health,
wallet and upgrade state.

The formal level extends the team's FirstPerson level with connected rooms and
two-way routes. Alpha enemy children use Epic's Lyra Manny model, role colors,
visible head/body/leg hit regions and a thin sniper warning line. Player weapons,
inventory, HUD, shop and wallet remain based on the team's pushed modules.

This Alpha focuses on the playable survival loop. It does not claim that the
team's larger narrative, event or final-game vision is fully implemented.

## Original High-priority feature mapping

The identifiers below preserve the original 30 High-priority rows. An existing
asset or automated check does not itself prove the full row is accepted. See
[the validation register](VALIDATION.md) for explicit evidence limits.

| ID | Feature | Current Alpha implementation and evidence |
| --- | --- | --- |
| F001a | First-person camera | Source character/camera retained; imported paired presentation observed in native-input combat; three-stage acceptance not passed |
| F001b | Movement | Source movement/input retained; complete normal-input review pending |
| F001c | Player health and cooldown | Source damage interface plus base-derived Alpha attributes; flow/settlement checks |
| F001d | Player death | Source death camera/destruction plus Alpha run stop; natural stage 3 deaths and Enter retries observed |
| F002a | Shooting | Source component weapons with named firing adapter; component and damage checks |
| F002b | Ammunition and reload | Per-component magazine/reserve and timed reload; component/settlement checks |
| F002c | Inventory | Source `_Weapons` map and retained components; component/transaction checks |
| F002d | Weapon attributes | Base-derived damage, fire rate and reload upgrades; transaction checks |
| F002e | Handgun | Source component pistol, 18/180 initial ammunition; hold/fire/reload observed with normal input |
| F002f | Rifle | Source KA47 component with approved presentation import; earned 150-token purchase, hold/fire/partial and empty reload observed |
| F003a | Enemy base | Original enemy interface/death lifecycle retained; Alpha model children |
| F003b | Enemy navigation | Source AI and separate Standard/Tank navigation; real-map path checks |
| F003c | Melee attack | Source attack timing and player damage retained; human combat review open |
| F003d | Basic enemy | Source Basic behavior with blue Lyra presentation and stage scaling |
| F003h | Enemy death and cleanup | Unique settlement plus reset cleanup; settlement/flow checks |
| F004a | Spawning | Source validated atomic spawns and 40-enemy cap; map checks |
| F004b | Wave controller | Source lifecycle extended to stage/batch state; stage/map checks |
| F004c | Difficulty scaling | Fixed-point health, damage, speed and shield curves; stage checks |
| F004e | Stage break | Full-stage-only break with no automatic start; anywhere shop and held-F confirmation; flow checks |
| F005a | Currency | Source wallet and one confirmed-kill ledger; settlement checks |
| F005b | Shop | Source menu/rows with full Alpha catalogue and preview; native pointer scrolling/purchases observed, closing used E |
| F005c | Purchasing | Source debit, delivery validation and refund path; 77 transaction checks |
| F006a | Attribute modifiers | Eight upgrade categories with level caps and recalculation; transaction/damage checks |
| F007a | Connected rooms | Source level plus four two-door room partitions; map authoring/path evidence |
| F007b | Collision and navigation | Preserved geometry and two agent sizes; real-map checks |
| F007c | Shop placement | Revised by request: shop available anywhere during whole-stage breaks; central geometry retained |
| F010a | HUD | Team HUD retains stage/batch, enemies and tokens; approved tested vitals/ammo panels adapted to source data |
| F010b | Shop UI | Original widget tree and transaction bindings preserved; rows and preview checked |
| F010d | Death and retry UI | Original HUD fields and Alpha controller; 27 flow checks plus two natural deaths and reset observations |
| F010f | Integration tests | Versioned authoring preservation and scoped mechanics reports; normal-play gates still open |

Fast, Tank and Sniper roles, multiple batches, composition previews, kill supply,
healing, ricochet, piercing and role presentation are Alpha additions/extensions.
They do not replace the obligation to verify the original High-priority rows.

## Contribution and source-credit update

| Contributor / source | Work represented in this branch | Attribution boundary |
| --- | --- | --- |
| Michael Cyrwus | Original project/player, component weapon hierarchy, gun assets, inventory, input and animation/socket setup | Alpha repairs and extensions do not transfer original module credit |
| Tom Zeng | Enemy/AI/wave work and Alpha requirements; enemy models/roles, stage progression and cross-module integration maintenance | Automated authoring/testing assistance is recorded; do not describe stock Lyra meshes as newly modeled team assets |
| Matthew Chung | Wallet, transaction authority, shop catalogue structure and HUD/shop widgets | Alpha adds categories, previews and flow adapters while retaining the source implementations |
| Yousif Alkhayyat | Pushed project/editor integration notes and the planned map/events/narrative responsibility | No additional production-level branch was present in the fetched sources; do not invent an unpushed contribution |
| Epic / asset providers | Unreal template, Lyra and supplied weapon content | Third-party assets remain third-party content |

Full branch tips, merge commits, author records, protected asset blobs and
repair details are in [INTEGRATION.md](INTEGRATION.md) and
[source_manifest.json](source_manifest.json). The formal map's added partitions
and navigation are Alpha maintenance of the existing team map.

## Meeting and submission preparation

Use the [startup instructions and controls](README.md), then demonstrate the
initial loadout, stage/batch progression, earned-token purchase, next-stage
preview, enemy colors/hit regions, death and retry. Use a separate explicitly
labeled fixture for late-stage batches. Do not silently switch to a test map,
forced damage or invulnerability during the ordinary gameplay demonstration.

Before submission, reconcile the shared summary, vision, TDD and contribution
documents with this record; assign credit only for work actually present.
Record the playable commit, repository branch link, meeting completion and any
known issues. Publication should point to that tested commit. No remote shared
document update, meeting completion or Canvas upload is recorded as done.

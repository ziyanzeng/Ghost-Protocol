# Alpha integration documentation

**Historical Alpha guide.** For the final six-map campaign, use the [current README](../../README.md) and [documentation index](../README.md). The controls and default map described below belong to the archived prototype.

The actual November 20 Alpha demo used `test/feature-merge` at `bc416be`;
`release/alpha` preserves the earlier `c2fc79f` baseline. Historical notes below
retain their original branch names.

**Status: historical implementation and validation notes; not a submission receipt.**

The user-tested prototype `c2757fbdbc5b0b061d60e84d311f49920f77eefa` was
published before the November 20 follow-up, at Tom's explicit request. He
reported approximately one hour of play and requested automatic empty reload,
more reliable enemy movement and a modest damage-price reduction. See
[the playtest follow-up](PLAYTEST_FOLLOWUP.md) for changes and evidence.

The latest [pursuit, recoil and Vitality update](PURSUIT_RECOIL_VITALITY.md) removes
cover selection, adds melee hit stagger, ports tested camera recoil, and introduces
a combined recoil-control/passive-healing upgrade with revised shop prices.

The `alpha-version` branch starts from the team's pushed work. Gameplay remains
editable in Unreal Engine 5.8 Blueprints. The Alpha must preserve the team's
weapon component system, level, HUD, shop and wallet, and extend their interfaces
where required by the agreed gameplay loop.

- [Source branches, commits and feature provenance](INTEGRATION.md)
- [Blueprint ownership and maintenance guide](BLUEPRINT_MAINTENANCE.md)
- [Machine-readable source manifest](source_manifest.json)
- [Component weapon integration guide](COMPONENT_WEAPONS.md)
- [Combat, input, feedback and field HUD corrections](COMBAT_UI_CORRECTIONS.md)

## Open the historical Alpha prototype

1. In an isolated checkout of the historical Alpha revision, run `git lfs pull` and open
   `Ghost_Protocol_Game.uproject` in Unreal Engine 5.8.
2. Open `/Game/FirstPerson/Lvl_AlphaPrototype` explicitly; the current main default is NewMap.
   Its world settings select `BP_AlphaGameMode` and the source-derived player
   controller. The original `Lvl_FirstPerson` remains a separate historical map.
3. Press Play, then Enter at the instructions screen. Start with 500 maximum
   health, zero tokens, and the source pistol with 18 loaded / 180 reserve rounds.
4. Clear every batch. During the whole-stage break, press E anywhere to open
   the shop. Close it with E or Esc. Hold F for 1.2 seconds when ready for the
   next stage; release cancels the hold. There is no automatic stage start.
5. Esc pauses combat. After death, Enter creates a fresh run.

No Python process, command queue or authoring plugin is needed to play or edit
the saved Blueprint implementation. Do not run the migration scripts as a normal
startup step: they are one-time authoring records and may reject existing assets.

| Input | Action |
| --- | --- |
| WASD / mouse | Move / look |
| Shift / Alt / Space | Sprint / Dash / jump |
| LMB / R | Fire / manual reload; empty magazines reload automatically when reserve exists |
| 1 / 2 / 3 / 4 | Select owned pistol / assault rifle / shotgun / machine gun |
| Q / B | Cycle owned weapons / change supported firing modes |
| E | Open or close the shop anywhere during a whole-stage break |
| Hold F | Confirm the next stage after 1.2 seconds |
| Esc | Close the shop, or pause/resume combat |
| Enter | Start or retry |

All authored names, comments, documentation and player-facing text are English.
See [language and preservation rules](BLUEPRINT_MAINTENANCE.md).

## Acceptance status

The implementation and controlled mechanics checks are available for review.
The approved test-project reload import replaces the earlier misaligned hand
configuration; paired reloads and return to idle have passed focused visual
review. The [November 20 native-input review](NATIVE_PLAYTHROUGH.md) observed
aiming, shooting, reloads, switching, earned rifle/upgrades and death/retry.
Two attempts cleared stages 1-2 and died in stage 3, so the first-three-stage
gate did not pass in those historical runs. Later publication was explicitly
authorized for development review; it does not certify all acceptance gates. Runs used Esc between tool
operations; continuous ten-stage play and comparative balance trials remain
open. This is not a release-ready or submission claim.
See the [validation register](VALIDATION.md) and [course handoff](DELIVERY.md).

The original Group B demo and its evidence remain documented in
[the Group B guide](../GroupB/README.md). Those results are **not** acceptance
results for the formal Alpha. Alpha review screenshots and acceptance results
are kept separately, with failed runs and incomplete gates explicitly recorded.

Enemy presentation and editable Blueprint reading order: [Lyra enemies](LYRA_ENEMIES.md).

Stage lifecycle and configuration: [Stages and batches](STAGES.md).

Run attributes and kill accounting: [Run attributes](RUN_ATTRIBUTES.md).

Preserved economy and shop extensions: [Shop integration](SHOP.md).

Combat traits and source AI compatibility: [Damage and targeting](DAMAGE_AND_TARGETING.md).

Preserved level, rooms and navigation: [Team map integration](MAP.md).

Source-based start, HUD, shop, pause and retry: [Run flow](FLOW.md).

## Reload presentation checkpoint

The requested test-project reload animations are now integrated with the
existing component weapons. See [presentation sources and maintenance](RELOAD_PRESENTATION.md).
The presentation checkpoint is included in the published development prototype.
It does not by itself certify the remaining normal-economy acceptance gates.

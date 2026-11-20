# Alpha branch integration and change record

**November 20 development publication:** Tom explicitly requested a checkpoint
push before the next corrections. See [scope, known defects and planned work](ADJUSTMENT_CHECKPOINT.md).
Earlier statements below about withholding publication describe the previous
gate; development sharing is now authorized, while release acceptance remains
unmet. No new teammate merge is part of this checkpoint.

## Scope and evidence standard

This document records the provenance of the team's work and the maintenance
performed on `alpha-version`. It distinguishes source features, integration
repairs and new Alpha behavior. A merge proves that source history is included;
it does not prove that every source feature compiles or plays correctly.

The agreed ownership boundary is: Tom's primary implementation area is enemies.
Michael's player and weapon Blueprints, Matthew's economy and UI Blueprints, and
the team's existing level content remain the implementation baseline. Alpha
integration may repair their interfaces and add the agreed functional upgrades;
it must not silently replace those modules with Group B test implementations.

## Exact integration baseline

All identifiers below are full Git commit IDs from the local repository after
fetching `origin`. Branch names are recorded as they actually exist remotely.
The immutable commit, rather than the branch's future tip, defines each input.

| Source | Source commit | How included | Features retained |
| --- | --- | --- | --- |
| `origin/main` | `56d2b60811adf6e32c3b37dc7401621e5450072a` | Base of `alpha-version` | Shared project, player/template content, team levels, economy/UI already merged into main, enemy integration and editor tooling |
| `origin/featur/enemies` | `221a6ac07af9f2c38e46e3ab4e9612634ffae1af` | Merge `38e02aeadc323bd995eb280f2ab203a790c029fb` | Enemy roles, AI/navigation, combat interfaces, waves, hit regions, enemy presentation and regression fixtures |
| `origin/Weapons_System` | `92accac0a98ecf968f8a1f381982ffd92c223776` | Merge `535e04f777d71e9b5966b0b3183fc4a328b48863` | Component-based weapon module, pistol and KA47 assets/pickups, weapon enums, sockets, character animation changes and FirstPerson level updates |
| `origin/feature/economy` | `f074a5a0c7d9e1fcc64dd2bbb8d20db0e6697f8e` | Already an ancestor of main, through merge `6d60ceed5c4b400f25d4af0f85decb8f913d2335`; not merged a second time | Wallet, purchase/delivery checks, shop data, HUD/shop UI and input ownership fixes |

The merged baseline is `535e04f777d71e9b5966b0b3183fc4a328b48863`.
Documentation rules were introduced in `e728eef62fdbcef9db55d2fe32ae4704b1ae38ab`; the initial scoped inventory
and presentation repairs are in `92abddcd676e45c22721ca5ce4da83313783b99f`. Both are local Alpha commits.
[Repository history](https://github.com/ziyanzeng/Ghost-Protocol/commits/alpha-version)
is available. The first development publication is
`5c1f72446c93ba987ef5c12209411da5b9fbb2e6`; all 241 required LFS objects were
uploaded and local/remote branch equality was verified before corrections.

The accompanying [source manifest](source_manifest.json) lists every commit
reachable from each incoming branch but not from the selected main baseline,
including author identity, subject and parents. It also records the merge
parents and Git blob IDs of the protected team assets at the merged baseline.
Use this list for precise attribution; an author field is not proof of exclusive
authorship of an entire inherited asset or Unreal template.

## Source feature attribution

| Original work | Source evidence | Assets / responsibility |
| --- | --- | --- |
| Initial Unreal project | MichaelCyrwus, `13dd743c119368fd4333c3ada3640022de84e74d` | Shared template, level and character foundation |
| Weapon system update | MichaelCyrwus, `92accac0a98ecf968f8a1f381982ffd92c223776` | `_Project/Props/Weapons`, `_Project/Props/Pickups`, `BP_ShooterCharacter`, weapon enums, animation/socket configuration and `FirstPerson/Lvl_FirstPerson` |
| Economy foundation | matthewchung06, `5fd3b0fd2d0381fa3f9821b6ec969ec5aeeca886` | `GroupC` balance, transaction and shop data |
| HUD and shop UI | matthewchung06, `2975925e7be3ac776b0afc8235d5b666cb94f69b` | `WBP_GameplayHUD`, `WBP_ShopMenu`, `WBP_ShopItemRow` |
| Delivery / input integration fixes | ziyanzeng, `f6f8c8621df87a7254b473bbaa8f9dad9f69b750`, `f074a5a0c7d9e1fcc64dd2bbb8d20db0e6697f8e` | Purchase completion checks; shop firing and settings input ownership |
| Enemy-role assets and integration | ziyanzeng, `423678e498965de5b49990283dbce122d3fd187e`, `221a6ac07af9f2c38e46e3ab4e9612634ffae1af` | Four robot roles, animation integration and validation documentation; earlier enemy functionality is also inherited from main |
| Editor integration notes/tools | Yousif Alkhayyat, `56d2b60811adf6e32c3b37dc7401621e5450072a` | Unreal MCP enablement and project instructions; this commit is not evidence of a new Alpha level |

No separate, newer level branch was found among the fetched remote branches.
The formal level baseline is the team's existing `/Game/FirstPerson/Lvl_FirstPerson`.
Any navigation bounds, spawn locations, cover or shop placement changes must be
recorded as Alpha maintenance of that level, not attributed as a new teammate
submission without commit evidence.

## Upgrade and maintenance ledger

Status definitions: **Merged** = history/content included; **Diagnosed** = issue
observed; **Implemented** = asset/code changed; **Verified** = a named check passed;
**Planned** = not yet delivered. These labels are intentionally independent.

| ID | Area and retained implementation | Alpha change and reason | Current evidence / status |
| --- | --- | --- | --- |
| INT-001 | Team source branches | Merge pushed enemy and weapon branches on top of main; retain economy ancestry | Merged; exact parents and ancestry in source manifest |
| INT-002 | Michael's `BP_ShooterCharacter`, `_Weapons`, `Get Weapon of Type`, `Set Weapon of Type`, `BP_WeaponMaster` component hierarchy | Repair the incomplete Map-to-component wiring without converting inventory into the legacy `BP_ShooterWeaponBase` actor system | Implemented: seven invalid Map-as-object nodes/reroutes replaced; 225 original Event Graph nodes and all other graphs retained. Compile verified: 0 errors, 0 warnings. Normal-input inventory use observed; three-stage gate not passed. See [repair record](Validation/inventory-repair.json). |
| INT-003 | Michael's meshes, socket names, character/weapon animation setup | Preserve presentation configuration; verify both guns by visible pickup/equip/fire/reload/switch | Historical interface/pose repairs; presentation selection later superseded by approved INT-007. The original Control Rig is restored after withdrawn experiments. See INT-003 below. |
| INT-004 | Team FirstPerson map | Copy the existing level; retain its 68 actors and add room partitions, source spawn/cover actors and two-agent navigation | Implemented; 45 real-map navigation/batch checks passed. Fresh editor resolves saved navigation references. Normal combat pending; formal flow has 27 scoped checks. See [map integration](MAP.md). |
| INT-005 | Matthew's HUD, shop menu, item rows, wallet and transaction path | Extend existing widgets and transaction flow for stages/batches, eight upgrade categories, previews and per-run growth | Implemented; 77 transaction checks, 7 widget-state checks and flow checks passed. Native pointer scrolling and earned purchases observed; E used to close. See [shop](SHOP.md) and [flow](FLOW.md). |
| INT-006 | Michael's component weapons and original input actions | Add editable ammunition, single/burst/automatic firing, timed reload, reserve accounting and retained-component switching; repair Q/E bindings | Implemented; 18 focused PIE/input checks passed. 24 enemy-death settlement checks and 77 transaction checks also passed; hold/fire/reload/switch observed in [native gameplay](NATIVE_PLAYTHROUGH.md); broader acceptance remains open |
| INT-007 | Michael's retained component weapons with approved Fab presentation | Import paired hand/weapon clips and matching configuration without lab gameplay or UI | Implemented in `e725ed00677fb8dccf6db91ea3e17dfb53187300`; 26 fixture checks, protected asset hashes and native-input weapon observations; release gate not passed |
| INT-008 | Source melee policy, mouse event, component weapons and team HUD/shop | Correct Basic/Fast attacks, restore 0.1 mouse scaling, adapt approved muzzle/audio and two field HUD panels, add anywhere break shopping and held-F confirmation, allow loaded-reload fire interruption | [Exact scope and Blueprint reading guide](COMBAT_UI_CORRECTIONS.md); 43 source packages with hashes; focused runtime verification is separate from normal-play acceptance |
| INT-009 | Existing component reloads, Group B behavior tree/attack graphs and Matthew's Alpha catalogue | Automatic empty reload and ended-run cleanup; pursuit/cover-only movement with navigation recovery; Damage price growth 1.65 to 1.60 | [Playtest follow-up and validation](PLAYTEST_FOLLOWUP.md); all original graph node IDs retained, no new team branch merge |
| LANG-001 | Authored names, docs, Blueprint comments and UI text | Enforce English throughout the delivered project content | Source/path audit and post-import asset audit passed: 107 assets, 80 widgets. Visible reviewed screens are English; full normal-gameplay review remains pending |
| ALPHA-001 | Enemy Blueprints and their damage/death interface | Use stock Lyra Manny, role colors, three visible hit regions and a thin sniper aim line | Implemented using four children of the original role Blueprints; all source nodes retained. Four-role models-only PIE fixture passed; active-combat line/hit damage verification remains pending. See [Lyra maintenance](LYRA_ENEMIES.md). |
| ALPHA-002 | Existing wave lifecycle | Add stages, up to three 40-enemy batches, roster themes, fixed-point health scaling, warnings and limited sniper locks | Implemented; 272 stage checks, 45 map/navigation/batch checks and 10 lock-admission checks passed. Normal combat acceptance pending. See [stages](STAGES.md) and [map](MAP.md). |
| ALPHA-003 | Component weapons and confirmed enemy death event | Add 10 reserve rounds to every carried weapon per valid kill; shared run upgrades, reload accounting, healing, shield penetration and finite ricochets | Implemented; 24 settlement and 25 damage-chain checks passed. See [run attributes](RUN_ATTRIBUTES.md) and [damage traits](DAMAGE_AND_TARGETING.md). |
| ALPHA-004 | Existing controller/UI flow | Add start/instructions/pause/death/retry, preserving the controller and clearing run-scoped state | Implemented; 27 flow/input checks passed. Natural death and Enter retry observed in [native gameplay](NATIVE_PLAYTHROUGH.md); three-stage clear not passed. See [flow](FLOW.md). |
| QA-001 | Team-module playable build | Normal-input, normal-economy first-three-stage playthrough; continuous ten-stage test; boundary and late-stage fixtures | Three-stage clear not passed: two native-input attempts cleared stages 1-2 then died in stage 3. Ten stages and balance comparisons remain open; see [review](NATIVE_PLAYTHROUGH.md) |

For each completed repair, add: the implementing commit, exact asset/function
names, preserved behavior, changed behavior, rationale, test/report location,
limitations and follow-up owner. Do not mark a planned item as completed merely
because related code exists in a discarded experiment.

## INT-002: component inventory repair

The repair keeps the `_Weapons` Map and both original lookup/store functions.
`Active Weapon Component` is a reference to the equipped entry, not another
inventory. `SpawnWeaponPickup` now looks up the correct slot, branches on the
lookup result, supplies the newly added component to the equip path and records
it through `Set Weapon of Type`. The previous equipped component is hidden.
KA47 uses the existing PRIMARY enum entry; both source guns originally occupied
SECONDARY, which prevented carrying them together.

The source add-component, pickup/drop, attachment, socket and weapon-name/pose
nodes remain. Character inheritance, skeletal meshes, sockets, animation assets,
input assets, level geometry and UI have not been replaced by this repair.
The separate firing path in the source remains incomplete and is not certified
as working. The first repair only establishes a compilable inventory interface.

The one-time, structure-checked migration is
[`repair_weapon_inventory.py`](../../Tools/Alpha/repair_weapon_inventory.py).
It refuses to run twice and verifies that unrelated function graphs and source
node identities are preserved. Gameplay uses the resulting editable Blueprint,
not this Python script.

## INT-003: existing weapon presentation repairs

This historical checkpoint precedes the approved presentation import in
INT-007. Its pending visual findings describe that earlier configuration.

Inspection identified an unused rifle pose. Two earlier presentation diagnoses
were withdrawn after deeper inspection and controlled visual comparisons:

1. `ABP_Unarmed / AnimGraph` connected the pistol cached pose to both the Pistol
   and Assault Rifle enum branches. The already-authored `SK_KA47_X_Anims`
   cache was unused. Connect that cache to `BlendPose_3`; retain all 19 original
   AnimGraph nodes, every state machine and the existing animation clips.
2. `CtrlRig_FPWarp / RigVMModel` is restored exactly from the merged team
   baseline. The source connects rotation, translation and scale through split
   Transform pins. An initial top-level-only inspection missed these links and
   led to an unnecessary whole-transform edit in `92abddc`. That edit and its
   comment change are reverted. The original rig is preserved; the earlier
   claim of unconnected identity inputs is withdrawn. Future graph inspections
   must include nested pins before changing existing logic.
3. `SpawnWeaponPickup` again uses the original `CharacterMesh0` parent, socket
   and snap rules, with the weapon's source default projection. The attempted
   `FirstPersonMesh`/first-person-projection change in `ed32388` made the gun
   intersect the camera. A four-case controlled comparison isolated the parent
   change: original-world attachment visibly improved gun position, while both
   first-person-mesh cases showed severe clipping. Remove only the three nodes
   added by that experiment and restore the original parent edge and execution
   path. No socket, gun model, offset, FOV, animation clip or source rig is changed.
   Hand alignment and complete visual acceptance are still pending. See the
   [controlled attachment comparison](Validation/attachment-comparison.json)
   and [restoration report](Validation/source-attachment-restoration.json).
   A separate uncommitted arm-pose experiment did not resolve alignment and was
   discarded; `ABP_FP_Copy` remains the original source asset.

The remaining pose repair and source restoration stay within the team module,
not a claim that the source
was already fully playable. Visual checks remain distinct from compilation.
The gun's remaining firing/reload/switch integration is not completed by these
presentation repairs. The recorded preview uses an explicit equip call and is
not a normal-input gameplay acceptance run.

Reproducible, structure-checked editor migrations:
[`repair_weapon_pose.py`](../../Tools/Alpha/repair_weapon_pose.py),
and
[`restore_source_weapon_attachment.py`](../../Tools/Alpha/restore_source_weapon_attachment.py).
Do not rerun them blindly after manual graph edits.

The optional authoring helper now exposes node coordinates and a layout-only
operation. [`layout_inventory_repair.py`](../../Tools/Alpha/layout_inventory_repair.py)
positions only the affected pickup/equip nodes and checks that graph topology
is unchanged. Unrelated teammate graph sections are not automatically laid out.

## Alpha functional extensions on preserved modules

These are Alpha integration and maintenance changes, not additional upstream
teammate commits. Original authorship remains with the source feature owners.
Tom supplied the Alpha progression, combat and presentation requirements;
automated authoring and verification produced the documented integration changes.

| Area | Extension and maintenance | Evidence and remaining boundary |
| --- | --- | --- |
| Michael's component weapons | Named firing, reload, ammo and input adapters on the original component inventory; restore original presentation attachment | [Component guide](COMPONENT_WEAPONS.md); INT-007 imports the approved paired presentation; native-input weapon review is recorded, while the three-stage clear failed |
| Tom's enemy system | Stock Lyra model children, role materials, three visible query hitboxes and thinner sniper line | [Lyra guide](LYRA_ENEMIES.md); original remote enemy behavior functions retained |
| Tom's wave controller | Multiple batches per stage, deterministic rosters, integer HP curve, base-derived growth and one whole-stage break | [Stage guide](STAGES.md); actual large-batch navigation passed, normal combat pending |
| Shared run state | Named player levels and one confirmed-kill currency/ammo/heal settlement | [Attribute guide](RUN_ATTRIBUTES.md) and [flow guide](FLOW.md); normal gameplay acceptance pending |
| Matthew's wallet and shop | Preserve the debit/refund/ownership flow and all existing widget nodes/tree; add 47-row Alpha catalogue and next-level category display | Local commit `14e1a3c7f87c6be9bd73cc8ccdab7b0f155b05c9`; [shop guide](SHOP.md), 77 transaction checks and 7 widget-state checks |
| Cross-module combat | Initialize the source tactical enemy policy at Alpha spawn; make the source player visible to its targeting channel; add finite ricochet, damage-conserving piercing and four-sniper lock admission | [Damage/targeting guide](DAMAGE_AND_TARGETING.md); controlled mechanics evidence is separate from normal gameplay |

The formal team map was integrated in `39ca3cae8967b90257c2bbd1779340254c4d6471`.
Combat traits and targeting were integrated in `9fd8f1235eec5c4edd25b76a453326354616af5d`.
The complete flow is implemented and still requires normal gameplay acceptance.
Its implementing checkpoint is `27f788229a6973978fb772b7269888e351ca9c45`:
source-derived start/pause/death/retry coordination, preserved HUD/shop extensions,
English content checks, default Alpha map selection, isolated mechanics test mode
and the course handoff/evidence register. This is a local integration checkpoint,
not an accepted release commit. The default game launch was visibly checked
without a map argument or the optional authoring helper.
No replacement test-project map, controller or actor-weapon inventory is accepted
as a substitute. Source-preservation assertions retain original node identities;
documents also identify the execution edges and Alpha-owned functions that change.

## INT-007: approved test-project reload presentation import

At Tom's explicit request, import only the `FabAssetLab` weapon presentation
onto Michael's retained component module. The source Alpha checkpoint is
`bee3ed140248121b0068a87a48cc7004e388418d`; upstream team SHAs above are unchanged.
This is an Alpha maintenance change, not another teammate branch merge.
See [the source manifest and maintenance guide](RELOAD_PRESENTATION.md) for
per-package hashes, supplier attribution, exact Blueprint hooks, imported
configuration, animation-compatible mesh derivatives and validation limits.
All original weapon, inventory, transaction and map ownership is retained.
The lab's gameplay and UI are excluded. The import is committed at
`e725ed00677fb8dccf6db91ea3e17dfb53187300`. The [November 20 review](NATIVE_PLAYTHROUGH.md)
observed both weapons, earned transactions and death/retry through native input.
Two attempts died in stage 3; the three-stage clear gate did not pass and push
is withheld. No gameplay assets or tuning were changed during that review.

The reload-import section previously reused INT-005, already assigned to shop
integration. INT-007 is its corrected unique identifier; source commits and
feature attribution are unchanged.

## INT-010: pursuit, tested recoil and Vitality

Baseline: `17b58a7074825502b9cce15d593736d255384ef6`, the published INT-009
follow-up. Tom requested pursuit instead of cover, Basic/Fast hit stagger,
slower Tanks, Sniper ascent with opportunistic fire, the tested camera recoil,
and a combined recoil-control/passive-regeneration upgrade with revised prices.
See [source hash, Blueprint joins, tuning and evidence](PURSUIT_RECOIL_VITALITY.md).
This adapts the retained Group B recoil algorithm from the approved FabAssetLab
experiment onto Michael's components. It extends Matthew's existing catalogue
and transactions to 52 rows/ten displayed categories. No new upstream branch
merge, replacement gameplay module, map edit or weapon-model import is involved.
Original node preservation is asserted by the authoring reports. The initial
Tank/Sniper initialization omission found by the fixture is documented and fixed.
Tom supplied the design and prior play feedback; the automation implemented and
checked this maintenance. Do not attribute generated integration changes to the
original teammate commits or count controlled fixtures as human playtesting.

## Excluded work and attribution boundaries

The original local `Ghost-Protocol` checkout and its unpushed experiments are
preserved. The superseded integration experiment is retained only on the local
`wip/alpha-experiment-before-team-integration` branch at
`9dd8eeaaa2975f7149a7e0ea196f9aa4e7ddeffe`. It is not an ancestor of the current
Alpha baseline. Its replacement map/UI and legacy actor-weapon adaptation are
not the formal Alpha implementation. Its automated and gameplay reports must
not be cited as acceptance of the new team-module integration.

Stock Lyra character assets are third-party Epic content, not newly authored
team character models. Role configuration, integration and testing may be
credited separately. Similarly, existing Unreal template assets must not be
represented as entirely new team-authored work.

## Release record (to complete after acceptance)

- User-tested development prototype: `c2757fbdbc5b0b061d60e84d311f49920f77eefa`,
  published before INT-009 after Tom reported approximately one hour of play.
  This is user-reported experience, not an instrumented ten-stage/balance result.
- Development publication: `5c1f72446c93ba987ef5c12209411da5b9fbb2e6`, verified
  equal locally/remotely on November 20 before INT-008. Accepted-release SHA
  remain pending normal-gameplay acceptance; development publication was explicitly authorized.
- Default map and exact launch steps: verified in a separate game window;
  see [startup instructions](README.md) and [launch record](Validation/default-game-launch.json).
- Native-input observations and failed runs: [recorded](NATIVE_PLAYTHROUGH.md); three-stage clear not passed. No release-ready demonstration is asserted.
- Course documents and contributions reconciled with this ledger: pending.
- Canvas submission: not performed.

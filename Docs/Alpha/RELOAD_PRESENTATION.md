# Imported reload presentation

## Scope and provenance

On November 19, 2026, Tom explicitly requested the weapon reload presentation
from the local Epic Library/Fab test project, `FabAssetLab`. This supersedes the
previous instruction to keep the original weapon presentation configuration.
It does not replace the team's component inventory, combat, economy, UI or map.
The import starts from Alpha checkpoint
`bee3ed140248121b0068a87a48cc7004e388418d`.

Michael's `Weapons_System` source remains
`92accac0a98ecf968f8a1f381982ffd92c223776`. `BP_WeaponMaster`, `BP_SKM_Pistol`
and `BP_KA47_X` remain the actual carried weapons. The source node identities
are retained. The earlier, uncommitted trigger-to-finger translation experiment
was withdrawn before this import; its `ConfigureAlphaGrip` function and offsets
are not part of this implementation.

| Presentation source | Imported or reused content | Attribution |
| --- | --- | --- |
| xidePunk First Person Rifle Animations | Paired partial/empty reloads, idle/walk/sprint/fire clips, hands, gloves and their skeletons | Supplier animation and hand art; not team-authored animation |
| Deadghost FPS Weapon Bundle | The test project's fitted KA47 derivative and existing original materials | Supplier geometry; the lab derivative maps it to the animation skeleton and duplicates the magazine for the two-magazine performance |
| Epic mannequin and pistol actions | Lab `A_FP_Pistol_Reload`, `A_FP_Pistol_Magazine` and `SK_FP_Pistol` | Epic source art, with the lab's camera-framed hand/magazine tracks |
| Existing shooter template | `ABP_FP_Pistol`, `ABP_FP_Weapon`, `ABP_TP_Pistol`, `ABP_TP_Rifle` | Existing assets reused unchanged; their runtime selection matches the lab configuration |

The local experiment has no verified Git source commit for this import. Instead,
[the manifest](Validation/reload-asset-provenance.json) records each source and
target package SHA-256: 42 packages imported, 13 identical dependencies reused,
and five existing package conflicts preserved. The preserved conflicts are the
shared mannequin skeleton and four pistol textures. No existing file was
replaced by the file-copy step. The original weapon mesh assets remain intact;
Alpha selects the imported animation-compatible derivatives at runtime. The
pistol keeps the team's existing white material.

The imported `/Game/RelayNine/Armory` packages are presentation data only. No
RelayNine actor weapon, mission controller, enemy, economy, UI, input mapping or
level is imported. `FirstPersonRifleAnimations` and `EasyRecoil` retain source
package paths so their material dependencies resolve. Original upstream branch
and merge SHAs remain in [the integration ledger](INTEGRATION.md).

## Blueprint maintenance

`BP_ShooterCharacter.SyncAlphaWeaponPresentation` follows the existing
`Active Weapon Component`. A single presentation reference stops the old view
before configuring the new view. `AlphaRifleHands` and `AlphaRifleGloves` are
visible components on the same source character, not another playable pawn.
The source camera remains in use.

| Function on `BP_WeaponMaster` | Responsibility |
| --- | --- |
| `ConfigureAlphaPresentation` | Select the lab's matching body/first-person animation classes; attach the existing component to the corresponding visible hand |
| `UpdateAlphaPresentation` | Synchronize the active view and update framing from the existing component tick |
| `StartAlphaReloadPresentation` | Snapshot the reload duration and choose the pistol, partial-rifle or empty-rifle clip pair |
| `PlayAlphaReloadPresentation` | Play hands and gun mechanics at matching normalized time; resume at elapsed time after re-equipping |
| `TickAlphaReloadPresentation` | Apply the lab's smooth first-person framing during reload |
| `FinishAlphaReloadPresentation` | Restore the rest pose after the original ammunition transfer |
| `StopAlphaPresentation` | Stop the old hand montage, hide imported hands and restore view settings |
| `PlayAlphaFirePresentation` | Play the paired rifle firing performance after an accepted shot |

There are four additive hooks on the weapon master: before `UpdateFiring`, after
the accepted `BeginReload` timer, after `CompleteReload` clears its flag, and
after an accepted `FireFromCamera`. Existing ammunition graph nodes remain.
No animation notify transfers ammunition. `CompleteReload` still debits the
current reserve by the current magazine deficit. Holstered reloads retain the
existing Alpha behavior: their timer finishes once. Switching stops visual
playback; re-equipping before completion resumes the remaining animation.

`AlphaRiflePresentation` is the child-class selector. `AlphaReloadDuration`
uses `Base Reload Seconds / Reload Speed Multiplier`. The pistol uses the
existing `Arms` slot; the new, editable `ABP_AlphaRifleHands` uses `DefaultSlot`
and the supplier's idle/walk/sprint blend. Its owning actor is the player,
adapting the lab's actor-weapon owner lookup to the component module.

The rifle hand mount, gun transform and reload framing use the lab values:
hand origin `(10, 0, -162)` cm and yaw `-90`, reload origin `(21, 0, -157)`;
gun position `(-8.6637, 2.8387, 0.8274)` with source quaternion
`(-0.1005, -0.0861, 0.9863, 0.0983)`. Camera-parent scale is compensated exactly
as in the source. The pistol uses the lab's hand grip `(-7.012, 2.049, 0)` and
yaw `90`. These are imported configuration values, not new guessed offsets.

The original `ABP_FP_Copy`, `CtrlRig_FPWarp`, original gun meshes and four reused
shooter animation Blueprints pass [12 protected-file hash checks](Validation/Reload/source-presentation-check.json).
The old shared-skeleton compatibility change is still documented separately.

## Reproduction and validation

Follow-up muzzle/audio integration and loaded-reload interruption are documented
in [the correction record](COMBAT_UI_CORRECTIONS.md). The evidence below describes
the original paired-animation import; it is not evidence for those later hooks.

`Tools/Alpha/export_reload_dependencies.py` reads the source project through an
Unreal Python commandlet and writes `Saved/AlphaReloadExport`. The retained
[dependency closure](Validation/Reload/dependency-closure.json) can also be used
with `Tools/Alpha/import_reload_assets.py SOURCE_PROJECT MANIFEST`.
`integrate_reload_presentation.py` is the guarded one-time Blueprint migration.
Do not rerun it over teammates' subsequent manual graph edits. All resulting
runtime logic is ordinary Blueprint; neither Python nor the authoring plugin
is required to play.

The [26-check fixture](Validation/Reload/reload-presentation-checks.json) passed
paired animation playback and bone motion, partial/empty selection, reserve
awards during reload, one transfer after holster/resume, upgraded timing,
full-magazine/empty-reserve rejection and death visibility cleanup. The fixture
uses explicit loadout/ammunition setup and is not a normal-economy playthrough.
Its setup disables editor change notifications when assigning component test
values, because those notifications reconstruct components and invalidate old
references. It exercises the normal Blueprint reload methods afterward.

A separate [native-input review](Validation/Reload/native-reload-preview.json)
used mouse clicks, R, Q and movement keys after an explicit loadout grant. The
observer only read state and captured frames. Rifle shots reduced 40 to 37;
reload produced 40/397. Pistol fire reduced 18 to 17; reload produced 18/179.
Both reloads and the return to the matching pistol idle pose were visibly
reviewed. Those fixture results do not certify mouse aiming, shop interaction
or the first three stages. A later [normal-economy native-input review](NATIVE_PLAYTHROUGH.md)
observed both weapons in combat, earned purchases and death/retry at commit
`e725ed00677fb8dccf6db91ea3e17dfb53187300`. Two attempts died in stage 3;
publication remains withheld because the three-stage clear gate did not pass.

After the final animation-class selection, the [formal-flow regression](Validation/Reload/alpha-flow-checks.json)
passed all 27 checks, including death and retry. The [compiler pass](Validation/Reload/blueprint-compilation.json)
covered 104 Blueprint assets with zero errors and six existing warnings in the
unused starter character. The [asset-text audit](Validation/Reload/english-asset-check.json)
found no authored-text violations in 107 assets and 80 widget instances.

![Imported rifle magazine exchange](Validation/Reload/rifle-reload-middle.png)

![Imported pistol reload](Validation/Reload/pistol-reload-middle.png)

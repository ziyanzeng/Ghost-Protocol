# Combat, input, feedback and field HUD corrections

These changes follow the published development checkpoint
`5c1f72446c93ba987ef5c12209411da5b9fbb2e6`. That checkpoint was pushed at Tom's
explicit request before implementation. This work is Alpha integration and
maintenance, not a new merge or new teammate contribution.

## Corrected enemy policy

The earlier `InitializeAlphaEnemyCombat` called `TacticalInitialize` for every
role. That incorrectly enabled the experimental rifle/flanker policy for Basic
and Fast. The user's Lyra request was for models, not replacement attacks.

The Alpha caller now selects the retained `LegacyRefreshIntent`,
`LegacyTryAttack` and `LegacyUpdateAttack` paths for Basic and Fast. These paths
pursue the player, wind up for 0.5 seconds, recheck capsule-surface reach and
visibility before damage, and recover before the next strike. The gun mesh is
hidden; Basic uses the existing mannequin unarmed clips and Fast keeps its knife
strike. A new `BS_LyraMeleeLocomotion` feeds an additive selection node in the
existing `ABP_LyraEnemy`. The rifle/crouch/shield nodes remain for other roles.

Tank retains shielded melee and Sniper retains warned ranged attacks. Stage
scaling, four-sniper lock admission, role colors and three hitbox wireframes
are unchanged. Historical tactical-demo callers remain opt-in and unchanged.

## Mouse scale

The original `IA_MouseLook` event and `Aim` call remain in
`BP_FirstPersonCharacter`. Two multipliers scale its existing X/Y wires once.
The shared class defaults remain 1.0; `BP_ShooterCharacter.InitializeAlphaRun`
sets both `MouseSensitivityX` and `MouseSensitivityY` to 0.1, matching the previously tested
Group B preference semantics. No second input event, replacement controller or
input context is installed. Gamepad input and recoil do not pass through these
mouse multipliers. The scale does not increase while firing. Historical callers
that do not initialize an Alpha run keep their original input scale.

The engine's raw axis sensitivity is a different setting; changing it from
0.07 to 0.1 would increase sensitivity and would not restore the tested multiplier.

## Approved presentation imports

The [package manifest](Validation/feedback-hud-asset-provenance.json) records
SHA-256 hashes for all 43 copied packages and the three source authoring scripts
in the local `FabAssetLab` experiment. These are approved presentation imports,
not a remote branch merge. Existing conflicting assets are never overwritten.

The first language audit found three localized, engine-generated comments on
disconnected events in `BP_ShotFlash`. `normalize_feedback_comments.py`
translates those comments to English without changing nodes, links or defaults.
The manifest retains the original source hash and records the modified Alpha
hash and reason. The repeated audit passes for 108 assets and 104 widgets.

- Muzzle: `BP_ShotFlash` and its material/mesh dependencies, plus
  `P_Muzzle_Large`. The short-lived actor and particle attach to the existing
  component weapon's `Muzzle` socket. Source pistol/rifle scales are retained.
- Audio: three SoundLab1 gunshot variants for each weapon, four rifle reload
  cues and five pistol reload cues. Gunshot levels remain 0.79 rifle / 0.88
  pistol; reload level remains 0.59. Reload events follow 16%, 38%, 65% and 83%
  of the existing reload duration. Empty pistol reload adds slide-lock audio;
  the charge cue is limited to empty reloads.
- HUD: four original glyph/scrim textures and the tested vitals/ammo layout.
  `WBP_GameplayHUD` receives new `AlphaField*` designer widgets and
  `UpdateAlphaFieldHUD`. It reads the current team component's magazine,
  reserve, mode and reload clock and the source pawn's current/maximum HP.
  The numeric reserve field is widened for the Alpha's unbounded reserve.

The lab's gameplay HUD Blueprint, inventory, actor weapons, mission director,
map and economy are not imported. The original team HUD widgets and graphs
remain; the Alpha display path hides its superseded health/ammo text. Source
currency notifications, shop rows, wallet, ownership, debit/refund and delivery
remain authoritative. Third-party assets retain their supplier attribution;
integration and adaptation are separate contributions.

## Reload interruption

`BP_WeaponMaster.StartFiring` first calls `InterruptAlphaPartialReload`.
If the equipped, living player's weapon is reloading with rounds still loaded,
it clears the `CompleteReload` timer, sets `Reloading` false and invokes the
existing presentation cleanup. The original firing path then consumes one
loaded round subject to its normal fire-rate guard. Cancellation does not
transfer ammunition or debit reserve. The paired montage, gun pose and reload
audio stop together.

An empty magazine cannot take this cancellation path. `CompleteReload` also
requires `Reloading` to remain true, so a stale callback after cancellation
cannot transfer ammunition. Normal completion still uses the current magazine
gap and current reserve, including kill supply received during the reload.

## Player-controlled breaks

Tom explicitly confirmed removal of the 30-second automatic start.
`AlphaRequireReadyConfirmation` now defaults true. Whole-stage breaks wait
indefinitely; the original countdown nodes remain dormant for historical
fixtures. Six-second warnings between batches of the same stage are unchanged.

`CanUseAlphaShop` requires a living player, running director, whole-stage break
and normal play flow; there is no location test. E opens/closes the existing
shop anywhere. The central platform remains team level geometry, not a shop
requirement. Shopping prevents weapon input and next-stage confirmation.

`PulseAlphaReady` requires a fresh F press after release, displays progress and
confirms after 1.2 seconds. Release, shop opening, pause, death and retry clear
the hold. Enter is reserved for starting a run and retrying. Holding F during
combat, a batch warning or shopping does not queue a stage transition.

## Blueprint maintenance

Read these guarded one-time authoring records for exact added nodes and edges:

- `Tools/Alpha/correct_enemy_policy_and_mouse.py`
- `Tools/Alpha/integrate_field_hud_and_ready.py`
- `Tools/Alpha/integrate_weapon_feedback.py`
- `Tools/Alpha/interrupt_partial_reload.py`
- `Tools/Alpha/normalize_feedback_comments.py`

All original graph node identities are retained except the explicitly revised
Alpha-owned `InitializeAlphaEnemyCombat`, `CanUseAlphaShop`, `HandleAlphaEnter`
and `RequestNextStage` functions. New functions stay editable in Blueprint.
Runtime does not require Python or the optional authoring plugin. Do not rerun
one-time migrations over later teammate edits.

## Acceptance boundary

The [50-check correction fixture](Validation/Corrections/combat-input-feedback-checks.json)
passed actual 0.1 mouse-input ratios, both melee roles' range/windup/dodge and
single-strike behavior, muzzle socket attachment, accepted-shot-only feedback,
reload cue phases and completion cleanup, loaded-reload fire interruption,
no delayed/stale ammo transfer, empty-reload protection, switching and death.
The [35-check formal-flow fixture](Validation/alpha-flow-checks.json) also passed
ported HUD values, anywhere shopping, F progress/release, shop/pause boundaries
and death/retry. The [275 stage checks](Validation/stage-checks.json) include the
new no-automatic-start policy and unchanged multi-batch warnings and curves.
Audio state/source checks verify playback selection and lifecycle; they are
not a claim about subjective loudness or speaker/headphone output.

Focused correction checks and the repeated formal-flow check are recorded
separately from the [earlier native gameplay review](NATIVE_PLAYTHROUGH.md).
That older review used the incorrect ranged Basic/Fast policy and cannot judge
the corrected melee design. Synthetic input, explicit fixture kills and grants
are not normal-economy gameplay acceptance. A new first-three-stage clear and
continuous ten-stage/balance runs remain required before an accepted release.

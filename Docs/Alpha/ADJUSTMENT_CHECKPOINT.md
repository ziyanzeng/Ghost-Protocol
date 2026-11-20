# Pre-adjustment team checkpoint — November 20, 2026

**Development checkpoint for teammate review; not an accepted Alpha release.**

This historical checkpoint was published as
`5c1f72446c93ba987ef5c12209411da5b9fbb2e6`. Subsequent implementation and the later
decision to remove automatic stage starts are tracked in
[the correction record](COMBAT_UI_CORRECTIONS.md).

Tom requested that the current `alpha-version` work be committed and published
before the next corrections. This explicitly authorizes sharing the unfinished
branch. It does not mark the normal-gameplay acceptance gate as passed.

## Included baseline

The preceding commit is `b3cc5f77967ae07b843b656b91f62b6bef473391`.
Gameplay assets are unchanged from that checkpoint. The paired reload
presentation import is `e725ed00677fb8dccf6db91ea3e17dfb53187300`.
The [integration ledger](INTEGRATION.md) and [source manifest](source_manifest.json)
identify the exact team branches, commits, retained features and maintenance.
The [native-input review](NATIVE_PLAYTHROUGH.md) records both failed stage-three
attempts and the narrower weapon, purchase and retry observations.

This checkpoint additionally includes `Tools/Alpha/export_weapon_feedback.py`,
a read-only dependency exporter for the approved experimental presentation
assets. Its presence does not mean muzzle effects or audio are integrated.

## Agreed next changes — not implemented in this checkpoint

| Area | Requested behavior | Implementation boundary |
| --- | --- | --- |
| Enemy attacks | Basic and Fast pursue and use dodgeable melee; Tank retains shield/melee; Sniper retains warned ranged shots | Lyra supplies the model only. Repair the Alpha caller that currently enables the ranged tactical-demo policy for Basic and Fast; preserve the source melee logic and historical demo. |
| Mouse input | Restore the previously tested 0.1 multiplier on both mouse axes, including while firing | Apply the same semantics as the tested controller. Do not confuse a 0.1 multiplier with the raw engine axis sensitivity or replace the team controller. |
| Weapon feedback | Import the tested experiment's muzzle flash, gunshots and reload sounds | Keep Michael's component weapons, inventory and Blueprints; adapt presentation hooks and document exact source packages. |
| HUD presentation | Import the tested ammo panel and vitals panel shown in Tom's two reference screenshots | Ammo: weapon silhouette, large loaded count, smaller reserve count and fire mode. Vitals: `VITALS / HP`, numeric HP and segmented cyan bar. Preserve the team economy and gameplay data interfaces. This request authorizes these presentation changes. |
| Shop access | During a whole-stage break, E opens/closes the shop from anywhere | Remove the requirement to stand at a supply terminal. Do not open the shop during combat or the six-second warning between batches of the same stage. |
| Ready input | Hold F during the break to begin the next stage | Show readable hold progress and cancel on release; prevent an accidental tap, shop interaction or stale input from starting a stage. Retain the established 30-second break and paused shop countdown unless subsequently changed. |

The existing concepts remain distinct: one stage can contain several batches.
The requested between-wave shopping/ready input applies to the whole-stage
break, preserving the agreed no-shopping boundary between batches.

## Review and verification still required

- Verify close-range-only Basic/Fast damage, melee warning/dodge behavior,
  unchanged Tank/Sniper roles and the four-sniper lock limit.
- Verify the mouse multiplier against the previous 0.1 implementation and
  review both weapons with actual pointer input.
- Verify feedback on accepted shots and normal reloads, including interruptions,
  switching, death and retry; no firing feedback for empty or blocked shots.
- Check both HUD panels, unrestricted break-time E access, F hold/cancellation,
  shop input ownership and multi-batch boundaries.
- Repeat normal-economy stages 1–3, buying the rifle and upgrades, then death
  and retry. Continuous ten-stage and comparative balance trials remain open.

The earlier failed gameplay runs used the incorrect Basic/Fast ranged policy.
They remain historical evidence of that build and must not be interpreted as
acceptance or a balance assessment of the corrected melee design.

All new file names, function names, documentation and game text remain English.
The original experimental checkout remains untouched. Historical team assets
and their authorship remain documented; approved presentation imports must not
be described as newly authored teammate models, animations or audio.

Publication shares work in progress only. No merge into `main`, accepted-release
designation or Canvas submission is included in this checkpoint request.

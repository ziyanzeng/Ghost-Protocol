# Focused correction evidence

This directory records the November 20 combat/input/HUD/audio/reload maintenance
after the published `5c1f724` development checkpoint. These are controlled
fixtures, authoring reports and static audits, not normal gameplay acceptance.

| Report | Result | Scope |
| --- | --- | --- |
| `combat-input-feedback-checks.json` | 50 passed | Real input scale ratios; isolated melee range/windup/dodge; source muzzle/audio hooks; loaded versus empty reload interruption and stale callback protection |
| `reload-presentation-checks.json` | 26 passed | Paired clip/bone motion, holster/resume, reserve awards, upgraded duration and death cleanup |
| `kill-settlement-checks.json` | 24 passed | Valid/invalid death accounting, carried/holstered ammo, kill healing and run reset |
| `sniper-lock-checks.json` | 10 passed | Existing four-sniper lock admission and warning timing |
| `blueprint-compilation.json` | 105 Blueprints; zero errors | Six existing unknown-input warnings in `AnimStarterPack/Ue4ASP_Character`; formal Alpha modules compile without warnings |
| `english-asset-check.json` | Passed | 108 assets / 104 widgets; includes the translated cosmetic-actor comments |
| `english-source-check.json` | Passed | Authored source, documentation and paths; does not certify arbitrary engine localization |

The current 275 stage checks and 35 formal-flow checks live one directory above
as `stage-checks.json` and `alpha-flow-checks.json`. Their original reports are
retained in Git history. The authoring reports in this directory identify the
source-node preservation assertions and named Alpha-owned function replacements.

During authoring, the F-hold fixture exposed an incomplete execution splice;
all incoming update paths are now connected and the complete flow passed again.
The first language audit found three engine-generated localized comments in
the imported muzzle actor; the comments were translated and the audit repeated.
Timed animation regression originally exhausted its two-second reload during
inspection/capture. Bone sampling and holster/resume now use separate ordinary
reloads, and completion waits use the weapon's actual deadline; capture is an
explicit optional mode. No production reload duration was changed to pass it.

The source `ABP_Unarmed` emits a duplicate `DefaultSlot` runtime notice during
initial pawn creation. It is not a new compiler error; this maintenance does
not modify that template animation Blueprint. The equipped weapons use their
documented pistol/rifle animation classes.

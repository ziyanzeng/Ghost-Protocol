# Tactical observation validation — 2026-11-13

Validated with UE 5.8.2 on macOS, after merging PR #3 with the shop-input fixes.

- **224/224 automated assertions passed:** tactical prototype 30, original enemy/wave revision 48, body regions/navigation 20, combat 40, economy 27, settings/reload 21, modes/recoil 25, shop input 13. Reports are adjacent JSON files.
- **79 saved Blueprints cold-compiled**, zero errors/warnings. No runtime gameplay dependency on GroupBEditor.
- **Both navigation profiles** have complete paths from the ground floor to the sniper platform (34 cm and 68 cm radius); navigation was saved after rebuilding.
- **Real projectile checks:** a front shot subtracts only shield HP; a rear shot subtracts Tank body HP; breaking the shield does not kill/heal the Tank. Projectile Character-cast failure now handles only riot shields, retaining the upstream one-hit guard.
- **Observation lifecycle:** exactly four roles, no replacement waves, one reward per kill, shield/goal cleanup on death and stop, Enter restores four enemies and one pistol with the explicit 150-token observation allowance.
- **Original regression:** ten waves / 185 deaths retain exact reward ledger counts; ordinary map wallet, purchasing, body-region damage, Dash, reload and input lifecycle checks pass.

The first full regression run exposed an outdated test assumption: its recoil compensation input used hard-coded 0.5 sensitivity even though the default is now 0.1. The fixture now reads current SensitivityY. Only that affected suite was rerun; all 25 recoil assertions passed. No recoil gameplay behavior was changed. The user's SaveGame was backed up before tests and restored byte-for-byte afterward.

## Visible standalone check

Launched the updated `Play-Enemy-Lab.command` without the authoring plugin and inspected the rendered game window:

- Teammate HUD shows TACTICAL LAB, ENEMIES 4, invulnerability ON, 150 tokens, pistol 18/18; elevated Sniper and shielded Tank render with their role/state labels.
- E opens the real shop; keyboard Tab/Space buys Rifle, balance changes 150 -> 0, item shows OWNED, rifle equips with 40/40.
- Esc from the shop opens Settings with both sensitivity axes at 0.1; Esc resumes with the shop closed.
- Holding fire visibly fires the rifle and reduces its magazine 40 -> 30; the shield disappears and the Tank body remains visible.
- R/Q followed by Enter returns to four enemies, full pistol, 150 tokens and invulnerability ON.

The demo window was left running for the user's own observation. These visual checks and automated assertions do not constitute acceptance of aim feel, cover quality or balance. Tactical parameters remain prototype starting points. Matthew's test map is a copy of the earlier ring: its geometry is retained and extended, while the old separate ring launcher entry is retired.

The persistent headless authoring editor hit the previously observed shutdown-only error after its scripted quit; completed reports and the separate cold compilation were retained. The subsequent visible standalone session launched and ran normally.

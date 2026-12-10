# Weapon handling and independent typography — December 9, 2026

NewMap PIE fixtures passed: 39 weapon handling checks, 36 ADS/accuracy/muzzle checks, 12 camera-switch checks, 235 typography checks, 22 supply-terminal checks and 88 HUD extent/spacing checks. Eleven affected Blueprints compiled with zero errors and warnings. Reports use explicit fixture currency and isolated enemies; this is not a complete normal-economy playthrough or subjective recoil acceptance.

## Fixed behavior

- AR, MG and SG support-hand IK preserves authored palm orientation instead of twisting with the forearm. Model-specific wrist targets were visually checked in hip fire and ADS. Reloads release support-hand IK.
- ADS durations are PST 0.12 s, AR/SG 0.24 s and MG 0.42 s. Runtime completion measured approximately 0.134 / 0.250 / 0.249 / 0.424 s. Blending uses elapsed game time, so duplicate calls in an input frame cannot accelerate the transition.
- MG hip spread is 7.04 degrees versus 0.448 in ADS; recoil scale is 1.3 versus 0.5, composed with existing upgrades. Other weapons have smaller ADS benefits. Shotgun pellets retain their own sampled directions.
- The camera follows the character capsule, preserving its world transform when reattached. Holster/draw moves arms without moving the eye. Eight real wheel-input switches produced 0 cm camera and player-view displacement; actual pawn translation still moves the camera.
- MG/SG Niagara effects use User.Global Scale (0.035 / 0.055). Component transform scale alone did not reduce the world-space sprites. Side flash, smoke, sparks and the oversized shell emitter are disabled for these first-person effects. Accepted-shot and sustained-MG screenshots show a small muzzle-local flash without obscuring the center.
- Each supply-terminal text location has its own editable DataAsset instance: 115 styles including the drag label. Twelve telemetry rows have independent styles. The isolation fixture temporarily changes only the title style, verifies that all other sizes stay fixed, and restores the title. See ../../SupplyTypography.md.
- HUD columns, icons and rows have more separation. The replacement extent fixture measures nonzero live Slate text dimensions using the same font, then applies Canvas scale at four resolutions. It supersedes the invalid earlier Canvas.GetTextSize report (which returned zero outside DrawHUD).

Native UMG drag/drop/cancel entry points passed with real weapon payloads. Physical pointer-drag acceptance is not claimed. Screenshots show the actual native rendering; no mockup or image editing is used.

Unused vendor showcase maps were removed from game content because they reference intentionally unimported sample assets. The four files remain in the local integration archive; gameplay maps and weapon models are retained.

## Merged-main verification

The fixes were integrated on top of teammate commit 2a03815 (new-map progression and lore). Camera, supply, independent typography and HUD checks were rerun in that exact merged NewMap. The teammate progression fixture passed 13/13: purchase through the E handler, zone-wide opening/spawns, death clue, and retry reset.

Native Computer Use exposed an empty corrupted lore panel overlapping stage status. `integrate_lore_presentation.py` adds a HUD-side adapter: explicit regular Roboto, actual source story text, bounded bottom layout, and hidden feed when empty, expired or shopping. The teammate's locked controller, map and lore assets are unchanged. Nine live lore checks passed, including typewriter text, shop suppression, real-time expiry and the long reveal wrapping to two lines (789 x 44 logical pixels). The updated HUD and terminal compile with zero errors or warnings. Rerun the lore adapter after rebuilding the tactical HUD.

The typography isolation fixture now restores the saved scalar font size explicitly: Unreal's exposed Font structs can alias the same storage. A final assertion verifies every original size was restored, and repeated runs pass. Native Computer Use confirmed the merged shop's scrolled bottom rows and clear stage status. Initial supply communications now address the operator; drag instructions remain in the INTERFACE hint line.

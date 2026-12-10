# Supply terminal, weapon presentation and enemy audio

This update builds on `b62435e` (vertical pursuit and tactical HUD). It preserves the source weapon components, wallet transactions, wave director and protected player controller. `BP_AlphaPlayerController` is not edited.

## Gameplay behavior

- Buying adds a weapon to the owned inventory without replacing either carried slot. Drag an owned card onto slot 1 or 2; dragging a carried gun onto the opposite slot swaps them. Buttons and selected-card 1/2 shortcuts are alternatives. Combat cannot change the loadout.
- 1/2 select a carried slot; Q and the wheel switch those two slots. 3/4 no longer select backpack guns.
- A combat switch lowers the old hands and weapon over 0.16 seconds, then raises the selected assembly over 0.24 seconds. Shooting, reloading and ADS cannot start during this transition.
- Hold RMB to aim, release to return. Reload, sprint, menus and death reject aiming.
- The shop reads actual catalogue prices and typed FText descriptions, player modifiers, per-weapon ammo and per-zone damage. Shotgun damage is labelled per pellet, with maximum pellet total and range falloff.
- Upgrade cards scroll independently; their descriptions, prices and controls have separate regions. The screen uses regular-weight Roboto, translucent panels and subdued blue edge light. The combat HUD uses a 48 pt runtime font cache rendered down to smaller target sizes, with no layered text glow; the arcs provide the glow. Its 76 x 38 logical-unit weapon images reuse Claude's shop textures, with PST / AR / SG / MG labels. The retained shop still owns source wallet callbacks, but its old visual children remain transparent.

## Art and audio provenance

The purchased Ultimate Modular Guns Bundle contributes the SCAL short-barrel rifle, V80 magazine-fed shotgun and A15 drum configuration used in the machine-gun slot. Only required model/material/texture dependencies are included. The vendor package contains rigged models but no animation clips. Mechanical cycle/reload adapters were authored for this project; the existing owned first-person hand animations remain in use. Support-hand IK uses a model grip target and releases the hand during reload. SCAL and A15 have visibly different first-person receiver/handguard/sight profiles.

The user-selected Pistol_001 is imported as an optimized, rigged asset. Its downloaded source did not contain its advertised textures; the integration uses a project-authored dark metal material. The source mesh and processing notes are retained under `SourceArt/Pistol001`.

Claude's package contributes 28 UI textures, 51 mono WAV files and 118 English String Table entries. UI textures use the UI texture group, no mipmaps and no streaming. Preview images and the placeholder SVG are excluded. `SourceArt/ShopAudio` retains the handoff, manifest, text CSV and third-party licence; the weapon icons include Kay Lousberg CC0 art and are not all original Claude artwork.

Enemy footsteps follow actual ground distance, use distinct light/heavy variations and attenuate with distance and occlusion. Swing and impact sounds follow their actual combat callbacks. Same-frame pellet/body/shield events are coalesced; shield break takes priority. Idle/stopped enemies emit no footsteps. Metal footstep variants are imported but are not automatically selected because the current map does not define the required physical surface materials.

## Authoring and verification

All shipped runtime logic is ordinary Blueprint/UMG. `GroupBEditor` is an editor-only authoring/inspection helper, not a runtime requirement. Generate in dependency order: two-slot loadout; modular/pistol presentation; weapon handling; hold aim; shop layout and logic; awareness HUD; enemy audio. Rebuilding the basic slot generator requires rebuilding weapon handling afterward.

Runtime check scripts and retained reports cover source wallet transactions, two-slot ownership, switch timing, four weapon input/reload paths, hit regions, Tank shield break, HUD flows and spatial audio dispatch. Test currency and enemies exist only in temporary NewMap PIE fixtures. A fixture passing is not a claim of a full normal-economy playthrough or of human audio listening.

## Mission Control voice

Verified against the team Summary and Vision Canvas on December 9, 2026: the apparent human soldier is trapped in a malfunctioning military simulation; an unseen intelligence evaluates them, and the eventual revelation is that the soldier is the AI under training. These are narrative premises, not a claim that the full reveal or blackout story events are implemented.

Mission Control addresses the soldier with terse operational communications: contacts, vital signs, requisitions and readiness. UI controls use a separate INTERFACE line; dialogue never tells the player to press a key or describes game stats updating. Death refers to lost telemetry and reconnecting without exposing the AI reveal. No named organization or character backstory is invented.

Validation reports and native-render captures: [December 9 validation](Validation/20261209-supply-presentation/README.md).

Footstep mix update (2026-12-09): SoundClass gain 0.5 -> 1.0, full-volume radius 2 m, total range 25 m, occlusion gain 0.45 -> 0.65. Four real enemy navigation recordings verify nonzero mixer output. See `Docs/Campaign/VALIDATION.md`.

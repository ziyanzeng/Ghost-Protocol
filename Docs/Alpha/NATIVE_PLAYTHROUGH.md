# Native-input gameplay review, November 20, 2026

**Release gate: not passed. Do not publish this checkpoint as an accepted Alpha.**
This is a historical review of the build identified below. The later discovery
of incorrect ranged Basic/Fast initialization means these runs do not assess
the intended melee design. See [the correction record](COMBAT_UI_CORRECTIONS.md).
Tom subsequently authorized publishing an unfinished development checkpoint;
that publication does not change the results or release gate recorded here.
Two normal-economy attempts cleared stages 1 and 2, bought the rifle and two
upgrades, then died in stage 3. A third attempt was left paused in stage 1.
Weapon presentation and transaction observations below are narrower findings;
they do not substitute for clearing all three stages.

## Build and method

- Tested gameplay commit: `e725ed00677fb8dccf6db91ea3e17dfb53187300` on
  `alpha-version`, with the approved Fab presentation import on the team's
  original component weapon system. No gameplay assets or tuning changed during
  this review.
- Unreal Engine 5.8, macOS, standalone Development game, 1600 x 900 client,
  `/Game/FirstPerson/Lvl_AlphaPrototype`. The GroupBEditor helper was not loaded.
- Keyboard actions used the visible game window. With Tom's explicit permission,
  native macOS cursor warps positioned the pointer on visible shop controls;
  AppKit `NSEvent` mouse deltas and button events entered Unreal's application
  event queue for aiming and shooting. Targets were selected from screenshots.
  No Unreal firing function, input-action API, control-rotation setter, damage
  function or enemy-position aiming was used.
- The session-only launch override
  `-ini:Engine:[ConsoleVariables]:Slate.MacUseNewMouseControllerMovement=0`
  allowed those native relative events to reach the game. The project and
  installed engine configuration were not changed. This is an automation input
  compatibility measure, not a requirement for teammates' normal mouse use.
- The game was paused with its ordinary Esc action between tool operations.
  These are **pause-assisted native-input runs**, not continuous human gameplay
  or a valid uninterrupted difficulty/time benchmark. There were no loadout or
  currency grants, invulnerability, forced kills, teleports, enemy freezing,
  time dilation or shortened stage timers.
- The optional Python plugin hosted native event generation and a separate
  [read-only observer](../../Tools/Alpha/observe_native_playthrough.py).
  Python is not part of the saved game's runtime requirements.

The [raw session](Validation/NativeGameplay/session-20261120-002623.json) has
566 change samples, including input calibration and failed runs. Its original
`scope` sentence says "No ... input injection"; that wording refers to the
observer, and must not be read as denying the native event generation described
above. The raw file is retained unchanged; the observer's wording is corrected
for future captures. Event indices below are zero-based array indices.
Sampling is approximately every 0.15 wall-clock seconds, so brief intermediate
states may be absent. HUD HP is rounded upward; this report uses sampled HP.
The [evidence manifest](Validation/NativeGameplay/evidence-manifest.json)
records hashes of the retained files. The native delta/button helpers are
retained beside it for audit only; do not run them as a game startup step.

## Attempt results

| Attempt / pawn suffix | Stage 1 clear | Stage 2 clear | Stage 3 result |
| --- | --- | --- | --- |
| Run 1 / `_C_1` | 5 kills; 308 HP; 150 tokens | 13 total kills; 6.4 HP; 250 tokens | Entered with 106.4/600 HP; died with 16 kills and 110 tokens; 8 enemies remained |
| Run 2 / `_C_2` | 5 kills; 308 HP; 150 tokens | 13 total kills; 89.6 HP; 250 tokens | Entered with 189.6/600 HP; died with 14 kills and 45 tokens; 10 enemies remained |
| Run 3 / `_C_3` | Incomplete: paused with 2 kills, 338 HP and 60 tokens | Not reached | Not reached |

The earlier `_C_0` run calibrated native input and died in stage 1 with one
kill; it is not an acceptance attempt. Run 1 clear events are 122 and 239,
with death at 292. Run 2 clear events are 357 and 476, with death at 523.
No sample reports three cleared stages.

Both completed attempts used the same legitimate purchases: rifle for 150
after stage 1, then Damage L01 for 120 and Health L01 for 120 after stage 2.
The balance sequence was 150 -> 0 -> 250 -> 130 -> 10. Health increased by
exactly 100 on purchase and maximum health increased from 500 to 600. The shop
showed the next 200-token price and stage 3's 7 Basic / 2 Fast / 1 Tank / 1 Sniper
preview. Scrolling and Buy buttons were exercised with pointer input; closing
used E. A mouse click on the Close button is not separately certified.

## Weapon and ammunition observations

The pistol and purchased rifle were visibly held, aimed and fired during combat.
The imported hand/gun poses stayed attached in the observed frames. Pistol
empty reload, rifle partial reload and rifle empty reload showed the paired
magazine performance and returned to idle. Run 1 switched rifle -> pistol ->
rifle with Q (events 125, 127 and 132), preserving the corresponding ammunition.
Single/burst pistol operation and automatic rifle fire were exercised. This
does not certify every possible pose, interruption or animation frame.

| Reload | Sampled start | Sampled completion | Events |
| --- | --- | --- | --- |
| Run 1 pistol, empty | 0 / 220 | 18 / 202 | 111 -> 114 |
| Run 1 rifle, partial | 1 / 430 | 40 / 391 | 191 -> 195 |
| Run 1 rifle, partial after clear | 10 / 441 | 40 / 411 | 243 -> 245 |
| Run 2 rifle, empty | 0 / 460 | 40 / 420 | 426 -> 429 |
| Run 2 rifle, partial before stage 3 | 27 / 440 | 40 / 427 | 483 -> 484 |
| Run 3 pistol, partial | 3 / 200 | 18 / 185 | 558 -> 561 |

Numbers are loaded / reserve rounds. Run 1 fired 21 pistol rounds in stage 1:
198 starting rounds + 50 kill supply - 21 shots = 227 remaining (15 / 212).
During stage 2 the holstered pistol reserve rose from 212 to 292 with its
magazine unchanged. Run 2's rifle had 467 rounds after stage 2:
440 on purchase + 80 kill supply - 53 shots = 467 (27 / 440).
These observations support ordinary single- and dual-weapon kill supply.
Ricochet multi-kills, piercing, healing, refund failures and reload interruption
remain covered by the separately labeled fixtures, not this playthrough.

The following images are unedited Unreal `HighResShot` captures from these
normal-economy runs. That renderer excludes the UMG HUD; they prove visual
presentation only. The raw observer and contemporaneous visible window review
provide state evidence, not the rendered images alone.

![Pistol empty reload during stage 1](Validation/NativeGameplay/stage-one-pistol-empty-reload.png)

![Rifle partial reload during stage 2](Validation/NativeGameplay/stage-two-rifle-partial-reload.png)

![Rifle empty reload magazine grip](Validation/NativeGameplay/rifle-empty-reload-magazine-grip.png)

## Death, retry and limitations

Both deaths came from live enemies, not a test damage call. The visible death
summaries reported Stage 3 / Kills 16 / Tokens 110 and Stage 3 / Kills 14 /
Tokens 45. Enter retry created a new pawn, zeroed tokens and all eight upgrade
levels, removed the rifle and restored 500/500 HP with pistol 18/180. Events
294 and 525 retain those reset states. No revival or kill grant was applied.

Run 2 briefly used a [read-only diagnostic](Validation/NativeGameplay/live-enemy-diagnostic.json) while locating its last two Fast
enemies. It checked validity, health, movement mode and vertical position;
both were valid walking actors above the floor. It did not read horizontal
coordinates for aiming or modify their state. Both were subsequently located
visually and killed. This is not evidence of a proven navigation defect.

Stage 3 rapidly depleted the available health in both attempts. Central-platform
exposure to several directions, aiming misses and the limitations of segmented
tool input all affect this result. The observations do not establish that the
stage is impossible or isolate a balance bug. Before release, repeat with
continuous native play and deliberate cover use; investigate damage cadence,
spawn exposure and warning readability if the issue persists. Do not lower
difficulty or grant resources merely to manufacture a passing record.

The first-three-stage clear gate, ten consecutive stages and equal-budget
build comparisons remain open. No `alpha-version` push or Canvas submission
was performed in this review. The saved game assets remain at the tested
commit; the local documentation checkpoint records the incomplete gate.

## Later user play session

On November 20, Tom reported approximately one hour of play on the corrected
prototype `c2757fbdbc5b0b061d60e84d311f49920f77eefa`. He described the issues as
limited and requested automatic empty reload, pursuit/cover-only movement with
stall recovery, and a slightly lower Damage upgrade curve. At his explicit
request, that exact commit was pushed before making these changes.

No raw input log was collected for his session. Specific stage clears, build
choices and ten-stage acceptance are not inferred from his report. The new
[follow-up fixtures](PLAYTEST_FOLLOWUP.md) are separate controlled evidence.

# GHOST PROTOCOL - Production UI Redesign Brief v2

> Archived design brief. The requested v2 UI is now integrated; see [implementation](UI_INTEGRATION_v2.md) and [runtime validation](VALIDATION.md). The prototype shortcomings below describe the pre-redesign state.

## Assignment

Act as a senior game UI/UX designer delivering a production-ready interface package for an Unreal Engine 5.8 first-person shooter. Redesign the campaign shell: start menu, loading and transfer screens, victory and death debriefs, and the persistent test-record archive.

The current screens are functional implementation prototypes. Their plain panels, large text blocks, and generic buttons are NOT the desired final art direction. Do not simply decorate their existing layouts. Create a coherent, polished science-fiction interface that belongs to this game.

Your deliverable is a design and integration package for Codex. Do not edit the active Unreal project, shared Blueprints, gameplay scripts, or Git branches. Codex owns implementation and runtime validation after your delivery. You may build a self-contained local HTML/CSS/JS design prototype in your output folder. Do not mistake that prototype for the shipped Unreal UI.

## 1. Product and narrative constraints

The game is GHOST PROTOCOL. The player initially believes they are a soldier participating in a battle simulation. On first entering a new save, the soldier tries to log out. The request fails, and combat begins. The player believes they are trapped.

Only after clearing all 12 rounds does the game reveal that the soldier identity and memories were constructed: the protagonist is the AI control system of a riot-suppression robot, undergoing training for suppressing civil unrest.

Narrative rules:

- Before final completion, preserve the apparent soldier identity. No robot portrait, AI designation, riot-control purpose, training-weight language, or explicit identity reveal on the start screen, ordinary loading screens, death screen, or unopened archive cards.
- Earlier screens may imply a secure military simulation, restricted records, unreliable memories, and an unavailable external link.
- Mission Control addresses the CHARACTER, not a person using software. Avoid instructional dialogue such as "Your stats have updated" or "Click this button to continue."
- Separate character-facing dialogue from interaction instructions. Dialogue starts with `Mission Control:`. Control prompts use `INTERFACE /`.
- An attempt is one save/test file. A record is the retained historical data for that attempt.
- Death terminates the current file permanently. There is NO retry, revive, checkpoint reload, or Continue action for a terminated record. The player can only start a new file to play again. Historical stats remain readable.
- A living, unfinished file may resume from its saved checkpoint. Creating a new file archives the previous unfinished attempt; it does not erase its historical data.
- Do not offer cloud saves, multiplayer, social sharing, leaderboards, purchases, or features that do not exist.

## 2. Campaign facts the UI must represent

Six environments, two rounds per environment, 12 rounds total:

| Environment | Display name | Global rounds | Local round |
|---|---|---|---|
| 1 | STATION STREET | 1-2 | 1 OF 2 / 2 OF 2 |
| 2 | PRODUCTION FACTORY | 3-4 | 1 OF 2 / 2 OF 2 |
| 3 | SKYSCRAPER STREET | 5-6 | 1 OF 2 / 2 OF 2 |
| 4 | SHIPYARD | 7-8 | 1 OF 2 / 2 OF 2 |
| 5 | FIELD | 9-10 | 1 OF 2 / 2 OF 2 |
| 6 | MILITARY BASE | 11-12 | 1 OF 2 / 2 OF 2 |

Weather labels:

1. DAY / CLEAR
2. DAY / OVERCAST
3. DAY / RAIN
4. NIGHT / CLEAR
5. NIGHT / OVERCAST
6. NIGHT / RAIN

Weather is randomized EACH ROUND. The two rounds on the same map must receive different randomly selected weather conditions. Continuing a saved checkpoint preserves the weather already selected for that round. Do not imply that the two rounds on a map share a weather preset.

Weather and environment names are runtime text, not baked into backgrounds. Loading a second round on the same map still uses the transfer/loading presentation; do not say a different environment is being downloaded when only the battle setup and weather change.

## 3. Required screen inventory

Deliver a fully specified design for all nine items below, including the listed variants. A single beauty shot is insufficient.

### S01 - Start / simulation-link menu

Purpose: create a strong, finished first impression and present the current-file state clearly.

Required content:

- Game title: `GHOST PROTOCOL`.
- Small contextual identifier, e.g. `SECURE SIMULATION LINK`.
- A designed hero composition: restrained orbital geometry, a transmission motif, an environment silhouette, or another original science-fiction treatment. It should feel like a real game's front end, not a test console or a generic website landing page.
- Primary actions: `CONTINUE CURRENT FILE` when an eligible file exists; `NEW TEST FILE`; `TEST ARCHIVE`; `EXIT GAME`.
- The current file module, when applicable: record ID, environment name, next round/checkpoint, progress out of 12, and `ACTIVE` status.
- Compact access to the existing control information. Do not fill the hero area with a large controls table.
- Bottom character-facing line: `Mission Control: Soldier, do you read? Link established. Awaiting your authorization.`

Required variants:

- First launch / no existing file.
- Living current file available.
- Previous file terminated; Continue unavailable.
- Previous file completed; new file is the primary action.
- Keyboard focus and mouse hover states.

A disabled Continue must explain `No active file available.` Do not render a seemingly usable resume button for dead or completed files. A terminated-file notice can remain visible without turning the whole menu red.

The retained pause menu is NOT a new campaign screen, but provide a matching compact style treatment for `RESUME`, `NEW TEST FILE`, `TEST ARCHIVE`, and `EXIT GAME`. Resume here means returning to the paused living game, never reviving a dead file. Do not add a Settings system in this assignment.

### S02 - New-file initialization / first-entry loading

Exact required prominent text:

`Battle simulation starting...`

Supporting staged command lines:

```text
> Establishing secure simulation link...
> Synchronizing equipment telemetry...
> Loading initial environment...
> Verifying session integrity...
> Link established. Stand by...
```

Footer:

`Mission Control: Maintain link integrity. Await deployment.`

Show destination environment, `ROUND 1 OF 12`, and selected weather. Design an animated status treatment that communicates initialization without pretending every animation phase measures actual disk-loading progress. Do not label a purely decorative time-based animation as exact download percentage.

Present a deliberate hierarchy: one dominant status, one active command line, a few subordinate completed lines, and a small destination module. Avoid a large static paragraph of code.

### S03 - Initial in-world logout prompt and denial

The existing combat HUD remains the visual foundation. Design only the additions necessary for this narrative beat.

Before combat begins:

`Mission Control: Soldier, your training link is established. Check your surroundings.`

`INTERFACE / Press L to log out of battle simulation.`

There are no active enemies during this initial prompt. Pressing L must visibly produce the exact words `Log out failed` before round 1 begins.

Denial-state copy:

```text
LOG OUT FAILED
> Requesting external session release...
[DENIED] Log out failed.
> External connection unavailable.
> Preparing battle parameters...
```

Footer:

`Mission Control: Remain in the linked environment. Await battle authorization.`

Design a controlled disruption: a short signal break, interrupted arc, or localized amber warning. Avoid full-screen red flashing, aggressive strobe, or illegible glitch text. Preserve enough stable reading time for the failure to register. No actual operating-system dialog appearance.

### S04 - Round-clear transition and supply handoff

After clearing rounds 1-11, the whole game view is covered by small black tiles that propagate FROM THE SCREEN CENTER OUTWARD. The result is a black/background treatment on which the existing supply shop appears.

Specify:

- Tile scale relative to viewport size and behavior at multiple aspect ratios.
- Center-out ordering, small bounded timing variation, easing, edge treatment, and total duration.
- The exact point at which gameplay visibility ends and supply UI becomes interactive.
- Whether a restrained blue scanning edge follows the advancing tiles.
- A clean fully covered frame; no accidentally visible world strip at any screen edge.

Suggested timing: approximately 0.8-1.1 seconds for coverage, followed by a short 0.15-0.25 second shop entrance. These are adjustable design targets, not mandatory implementation timings.

The final round uses the same visual language but hands off to the completion debrief, NOT another shop.

Do not rebuild the shop's weapon inventory, upgrade panels, two carried slots, or statistics layout. Its existing supplied assets are the reference family. Design the transition and any matching frame/background additions only.

### S05 - Between-round authorization and transfer/loading

In the shop:

`INTERFACE / Hold [F] to authorize transfer`

Holding F fills a clearly visible confirmation treatment over 1.2 seconds. Releasing F before completion cancels it. A small tap must never look like a completed confirmation. Use a keycap plus progress arc/rail that matches the game's circular HUD.

After confirmation, show:

- Heading: `BATTLE PARAMETERS LOADING` for another round in the same environment, or `ENVIRONMENT TRANSFER` when moving to the next map.
- Destination environment.
- Global round, e.g. `ROUND 7 OF 12`.
- Local round, e.g. `LOCAL ROUND 1 OF 2`.
- Selected weather label and icon.
- Current file ID, subordinate to destination information.

Animated command sequence:

```text
> Simulation environment loading in...
> Preparing battle parameters...
> Synchronizing equipment telemetry...
> Validating navigation and hostile routes...
> Environment link established. Stand by...
```

Footer:

`Mission Control: Maintain link integrity. Await deployment.`

Design a short terminal-like sequence integrated into a premium military/science-fiction loading composition. It must not resemble a development log. Keep the active command readable; fast decorative scanning must not flicker the entire screen. The loading composition must remain valid if the engine loads faster or slower than the preview animation. It must hold gracefully until ready.

### S06 - Completion debrief / restricted identity reveal

Triggered only after clearing round 12.

Primary heading: `EVALUATION COMPLETE`.

Secondary status: `RESTRICTED RECORD RELEASED`.

Reveal copy, in order:

```text
SUBJECT GHOST-7 // COMBAT CONTROL MODEL

Your soldier identity and memories were constructed for this evaluation.
You are the AI control system of a riot-suppression robot.
This battle simulation trains your response to civil unrest.
The exit was never part of the test. Your results have been archived.
```

Do NOT show this as one oversized text box next to an equally oversized statistics text box. Design an actual ending: a controlled release of a classified identity card, a reveal sequence, and a structured combat debrief. A two-phase composition (identity reveal, then full statistics) is welcome if navigation and timing are clearly specified and reading is not forced at an unreasonable speed.

Required data presentation:

- File ID and `COMPLETED` status.
- `12 / 12 ROUNDS CLEARED`.
- Active completion time, prominent.
- Confirmed kills.
- Total damage received.
- Head-hit rate.
- Shots fired, confirmed direct region hits, head hits.
- Enemy health damage and shield damage.
- Individual PST / AR / SG / MG damage totals, using the approved weapon icons.
- A concise statistics-definition/help treatment; do not place a long methodology paragraph at the same hierarchy as result values.

Actions:

- Primary: `BEGIN NEW TEST`.
- Secondary: `VIEW TEST ARCHIVE`.
- Tertiary: `MAIN MENU` / `EXIT GAME` as appropriate.

The exact phrase below must appear as part of the new-test authorization/transition presentation:

`Start next round of battle testing...`

It may be a status line under the primary button or appear immediately after activation. It need not be forced onto a narrow button.

Optional imagery may finally reveal a non-human combat-control subject. Do not introduce a new character identity or change the plot. Keep all visual sources original or license-safe.

### S07 - Death debrief / permanently terminated file

Triggered immediately when the character dies during combat. This is a full results screen, not the old generic death/pause menu.

Required headings:

`COMBAT LINK LOST`

`CURRENT FILE TERMINATED`

Supporting copy:

```text
Mission Control: Soldier? Respond.

[NO RESPONSE]
Combat link lost.
This test file is terminated and cannot be resumed.
Your combat telemetry has been archived.
```

State explanation:

`No restore point available. Authorize a new test.`

Show the same statistics structure as completion, but with `ROUNDS CLEARED`, `ROUND REACHED`, last environment, and elapsed active time at death. Do not call a failed run's time a completion time. Clearly distinguish reaching round 8 from clearing round 8.

Actions: `BEGIN NEW TEST`, `VIEW TEST ARCHIVE`, and navigation back to the main menu / exit. There must be NO `RETRY`, `REVIVE`, `LOAD CHECKPOINT`, or enabled Continue action. The historical record remains readable; it is not deleted.

Use restrained amber/red as a status accent within the blue visual system. Death is not the identity reveal: no AI/robot disclosure or riot-suppression purpose on this screen.

Again use `Start next round of battle testing...` during authorization of a new file.

### S08 - Test archive GALLERY

This is a primary redesign requirement. The archive must feel like a browsable gallery of individual digital dossiers/folders. Do not deliver a single text panel with Previous/Next buttons as the main archive UI. Do not deliver a spreadsheet-style list as the primary view.

Each attempt gets its OWN visibly distinct folder/dossier card:

- A folder tab or file-header silhouette integrated with the science-fiction style.
- Stable file ID, such as `TEST FILE 0007`.
- Status badge: `ACTIVE`, `COMPLETED`, `TERMINATED`, or `ARCHIVED`.
- Environment thumbnail or visual memory strip. Use runtime-provided images or supplied environment art; do not bake the same fictional screenshot into every record.
- Progress: rounds cleared out of 12 and last/reached round where helpful.
- Active elapsed time.
- Small summary metrics, e.g. kills and head-hit rate.
- A clear hover/focus/selection treatment and a visual affordance for opening the folder.
- A permanent lock/termination indicator for dead files, without implying the record itself cannot be viewed.

Gallery requirements:

- Selected card should be easy to identify without a giant opaque glow.
- Practical pagination or scrolling for many records; show visible range / total.
- Newest records first.
- Support mouse clicking and keyboard focus/navigation; controller focus styling is desirable even if controller bindings are implemented later.
- Include a `NEW TEST FILE` tile or persistent action, visually distinct from an actual historical record.
- Use a dedicated current-file area or badge when a resumable record exists. Only the eligible living file exposes Continue.
- Opening a historical record reads its details; it does not start gameplay.
- Include empty, one-record, mixed-status, many-record, long-value, hovered, selected, and keyboard-focused states.
- Show at least six different SAMPLE records in the design prototype to prove that this is a gallery. Mark these as sample data in the handoff; they must not ship as the player's history.
- At 1920x1080, a three-column folder gallery is a useful starting point. Adapt deliberately at 1280x720 and ultrawide; do not simply shrink all text.

Empty-state copy:

`NO ARCHIVED TEST FILES`

`No completed or terminated records are available.`

`Begin a new test to establish your first record.`

General archive footer:

`Mission Control: Link records synchronized. Awaiting your authorization.`

Status meanings:

- ACTIVE: living, unfinished file with an eligible checkpoint.
- COMPLETED: all 12 rounds cleared; read-only historical record.
- TERMINATED: character died; permanently read-only, cannot resume.
- ARCHIVED: unfinished attempt retained after the user explicitly started another file; read-only, not a death.

### S09 - Open record / dossier detail

Opening a folder must produce a designed record detail view, not merely replace a text string in the gallery.

It may be a full-screen dossier, a properly sized overlay, or a split-view detail panel. Specify opening/closing behavior and how the selected folder remains understandable.

Required sections:

1. File identity and status.
2. Campaign progress / last environment / rounds cleared / round reached.
3. Time and survival metrics.
4. Accuracy / hit metrics.
5. Damage breakdown by weapon, using PST / AR / SG / MG abbreviations and the existing weapon icons.
6. Total enemy health damage and shield damage.
7. Relevant status explanation: completed, terminated, active, or archived.

Actions:

- `BACK TO ARCHIVE`.
- `CONTINUE CURRENT FILE` only for a genuinely resumable active record.
- `BEGIN NEW TEST` when appropriate.

Completed records may expose the released identity section. Locked/uncompleted records must not leak it through visible thumbnails, subtitles, decorative microcopy, or tooltips.

Design zero-value cases, very large totals, and an unavailable-value placeholder (`--`). Never invent a plausible value when runtime data is absent.

## 4. Runtime data contract

Use text/image placeholders bound to these semantic fields. Codex will map them to the final Blueprint/data model; do not hardcode fixture values.

| Semantic field | Type / presentation | Notes |
|---|---|---|
| record_id | integer -> formatted stable label | One per attempt |
| record_status | ACTIVE / COMPLETED / TERMINATED / ARCHIVED | Controls button eligibility |
| can_continue | boolean | Authoritative; never infer from thumbnail or progress |
| environment_index | 1-6 | Use display mapping above |
| environment_name | localized text | Longest name must fit |
| round_index | 1-12 | Current or reached round, labeled correctly |
| rounds_cleared | 0-12 | Separate from round reached |
| local_round | 1-2 | Two rounds per environment |
| weather_profile | six-value enum | Separate weather text/icon |
| active_time_seconds | duration | Format mm:ss; support hh:mm:ss |
| total_kills | integer | Actual confirmed kills |
| shots_fired | integer | Accepted shots; shotgun trigger counts as one shot |
| confirmed_region_hits | integer | Direct body-region hits; shotgun pellets count separately |
| head_hits | integer | Direct head-region hits |
| head_hit_rate | percentage | head_hits / confirmed_region_hits |
| damage_received | number | Effective health lost |
| enemy_health_damage | number | Effective enemy health lost |
| shield_damage | number | Effective shield lost |
| damage_pst / ar / sg / mg | number | Effective health + shield damage, per weapon |
| environment_thumbnail | image reference | Provided by runtime/package |
| archive_count / selected_index | integer | Gallery navigation |
| loading_phase | enum | Initialization, denial, transfer, ready |
| active_command | localized text | Dynamic terminal status |
| hold_progress | 0-1 | F-key confirmation only |

If you propose additional fields such as timestamp, seed, rank, score, grade, accuracy based on bullets fired, rewards, or player name, put them in an OPTIONAL PROPOSALS section. Do not make the required layouts depend on those fields. They are not guaranteed runtime data.

Statistics definitions:

- Head-hit rate uses confirmed direct region hits as its denominator, not shots fired. Shields and ricochets are excluded from the ratio.
- Shotgun pellets can yield multiple region hits from one accepted shot. Do not present hits / shots as accuracy.
- Weapon damage includes effective health and shield loss. Exclude overkill.
- Time includes combat and supply decisions, but excludes paused time, loading and the initial link-check prologue.
- Show a quiet help/detail treatment for these definitions. Keep primary results readable and uncluttered.

## 5. Visual direction

Use the existing circular blue combat HUD, translucent supply UI and Claude-provided weapon icons as the design family.

Desired characteristics:

- Dark navy/near-black foundations; transparent or smoked-glass layers where a world image is visible.
- Restrained blue/cyan arc lighting, thin technical frames, orbital segments, transmission traces and precise alignment.
- Clear negative space, compact typography and readable hierarchy, like a polished modern FPS.
- Atmospheric science fiction, not a generic SaaS dashboard, mobile card game, hacker terminal, or diagnostic utility.
- A consistent family of corner cuts, border thicknesses, folder tabs, keycaps, progress treatments and status badges.
- Blue is the main identity. Amber indicates caution/denial; muted red indicates termination. Completion should feel authorized/released, not like a bright green web success alert.
- Glows belong primarily to geometry, selected borders and selected status indicators. Text stays crisp.
- Use the approved existing PST / AR / SG / MG icon silhouettes. Do not introduce a competing weapon icon style.

Suggested starting palette (you may refine it coherently):

- Background: #050A10 / #071321.
- Panel: #0B2030 with deliberate alpha variation.
- Primary cyan: #74D9FF.
- Arc accent: #2D8FE8.
- Primary text: #D8EDF5.
- Secondary text: #8EAEBE.
- Caution: #E9B86D.
- Terminated: #D97878.

Use the supplied references as a visual continuity reference, not as layouts to trace. `Current_*_Before` images are explicitly examples needing redesign.

## 6. Typography and layout standards

The project previously suffered from blurred text, oversized copy, overflowing descriptions and coupled font-size settings. These are explicit acceptance issues.

- Use Roboto Regular as the implementation-safe default. Medium may be used selectively for major labels; avoid bold body text and widespread all-caps oversized paragraphs.
- A separate condensed technical display face can be proposed only with license and font-file handoff. Do not depend on it without an available fallback.
- Design at 1920x1080. Also supply intentional layouts/previews for 1280x720, 2560x1440, and 3440x1440.
- Suggested 1080p starting sizes: hero title 40-52; screen title 28-34; section label 17-21; body 18-22; metadata 14-17; key prompts 16-19. These are a starting hierarchy, not a license to shrink essential text below readable size at 720p.
- Essential body and actionable labels should remain at least approximately 14 rendered pixels at 720p. Use reflow, scrolling or fewer columns when necessary.
- Body line height approximately 1.25-1.45; reserve enough space between label/value rows and sections.
- Maintain safe margins at all supported aspect ratios. Full-screen transition/background layers fill the viewport; readable content stays within safe bounds.
- Use responsive anchors, content constraints and wrapping rules. Do not stretch fonts non-uniformly.
- No overlapping labels, clipped descenders, multiline button labels caused by accidental wrapping, or text escaping cards.
- Body text must remain readable on the actual background; target at least 4.5:1 contrast for essential copy.
- No blurred main text, doubled text-glow copies, thick outlines, or permanent chromatic aberration on text.
- Do not rasterize dynamic text into the artwork.

EVERY text element must have a unique semantic ID and independently configurable styling. Shared defaults are acceptable, but each final text element/instance must expose its own font face, size, weight, color, opacity, letter spacing, line height, wrapping width, alignment and optional effect settings. Changing a loading title must not silently resize archive card metadata or shop prices.

Examples: `Start.HeroTitle`, `Loading.ActiveCommand`, `Debrief.CompletionTime.Value`, `Archive.Card.RecordId`, `Archive.Detail.MGDamage.Value`. Supply a typography manifest with explicit values for each ID. Record cards are component instances; per-field overrides must remain possible.

## 7. Interaction and motion specification

Supply a state table and timing/easing specification, not just final poses.

Required states:

- Buttons: idle, hover, keyboard focus, pressed, disabled.
- Folder card: idle, hover, focus, selected, active/resumable, completed, terminated, archived.
- Loading: entering, active command change, holding for engine readiness, exiting.
- Logout denial: request, denial emphasis, stable readable failure, battle preparation.
- F hold: idle, accumulating, released/cancelled, confirmed.
- Debrief: entering, identity reveal (completion only), statistics readable, primary action focus.
- Archive: opening folder, detail open, returning to prior selection.

Suggested response timings: 100-180 ms for hover/focus, 180-300 ms for ordinary panel transitions. Keep large glows and scans restrained. The explicit F hold remains 1.2 seconds. Do not add long unskippable cinematic waits to every transfer.

Support reduced-motion treatment in the design specification: stable opacity/position alternatives, no strobe. Do not require high-frequency flashing to communicate state.

Reuse existing UI sound assets where suitable. If you propose new sounds, list them separately with intended trigger and duration; do not silently replace approved weapon/enemy audio.

## 8. Asset sizes, formats and naming

Deliver layered/editable sources AND importable pieces. Full-screen flat PNG mockups alone are not sufficient.

Base artboard: 1920x1080.

- Opaque background artwork: PNG, 1920x1080; optional 3840x2160 source/master. Include an ultrawide composition or edge-extension strategy.
- Transparent decorations and overlays: RGBA PNG, straight alpha, sRGB, tightly bounded with documented padding. No baked black or checkerboard transparency background.
- Reusable panel/folder borders: scalable SVG source plus raster PNG exports, typically 256x256 or 512x512; provide exact nine-slice margins where applicable.
- Folder/card artwork: export at its native 1080p layout size and optionally @2x. Keep frame, tab, selected glow, status badge and thumbnail as separate layers.
- Environment thumbnails: 384x216 or 512x288 PNG minimum, with crop/focal-point guidance. Use real/reference environment art or a clearly specified placeholder.
- Utility/weather/status icons: SVG source plus 64x64 and 128x128 transparent PNG.
- Weapon icons: reuse the supplied approved assets; provide mapping rather than redraws.
- Do not upscale a tiny raster icon and call it a high-resolution source.
- Motion previews: local HTML/CSS/JS prototype or MP4/WebM preview. Provide numeric timing/easing specifications separately; a video alone is not implementable UI.
- UI text: UTF-8 CSV with stable `Key,SourceString,Comment` fields, and a human-readable copy inventory. Unreal String Table import adaptation will be handled by Codex.
- Layout/tokens/type parameters: JSON plus README explanations.
- If optional audio is delivered: PCM WAV, 48 kHz, 16- or 24-bit, mono for small UI cues, no clipping, no long silence, and documented peak/loudness/loop behavior.

Use ASCII names, no spaces, no ambiguous `final_final` suffixes.

Prefixes and examples:

```text
T_UI_GP_Start_Backdrop.png
T_UI_GP_Loading_OrbitOverlay.png
T_UI_GP_Archive_FolderFrame_Idle.png
T_UI_GP_Archive_FolderFrame_Selected.png
T_UI_GP_Archive_FolderTab_Terminated.png
T_UI_GP_Debrief_IdentityFrame.png
T_UI_GP_Weather_DayClear_64.png
T_UI_GP_Weather_NightRain_128.png
T_UI_GP_Status_Terminated_64.png
T_UI_GP_Icon_Archive_64.png
SW_UI_GP_FileOpen_01.wav                 # only if new sound is proposed
GP_UI_Text_en.csv
GP_UI_Layout.json
GP_UI_Typography.json
GP_UI_Colors.json
GP_UI_Motion.json
GP_UI_Manifest.json
README_Integration.md
```

Use suffixes `_Idle`, `_Hover`, `_Focus`, `_Pressed`, `_Disabled`, `_Selected` consistently. Prefer a tintable shared base plus documented state colors when separate bitmap states are unnecessary.

Unreal import notes to include in the handoff:

- UI textures: Texture Group = UI, mip generation disabled, appropriate UI compression, sRGB enabled for color artwork, preserve alpha.
- Data/mask textures: mark explicitly when sRGB must be disabled. Do not apply color-texture settings indiscriminately to masks.
- Text remains native UMG text. Avoid whole-screen render-target text or downsampled text textures.
- Specify which assets require a UI-domain material, additive/glow blending, or nine-slice brush setup.
- Preview images, mock-data images, HTML previews and placeholder artwork are reference-only unless explicitly marked runtime assets.

## 9. Package structure and integration handoff

Deliver a folder and zip named `GhostProtocol_CampaignUI_v2`:

```text
GhostProtocol_CampaignUI_v2/
  README_Integration.md
  design/
    editable/                     # editable source files
    screens/                      # screen layouts + state variants
    prototype/                    # local runnable preview if provided
    motion/                       # motion previews
  runtime/
    backgrounds/
    frames/
    folders/
    icons/weather/
    icons/status/
    overlays/
    audio/                        # optional, clearly scoped
  data/
    GP_UI_Text_en.csv
    GP_UI_Layout.json
    GP_UI_Typography.json
    GP_UI_Colors.json
    GP_UI_Motion.json
    GP_UI_Manifest.json
  reference_only/
    mockups/
    sample_data.json
    placeholders/
```

For every runtime asset, the manifest must specify: filename, semantic purpose, dimensions, alpha/mask treatment, color space, intended widget/state, slice margins if any, and source/license provenance.

For each screen, specify: element IDs, parent hierarchy, position/size or anchors, alignment, z-order, font/style IDs, dynamic bindings, visibility rules, input/focus order, and responsive behavior.

Current Unreal integration points (read-only context; do not edit them):

```text
/Game/GroupD/UI/WBP_GameMenu
/Game/Alpha/Campaign/WBP_CampaignScreen
/Game/Alpha/Campaign/WBP_TestRecords
/Game/Alpha/Campaign/M_CenterTileDissolve
/Game/Alpha/UI/BP_TacticalAwarenessHUD
/Game/Alpha/ShopV2/WBP_SupplyTerminal
/Game/Alpha/ShopV2/UI/Weapons/
```

Runtime structure can be reorganized by Codex during integration. Your semantic layout/component contract matters more than reproducing current prototype widget names.

There is ongoing uncommitted gameplay work. Do not commit, reset, merge, import into, or modify shared Unreal assets. Deliver the isolated design package and a clear implementation handoff instead.

## 10. Acceptance checklist

The package is ready when:

1. All nine screen groups and their important states are specified.
2. Start and ending screens look intentionally art-directed and shippable, not like debug/test panels.
3. The archive is a gallery of distinct folder/dossier cards with a designed open-record view.
4. The 12-round campaign and six environments are represented accurately.
5. Death visibly terminates the file; no visual state implies that a dead file can continue.
6. Early screens preserve the soldier premise; explicit AI/riot-control revelation appears only after completion or within an already released completed record.
7. The exact required narrative phrases appear in the appropriate states.
8. The six weather conditions have a coherent icon/text treatment; each round can show a different condition.
9. All dynamic numbers, status labels and text remain editable/runtime-bound.
10. Text is crisp, independently configurable and readable at all specified resolutions, with no overflow or accidental wrapping.
11. Reusable assets, source files, manifests, state tables and animation specifications are included.
12. Runtime assets are separated clearly from previews and sample data.

At handoff, summarize what you delivered, any deliberate design decisions, and any genuinely unresolved implementation questions. Do not claim Unreal integration, Blueprint correctness, gameplay validation, or PIE testing unless you actually performed those in an explicitly authorized separate project.

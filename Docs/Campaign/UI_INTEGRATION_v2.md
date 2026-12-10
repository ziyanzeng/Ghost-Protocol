# Campaign UI v2 — native Unreal integration

Source: `GhostProtocol_CampaignUI_v2`, delivered 2026-12-09. The original handoff folder is unchanged. Only runtime PNGs, source SVGs, design data and integration documentation are copied into `SourceArt/CampaignUI_v2`. Preview sheets, HTML, sample records and placeholder thumbnails are not runtime assets.

## Imported and implemented

- 123 PNG textures: UI texture group, no mipmaps, nonstreaming, appropriate sRGB/mask settings. Actual CSV contains 321 unique strings; typography contains 367 IDs. The handoff's “367 strings” description refers to the typography count.
- Native UMG start/continue/new-file confirmation, pause/controls, initial loading, logout denial, center-out tile dissolution, supply hold indicator and transfer, completion reveal/debrief, permanent-death debrief, folder gallery and record dossier.
- Every text element has a unique widget and independent normal/compact `SlateFontInfo` parameters. Folder cards are separate widget instances. Roboto Regular/Medium text has no blurred glow or baked lettering; decorative art carries the glow.
- Numeric fields use real UMG GridPanel rows with separate label and value SizeBoxes, shared row height and vertical centering. Each TextBlock retains its own independent font parameter. Dossier, result/death, loading destination and supply telemetry no longer depend on separately guessed Y offsets or multiline stat paragraphs. Layout rebuilds preserve existing per-text font overrides by default.
- Layouts use 1920×1080, 1600×900 compact, and 2580×1080 ultrawide logical canvases. Uniform scaling preserves fonts and icons. Ultrawide applies above 2.3:1, avoiding unnecessarily tiny fonts in a 1920×900 preview window.
- Archive cards have real current/historical bindings, selected/hover/status states, page controls and keyboard navigation. Dossiers expose per-weapon totals, damage, time and hit statistics. Durations over an hour use HH:MM:SS.
- Historical records use parallel typed arrays in SaveGame v2. Older text-only records retain their original telemetry in a scrollable area; unavailable structured values show `--`, not fabricated zeroes. `can_continue` is authoritative. Read-only dossiers hide Continue entirely.

## User-selected thumbnail style

The gallery and dossier use the exact six existing tactical overview textures, with preserved square aspect, instead of perspective environment captures. These match the in-game minimaps. `M_TacticalThumbnail` displays RGB with opacity 1 because NewMap's old SceneCapture output has a zero alpha channel; the map artwork itself is unchanged. Generated perspective captures are excluded from the shipping integration.

## Narrative and flow

Mission Control addresses the soldier. Early screens contain no explicit identity revelation; the initial terminal's only memory hint is `> Model injected memory status: STABLE`. Completion reveals `Battle simulation completed...` and the instance greeting, with a deterministic `Instance-020` plus seven-digit record ID. No timestamps are fabricated. `EVALUATION COMPLETE` is the subsequent telemetry heading.

A new file loads the initial environment, offers L to log out, denies logout, and authorizes round one. Each clear dissolves the scene to black then automatically opens supply. E and shop Close are retired; Esc only cancels drag in supply. F must be held continuously for 1.2 seconds, with release resetting authoritative progress. Decorative ring drain does not restore prior held time. Each transfer waits for the expected world, player equipment, both navigation readiness and saved weather, with a minimum cinematic duration. Death permanently archives the file; only a new file permits further play.

## Validation boundaries

See `VALIDATION.md` and the JSON reports in `Docs/Campaign/Validation`. The handoff's browser prototype checks are not Unreal acceptance. Native UI checks use actual UMG instances and text desired sizes. Synthetic long-value UI fixtures are not player results; they are never saved. Campaign route tests accelerate combat through real damage calls and fixture currency; they do not establish difficulty balance.

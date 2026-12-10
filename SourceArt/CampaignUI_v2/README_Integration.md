# GHOST PROTOCOL — Campaign UI v2: integration handoff

This is an isolated design and integration package for the campaign shell (start/pause, loading, logout denial, tile transition, hold-F transfer, completion and death debriefs, test archive, record dossier).

**Scope and status.**
- Nothing in this package has been imported into Unreal.
- No Blueprint was edited, and no PIE or gameplay test was run.
- The Unreal project was only read for reference: docs, overview renders, the engine font folder and the approved weapon icons.
- The HTML/CSS/JS prototype is **reference only**. It shows layout, states and motion. It is not runtime UI.

---

## 1. Package map

| Path | What it is | Runtime? |
|---|---|---|
| `runtime/backgrounds/` | Opaque 1920x1080 backdrops, plus `_Ultrawide` 3440x1440 versions | yes |
| `runtime/frames/` | Tintable white frame pieces: panel, button, badge, keycap, focus brackets, hold ring + mask, identity frame, seal | yes |
| `runtime/folders/` | Archive folder frames (5 states), tabs (4 statuses), selected glow, new-file tile, terminated hatch, dossier sheet. All at 1x, frames and tabs also @2x | yes |
| `runtime/icons/{weather,status,utility}/` | 64 and 128 px transparent PNGs | yes |
| `runtime/overlays/` | Orbit rings, loading orbit, spinner, signal break, flatline, subject glyph, vignette, masks | yes |
| `runtime/audio/` | Empty on purpose. No new audio was made; see §7 | — |
| `data/GP_UI_Text_en.csv` | Every string: `Key,SourceString,Comment`, UTF-8, one key per text element | yes |
| `data/GP_UI_Typography.json` | Per-ID text style: font file, size at 1080 and compact, rendered px per resolution, colour token, tracking (em and UMG ×1000), line height, wrap, align, binding | yes |
| `data/GP_UI_Colors.json` | Palette tokens, plus state tints for buttons and folder cards | yes |
| `data/GP_UI_Layout.json` | Per screen: element IDs, parent group, z-order, anchors/offsets/sizes at 1080, compact and ultra, bindings, visibility rules, focus order, data contract, optional proposals | yes |
| `data/GP_UI_Motion.json` | State tables, timings and easing, tile-material parameters, hold-F, reveal, reduced-motion rules, audio mapping | yes |
| `data/GP_UI_Manifest.json` | All 123 runtime PNGs: purpose, size, alpha/mask treatment, colour space, widget/state, nine-slice margins, provenance | yes |
| `design/editable/svg/**` | Layered SVG source for every runtime PNG. 4K masters are in `design/editable/masters/` | source |
| `design/editable/tools/*.py` | Generators: `registry.py` (copy and type source of truth), `gen_assets.py`, `gen_data.py`, `gen_layout.py`, `gen_motion_manifest.py`, `gen_docs.py`, `render.py`, `check.py` | source |
| `design/screens/S0x_*/` | 1920x1080 previews per state, plus `SPEC.md` per screen. `COPY_INVENTORY.md` is the readable copy list | reference |
| `design/prototype/index.html` | Runnable prototype. Open it in Chrome | reference |
| `design/motion/` | Filmstrip frames and contact sheets: tiles, init, transfer, reveal, logout, hold-F | reference |
| `reference_only/mockups/<size>/` | Previews at 1280x720, 2560x1440 and 3440x1440 | reference |
| `reference_only/sample_data.json` | **SAMPLE DATA**: 14 records, plus long and zero fixtures | reference |
| `reference_only/placeholders/env_thumbnails/` | **PLACEHOLDER** environment thumbnails E1–E6, at 512x288 and 384x216 | reference |
| `reference_only/SELF_CHECK.{json,md}` | Automated audit results | reference |

To regenerate everything, run from `design/editable/tools`:

```bash
python3 gen_assets.py && python3 render.py assets && python3 gen_data.py && python3 build_css.py && python3 gen_sample.py && python3 gen_states.py && python3 render.py previews && python3 render.py motion && python3 gen_layout.py && python3 gen_motion_manifest.py && python3 gen_docs.py && python3 check.py
```

These scripts need headless Google Chrome and Python 3. The thumbnail placeholders were made with Blender's Python.

## 2. Prototype

Open `design/prototype/index.html` in Chrome. The toolbar selects any state.
- **Play** runs the live demos: init and transfer loading (they wait on **Engine ready**), the logout sequence, the tile transition and the reveal. In the S05 hold states, holding **F** drives the real 1.2 s hold.
- In the archive, the arrow keys move, Enter or double-click opens a record, and Esc goes back.

URL parameters:
- `screen`, `state`, `t` (tile time) and `stage` select what is shown;
- `capture=1` hides the toolbar and freezes motion;
- `audit=1` and `measure=1` emit self-check and layout JSON;
- `vw`/`vh` force the viewport size.

## 3. Scaling, breakpoints, text

- **DPI curve, shortest side:** 720 → 0.8, 1080 → 1.0, 1440 → 1.333, 2160 → 2.0. This matches the UMG default "Shortest Side" rule. All layout numbers are logical units at that scale.
- **Compact** applies when logical height < 1000 (1280x720 → 1600x900 logical). It changes the archive grid to 2x2 with horizontal cards, tightens the debrief columns, and swaps text sizes to `size_compact_logical`. Every essential string is ≥ 18 logical units, so it renders at ≥ 14.4 px at 720p.
- **Ultra** applies when logical aspect > 2.05 (3440x1440 → 2580x1080). It switches to the `_Ultrawide` backdrops and an 8-card (4x2) archive page. Content stays inside a max width of 2400; side regions get backdrop only.
- **Text is native UMG text** in Roboto Regular, Medium and Light. Roboto ships with the engine under Apache-2.0; a copy is in `design/prototype/fonts/` for the preview only.
  - Do not bake text into textures. None of the PNGs contain words; badges, seals and keycaps are blank shapes.
  - UMG letter spacing = `letter_spacing_em × 1000` (`umg_letter_spacing` in the Typography JSON).
- **Text IDs:** every visible string has its own ID in all of CSV, Typography and Layout (367 IDs, all unique). Size, colour and tracking can be tuned per element without touching others.

## 4. Unreal import notes

| Asset class | Settings |
|---|---|
| Colour UI art (frames, folders, icons, overlays, backdrops) | Texture Group **UI**, Mip Gen **NoMipmaps**, Compression **UserInterface2D (RGBA)**, **sRGB on**, Never Stream, straight alpha preserved |
| Data masks: `HoldRing_AngleMask`, `Mask_Scanlines`, `Thumbnail_Mask` | **sRGB off**, Compression **Masks** or **Grayscale**, NoMipmaps. Sample R |
| Backdrops | Opaque; alpha may be stripped |

**Nine-slice brushes.** Set Draw As = Box, with margins in px of the 1x texture; the manifest gives @2x values separately.

| Asset | Margins |
|---|---|
| `Archive_FolderFrame_*` | T 52, R 20, B 20, L 320 (the left margin protects the tab silhouette) |
| `Archive_DossierSheet` | T 56, R 24, B 24, L 240 |
| `Debrief_IdentityFrame` | 64 |
| `Frame_Panel_*` | 24 |
| `Frame_Button_Fill` | 16 (`Frame_Button_Border`: Draw As Border, 16) |
| `Badge_*` | 10 |
| `Keycap` | 12 (`Keycap_128`: 24) |

UMG Box margins are normalised: divide by the texture size.

**Tinting.** Frames, folders, icons and overlays are white. Tint them through Brush Tint, using `GP_UI_Colors.json` tokens and `state_tints`. Exceptions:
- the identity frame has release blue baked in;
- the folder frames have their state fill baked in, so per-state art reads correctly without a material.

**Additive or glow.** `FolderSelectedGlow`, the Orbit rings, `Start_OrbitHero` and `Loading_OrbitOverlay` look best through a UI material with additive blend. A translucent brush at about 0.85 opacity is an acceptable fallback.

**Hold-F ring material** (UI domain, translucent):

```
mask   = Tex(HoldRing_AngleMask).r     // 0 at 12 o'clock, increasing clockwise to 1
fill   = Tex(HoldRing_Fill).a * step(mask, HoldProgress)
out    = lerp(Track, FillColor, fill)  // FillColor = arc, then release on confirm
```

`HoldProgress` is time held / 1.2 s. Releasing drains it to 0 over 0.25 s. The states are listed in `GP_UI_Motion.json › hold_f`.

**`M_CenterTileDissolve` parameter spec** (from `GP_UI_Motion.json › tile_transition`):

| Parameter | Value |
|---|---|
| TileRows | 36 (tile size = viewport height / 36, square tiles) |
| Spread | 0.78 |
| Jitter | ±0.06 (per-tile hash) |
| Grow | 0.16 s, easeOutCubic |
| Cover | 1.0 s, then hard clamp to black |
| Hold | 0.05 s |
| Shop entrance | 0.2 s |
| Interactive at | 1.25 s |

Per tile:

```
d     = |tileCentre − screenCentre| / halfDiagonal
delay = Spread·min(d,1) + (hash−0.5)·2·Jitter
p     = saturate((t−delay)/Grow)
size  = tile·(1−(1−p)³)
```

The advancing-edge colour is `rgba(45,143,232)`, lerped to black as `p → 1`. Frames are in `design/motion/S04_TileTransition_*`.

**Thumbnails.** Capture `T_UI_GP_EnvThumb_E1..E6` in-engine at 512x288 (16:9), with a 24 px quiet margin; the placeholders show the intended crop. Apply `Thumbnail_Mask` and `Thumbnail_ScanOverlay` in a material, then:
- grade toward the blue ramp in the material;
- for terminated records, desaturate to about 35% and overlay `Archive_TerminatedHatch`.

**Weapon icons.** Reuse the approved `/Game/Alpha/ShopV2/UI/Weapons/T_UI_Weapon_{Pistol,Rifle,Shotgun,MachineGun}` for PST/AR/SG/MG. Nothing was redrawn.

## 5. Integration points (read-only context; not modified)

| Screen | Integration point |
|---|---|
| S01 start, pause | `/Game/GroupD/UI/WBP_GameMenu` |
| S02/S05 loading, S06/S07 debriefs | `/Game/Alpha/Campaign/WBP_CampaignScreen` |
| S08/S09 | `/Game/Alpha/Campaign/WBP_TestRecords` |
| S04 | `/Game/Alpha/Campaign/M_CenterTileDissolve` → `/Game/Alpha/ShopV2/WBP_SupplyTerminal` (shown as an unchanged placeholder) |
| S03 | `/Game/Alpha/UI/BP_TacticalAwarenessHUD` |

The data contract is in `GP_UI_Layout.json › data_contract`. Nothing in the required layouts depends on the optional proposals.

Key rules:
- `can_continue` is the only gate for every Continue button: start menu, archive band and dossier.
- A TERMINATED file never shows continue, retry, revive or a checkpoint.
- Head-hit rate = `head_hits / confirmed_region_hits`, with one decimal place. Show `--` when the denominator is 0. Never present hits ÷ shots as accuracy.

## 6. Narrative presentation (changed during this pass, at the user's direction)

The brief's explicit completion reveal was replaced with an **implicit** approach:

1. **Initial loading (S02).** Command 5 of 6 reads `> Model injected memory status: STABLE`. It has the same visual weight as the other commands. This is the only early hint. The start menu, loading, logout denial, transfer and death screens otherwise keep the soldier premise: no AI, robot or riot wording, and no instance label.
2. **Completion (S06).** The reveal title is **"Battle simulation completed..."**. A RESTRICTED RECORD RELEASED seal opens to an identity card reading **"Welcome back to the battle data archive, Instance-0200000012."**, followed by "Combat results for TEST FILE 0012 have been archived." The stats page keeps EVALUATION COMPLETE / RESTRICTED RECORD RELEASED.
3. **Archive.** A completed record's dossier carries the released designation and greeting. Active and terminated records never do.

The self-check scans every pre-completion state for leak words (AI, robot, riot, GHOST-7, control model, civil unrest, constructed, training weight, Instance-0, data archive) and finds none.

## 7. Motion and audio

- **Timings and states:** `GP_UI_Motion.json`.
  - Hover and focus: 140 ms. Card open: 240 ms; close returns focus to the same card.
  - Loading commands: minimum 650 ms each. The final step waits for the engine-ready event, never a timer.
  - Logout denial: request 0.6 s, then readable for at least 3.2 s.
  - Reveal lines: about 1.1 s apart, skippable.
  - Hold F: 1.2 s; release drains in 0.25 s.
- **Reduced motion:** opacity-only fades ≤ 200 ms, loops stopped, tiles replaced by a 250 ms fade, no blinking. The hold timing is unchanged.
- **Existing ShopAudio UI cues, reused:**

  | Cue | Used for |
  |---|---|
  | `SW_UI_Select_01` | focus and select |
  | `SW_UI_Purchase_Success_01` | confirm and transfer authorized |
  | `SW_UI_Purchase_Fail_01` | denied or disabled |
  | `SW_UI_Equip_Drop_01` | back |

- **Proposed new cues (hold charge, reveal line, flatline, tile sweep)** are listed in the Motion JSON only; no files were made.

## 8. Verification performed (design-side only)

`design/editable/tools/check.py` renders every preview state at 1920x1080, 1280x720, 2560x1440 and 3440x1440 in headless Chrome and audits the DOM. It checks:
- every text ID exists in the typography table;
- essential text renders at ≥ 14 px;
- there is no viewport, container or clipping overflow;
- there are no overlapping text boxes;
- the exact required phrases appear per screen, and every CSV phrase is used;
- there are no reveal leaks before completion;
- there is no RETRY, REVIVE or LOAD CHECKPOINT;
- no Continue button is enabled without `can_continue`;
- every runtime PNG decodes and has real alpha.

Results are in `reference_only/SELF_CHECK.md`. Screenshots were also inspected by eye at 1920 and at the other sizes.

This verifies the **design prototype**, not Unreal.

## 9. Open implementation questions

1. **`instance_label` source.** The proposal is `Instance-020` + `record_id` zero-padded to 7 digits (`Common.Format.InstanceLabel`). Should it instead be a stored per-save value, such as a GUID fragment? If it is stored, add a field.
2. **Controls list.** The S01 controls (W A S D, mouse, LMB, R, Q, B, E, Esc) were taken from the repo docs. Verify them against the live Input Mapping Context before shipping.
3. **Signal-break placement (S03).** It assumes the tactical HUD ring sits at screen centre with a radius of about 280 logical units. Confirm against `BP_TacticalAwarenessHUD`.
4. **Environment thumbnails.** They need in-engine captures, one per environment (E1–E6). The placeholders are not shippable.
5. **EVALUATION COMPLETE on the stats page.** Should the stats page keep the EVALUATION COMPLETE heading after the implicit reveal, or reuse "Battle simulation completed..."?
6. **Timestamps.** Archive cards have no date line; `record_timestamp_utc` is listed under optional proposals.
7. **"Engine ready" event.** Loading screens need a real ready signal to leave the final command. Which event or delegate should drive it?

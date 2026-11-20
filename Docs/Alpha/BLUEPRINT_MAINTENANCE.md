# Blueprint ownership and maintenance guide

## Language standard

All authored function, variable, event, asset and file names, Blueprint comments,
documentation and player-facing text must be English. This includes menus,
instructions, HUD, shop items, feedback, warnings, pause/death/retry screens and
debug text visible in a delivered build. Unreal Editor may translate built-in
node titles according to a developer's locale; those localized engine labels
are not authored project text. Review custom labels and widget defaults as well
as source files. English-content validation is a release requirement.

Use `python3 Tools/Alpha/check_english.py` for authored source/path checks and
`Tools/Alpha/check_english_assets.py` in the editor for Blueprint custom names,
comments, text literals, widget defaults/tooltips and data-table content. The
checks inspect content without regenerating the team assets. Review their
reported scope and limitations; final visible gameplay text also needs review.

## Editing principles

1. Preserve existing Blueprint asset paths, inheritance, meaningful variable and
   function names, widget trees, input assets and public interfaces wherever
   possible. Keep teammates' working graphs and comments intact.
2. Prefer a small repair to the affected graph, an explicitly named helper
   function, or a narrow reusable component over regenerating an entire asset.
   Explain any removed or replaced nodes. Inspect split/nested pins as well as
   top-level pins; a disconnected parent pin can have connected child pins. Do not reparent team classes merely
   to import a Group B testing implementation.
3. Keep runtime logic in ordinary Blueprint graphs. Editor Python and the
   optional `GroupBEditor` plugin are authoring/test tools, not runtime services.
   Playing or manually editing the delivered assets must not require an agent,
   command queue or Python process.
4. Use descriptive function and variable names, categories such as
   `Alpha | Inventory`, and comments explaining ownership, units, lifecycle and
   unusual edge cases. Keep execution wires readable from left to right.
   Extract separate responsibilities rather than building one enormous graph.
5. Expose balance values in Blueprint defaults or existing data assets, with
   units and limits. A teammate should not need to edit a generator to tune
   damage, reserve ammunition, stage timing or prices.
6. A durable integration script must name the exact assets and graphs it edits,
   check expected input structure, preserve unrelated nodes and fail explicitly
   if the source structure has changed. Do not run broad historical generators
   over teammate assets. Saved assets remain the editable runtime source of
   truth; a rebuild script must not overwrite later manual edits silently.
7. Before editing a shared binary asset, check Git LFS locks. Group related
   binary and documentation changes into a small reviewable commit. Record
   compile warnings as well as errors. A successful compile is not a visual or
   gameplay acceptance result.

## Where teammates should start reading

Paths below are Unreal Content Browser paths (`/Game` maps to `Content/`).

| Module | Existing entry points to preserve | Integration responsibility |
| --- | --- | --- |
| Player and inventory | `/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter`; `_Weapons`, `Get Weapon of Type`, `Set Weapon of Type`, `SpawnWeaponPickup` | Keep component inventory and documented pickup/equip contracts; isolate the incomplete Map wiring repair |
| Weapon definitions | `/Game/_Project/Props/Weapons/BP_WeaponMaster`, `BP_SKM_Pistol`, `BP_KA47_X` | Preserve skeletal meshes, weapon enums and socket configuration; add ammo/rate/reload behavior inside this component system |
| Weapon pickups | `/Game/_Project/Props/Pickups` | Retain the team's pickup classes and connection to the character |
| Player animation | `/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed` | Retain weapon-enum-driven pose selection; do not force legacy test weapon animation classes over it |
| Level | `/Game/FirstPerson/Lvl_FirstPerson` | Preserve authored geometry; document gameplay actors or navigation additions |
| Wallet and transactions | `/Game/GroupC/Core/BP_PlayerState` and the existing Group C shop logic | Keep the balance/transaction authority; verify delivery before final payment or refund failure |
| HUD and shop | `/Game/GroupC/UI/WBP_GameplayHUD`, `WBP_ShopMenu`, `WBP_ShopItemRow` | Extend existing visuals and bindings; retain teammates' designer work |
| Enemies and waves | `/Game/GroupB/Enemies`, `/Game/GroupB/Waves`, `/Game/GroupB/AI` | Tom's enemy integration, role presentation, damage/death and stage/batch lifecycle |

The original template's actor weapon interfaces may remain for legacy maps.
Their presence is not authorization to route the formal Alpha through a second
weapon inventory. Document any compatibility path explicitly and keep it out of
the formal run unless it has a necessary, verified purpose.

## How to review a change in Unreal

1. Use Git's Blueprint asset diff against the source/previous commit, or open
   the recorded original commit in a separate reference worktree.
2. Open the exact asset and function named in the integration ledger. Follow
   the comment describing the repair and its inputs/outputs.
3. Compile it and dependent Blueprints. Check both compiler and play logs.
4. Play the team level and exercise the changed behavior with actual input.
   For weapon changes, inspect the first-person pose in addition to checking
   damage/ammunition. For UI changes, inspect the existing Designer tree.
5. Record what was tested, its build commit and evidence. Separate deterministic
   fixtures, normal economy playtests and untested scenarios.

## Change-note template

- **ID and implementing commit:**
- **Original author / source branch / source commit:**
- **Asset and graph/function:**
- **Preserved nodes, interfaces and configuration:**
- **Changed or added behavior:**
- **Reason (source defect or agreed Alpha requirement):**
- **Editable tuning location:**
- **Validation and limitations:**
- **Follow-up responsibility:**

These notes document integration work; they do not transfer credit for the
original teammate-authored module to the integrator or to an automated tool.

`Config/DefaultGame.ini` selects the English game culture. Authored UI strings,
Blueprint comments, function/variable names, filenames and release documentation
must remain English. Editor-generated localization metadata is not gameplay copy.

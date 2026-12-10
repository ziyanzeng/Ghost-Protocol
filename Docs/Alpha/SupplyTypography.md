# Independent supply-terminal typography

Every concrete text position now owns a separate `BP_SupplyTextStyle` DataAsset instance under
`Content/Alpha/ShopV2/Typography/Instances`. There are 115 instances, including separate entries
for every weapon card, upgrade card, carried slot, telemetry row, button and drag label.

Select the corresponding `TS_*` asset and edit `Font.Size`, `Font.TypefaceFontName`,
`Font.LetterSpacing`, `LineHeight`, `Color`, or `ShadowOffset`. The terminal exposes a
`TextStyle_*` reference for every position. For example:

- `TS_Title`: terminal title only.
- `TS_UpgradeCard0_Description`: damage-upgrade description only.
- `TS_UpgradeCard1_Description`: health-upgrade description only.
- `TS_Slot1_Ammo` and `TS_Slot2_Ammo`: independent carried-slot ammo labels.
- `TS_StatHealth`: the health telemetry row only.

`ApplySupplyTypography` applies each instance to its own TextBlock when the terminal opens.
Calling it again refreshes live edits. The font resource remains Roboto Regular; its global
font asset is never resized. The combat HUD uses its own font asset and layout.

Telemetry is rendered as 12 separate rows; the original two hidden text snapshots remain
for the retained gameplay-data contract. Prices, damage and upgrade effects are still obtained
from the authoritative inventory and wallet systems.

`build_supply_typography.py` creates missing style instances and preserves existing individual
edits. `supply_typography.json` is the generated location-to-instance manifest. If rebuilding
`build_supply_logic.py`, run `build_supply_typography.py` afterwards to restore its style and
telemetry hooks.

Validation changes the title instance in memory, reapplies all styles, verifies that **only**
the title changes, and restores it. Separate assertions verify all configured sizes and the
12 telemetry rows. Native screenshots cover both tabs and the scrolled upgrade list.

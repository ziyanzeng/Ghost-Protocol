# Alpha shop integration

Status: transaction and widget state checks pass. Final mouse interaction,
coordinator close, next-stage preview and visual layout acceptance are pending.
Ricochet and shield penetration combat effects are now implemented and checked
in controlled fixtures; see [damage and targeting](DAMAGE_AND_TARGETING.md).
Do not present this checkpoint as a release.

## Source ownership and preservation

Matthew's economy work entered `main` from `feature/economy` at
`f074a5a0c7d9e1fcc64dd2bbb8d20db0e6697f8e`. The Alpha integration baseline is
`main` at `56d2b60811adf6e32c3b37dc7401621e5450072a`; see
[the integration ledger](INTEGRATION.md) for merge evidence and attribution.

The integration extends these existing assets:

| Asset | Preserved work | Alpha extension |
| --- | --- | --- |
| `GroupC/Core/BP_PlayerState` | Original transaction, affordability, debit, delivery-result, refund, ownership set and result/currency dispatchers | Configurable catalogue, run eligibility and component-weapon/upgrade delivery |
| `GroupC/UI/WBP_ShopMenu` | All 73 original graph nodes and all 9 designer widgets, including construction, feedback and delegate cleanup | Read the wallet catalogue; display rifle and eight upgrade categories; expose `OnAlphaCloseRequested` |
| `GroupC/UI/WBP_ShopItemRow` | All 77 original graph nodes and all 8 designer widgets, including price/ownership/affordability and purchase calls | Advance the same row to the next upgrade level; refresh its name, description and cap label |
| `GroupC/Data/DT_ShopItems` | Original table unchanged | Remains the default for historical callers |
| `Variant_Shooter/Blueprints/BP_ShooterCharacter` | Michael's component inventory and existing graphs | Validate and apply one next upgrade level, then recompute attributes |

Node preservation means existing node GUIDs remain. Selected execution and data
edges change where the new catalogue and delivery paths join the old flow. It
does not mean the graphs are byte-identical. The source `GiveWeaponToPlayer`
function remains available for historical callers; Alpha delivers the component
rifle through the character's `GrantComponentWeapon` adapter.

## Designer reading order

1. Open `DT_AlphaShopItems`: 47 rows use the existing `S_ShopItem` struct. `Rifle`
   costs 150. The other 46 rows represent individual upgrade levels, such as
   `Damage_L01` and `Damage_L02`. Each row contains an English display name,
   before/after description, exact cost and enabled flag.
2. Open `BP_PlayerState.TryBuyItem`. Follow its original transaction nodes.
   `CanPurchaseAlphaCatalogueItem` rejects unavailable requests before spending.
   `GrantAlphaCatalogueItem` rechecks eligibility at delivery, then returns a
   success flag to the original ownership/refund flow.
3. Open `BP_ShooterCharacter.ApplyAlphaUpgrade`. It requires a living active run,
   the immediately following level and the category cap. Recalculation derives
   final attributes from immutable bases. A health purchase adds exactly 100
   current HP and 100 maximum HP; recalculation alone does not heal.
4. Open `WBP_ShopMenu.ConfigureAlphaCatalogue` and
   `ShouldDisplayCatalogueRow`. The menu constructs nine existing row widgets,
   rather than displaying all 47 level records.
5. Open `WBP_ShopItemRow.RefreshAlphaItem`. It changes the row's `ItemId` to the
   next purchasable level, or the last owned row at the cap. It never calls
   `Setup` again. Original wallet notifications refresh the row; original
   `Destruct` handlers remove bindings.

The wallet's `AlphaPurchases` flag defaults to false and `Catalogue` defaults to
the original table. The formal Alpha coordinator must select `DT_AlphaShopItems`
and enable Alpha purchases. Eligible Alpha purchases require the living player's
current director to be running in phase 2, the between-stage break. Rifle
delivery uses editable `AlphaRifleClass`, defaulting to Michael's `BP_KA47_X`.

`AlphaItemIds`, `AlphaItemKinds`, `AlphaItemLevels`, `AlphaUpgradeOffsets` and
`AlphaUpgradeCaps` map rows to categories. Treat these arrays and the catalogue
as one configuration. Changing a row's identity or adding levels requires
updating the corresponding arrays; changing its display text does not.

The next price is `ceil(base_price * growth^owned_levels / 10) * 10`.
After the November 20 playtest, Damage uses `growth = 1.60`; all other
categories retain `1.65`. The first Damage price remains 120. See the
[before/after price table](PLAYTEST_FOLLOWUP.md). The authoring
script uses decimal arithmetic to avoid a floating-point boundary rounding up
an otherwise exact ten-token price. See [run attributes](RUN_ATTRIBUTES.md) for
effects and caps.

## Verification and limits

`check_shop_transactions.py` ran 77 checks in PIE through the actual
`TryBuyItem` flow. It verified exact prices, insufficient funds, unknown IDs,
skipped levels, duplicate ownership, combat/stopped/dead guards, full refund on
failed component delivery, all caps, health purchase semantics, new-weapon
inheritance, recomputation and growth/wallet reset.

`check_shop_widgets.py` ran 7 checks with the existing UMG widgets. It verified
nine categories, before/after labels, next-level price updates through wallet
notifications, cap disabling, balance/feedback, close/reopen and a single debit
after reopening. The fixture creates the original widget through Unreal's
reflected `WidgetBlueprintLibrary.Create` function because that library is not
exported as a Python module in this editor build.

Both tests use explicitly granted fixture currency. Purchases call the wallet
directly; they do not prove mouse interaction, normal earned-currency play or
final screen layout. Fixtures are removed after PIE fully ends and are never
saved into the team level. Reports are in `Validation/shop-transaction-checks.json`
and `Validation/shop-widget-checks.json`.

## Maintenance

`Tools/Alpha/extend_shop_transactions.py` and `extend_shop_widgets.py` are
one-time editor authoring migrations, not game runtime dependencies. Their
guards prevent overwriting later team edits. Open and edit the resulting assets
normally in Blueprint Editor. Use narrowly scoped follow-up migrations when
automation is needed; do not rerun broad Group B test-project generators.

The editor helper gained support for a separate Blueprint return node so the
eligibility rejection can return the source purchase enum without changing the
original transaction's local result variable. The helper remains editor-only.

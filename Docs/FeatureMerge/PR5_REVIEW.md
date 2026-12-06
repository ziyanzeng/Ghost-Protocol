# PR #5 — purchased double jump

Matthew's `4824572bd7bc0ea902f1ceb3006af36e95965564` was fast-forwarded into the
isolated `test/feature-merge` checkout on December 6, 2026. The accepted design
is a **250-token one-time unlock for the current run**. The protected
`release/alpha` remains on `c2fc79f0e59570a235e51059f5c6b84527c7b0a1`.

## Source review

The incoming commit changes exactly five assets:

- `BP_FirstPersonCharacter`: `DoubleJumpUnlocked` defaults false, gates the
  airborne input branch, and is enabled by `UnlockDoubleJump`.
- `BP_PlayerState`: `GrantAlphaCatalogueItem` delivers the new item through
  the existing debit, ownership, delivery and refund transaction system.
- `DT_AlphaShopItems`: enabled `DoubleJump` row, cost 250, one-time run description.
- `WBP_ShopItemRow` and `WBP_ShopMenu`: new row presentation and owned state.

The rifle and nine existing upgrade categories are retained. There are now
eleven visible shop rows. Ground jumping remains available before purchase.
Holding Space is not a second press, and purchase does not allow a third jump.

## Found and repaired

An existing-pawn new-run reset (`ResetWallet` + `InitializeAlphaRun`) cleared
currency and ownership but left `DoubleJumpUnlocked` true. The failing report
is retained in `Validation/PR5/double-jump-before-fix.json`.

`Tools/FeatureMerge/PR5/fix_run_reset.py` adds two initial assignments to the
existing `BP_ShooterCharacter.InitializeAlphaRun`: clear the purchased unlock
and clear the consumed-jump flag. All original graph nodes are preserved, and
the modified Blueprint compiles without errors or warnings. Matthew's input
gate, unlock function, pricing and shop implementation are retained.

The formal death/retry path creates a new pawn; the extra reset fix also makes
reuse of the existing pawn consistent with the documented run-reset interface.
The original finding must not be described as proof that ordinary death/retry
was broken.

## Reproduction and test boundaries

Final result: **17 passing suites, 762 runtime assertions, 105 Blueprint
compilations with zero errors**. Six pre-existing warnings are confined to the
unused `AnimStarterPack/Ue4ASP_Character`. The purchased-jump suite passes 21
checks; the extended formal lifecycle suite passes 39. The final sequence
carried forward the already completed 21-check suite from the same saved asset
state; all remaining suites completed after the test-harness fixes.

Start the test project in UE 5.8 with the built GroupBEditor helper and
PythonScriptPlugin, then execute `Tools/FeatureMerge/PR5/check_regression.py`.
The helper is editor-only; saved gameplay requires no Python or helper plugin.

The focused test exercises real Enhanced Input Space events, actual wallet
transactions, UMG Buy callbacks, insufficient funds, combat/stopped-run rejection,
one-time ownership, landing, stage-state persistence, and in-place run reset.
The formal flow regression explicitly buys the ability and checks that stage
progression retains it while natural flow death + Enter retry removes it.
That flow uses controlled damage and an explicit 250-token grant; it is not a
normal-economy playthrough. No audio audition or final balance approval is claimed.

Test-harness fixes made during this review:

- Warm the lazy Python enum reflection before accessing named fire-mode values.
  The rejected `None` argument does not execute a Blueprint or change state.
- Sample the retained rifle magazine after trigger release has reached the
  engine, consistent with the existing shot-stop assertion.
- Begin fixture PIE via the existing helper's floating-window play request.
  Embedded viewport teardown twice hit UE's `GameViewport.IsUnique()` assertion;
  no project/engine settings or gameplay were changed to suppress the assertion.
- Update the previous ten-row widget expectation to eleven and explicitly
  purchase double jump in the old movement fixture.

Initial failures remain archived alongside final results. See
`Validation/PR5/validation-summary.json` for the final measured results and
`Validation/PR5/release-isolation.json` for Alpha checks.

Post-run verification: the interactive editor completed the suites but returned
exit code 1 after its shutdown log, with a `Caught signal` crash record. Earlier
in that session, Python navigation inspection also emitted a handled
`UNavigationSystemV1::GetWorld` class-default-object ensure. These are unresolved
editor-session limitations; passing gameplay assertions do not establish a
clean interactive-editor shutdown. See `Validation/PR5/editor-session.json`.

A fresh, helper-free `CompileAllBlueprints` commandlet then loaded and compiled
the saved assets successfully and exited **0**, with **0 errors, 0 failed loads,
and the same 6 Blueprint warnings**. The general log summary counts the warnings
twice (12); the Blueprint compiler summary counts six. This independent check
is recorded in `Validation/PR5/cold-compile.json` and does not replace gameplay
or packaged-build acceptance.

## Documentation follow-up

The current cloud Summary, Vision Canvas, TDD and Collaboration Plan still say
double jump is baseline. Their final revisions should state purchased unlock
and credit Matthew for this feature, with the integration reset fix attributed
separately. This review did not edit the cloud design documents.

The concrete remaining feature and enemy checklist is in
[the design audit](FINAL_DESIGN_GAPS_2026-12-06.zh-CN.md). Map development is
deferred until Yousif delivers it; this change does not modify any map.

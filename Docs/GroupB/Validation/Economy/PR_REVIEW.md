# PR #1 / #2 review and main integration

Reviewed source heads: enemies `a260ebc499edcf3e2407ca7c3f27511513c75a69`, economy `5fd3b0fd2d0381fa3f9821b6ec969ec5aeeca886`; previous main `531fc9e2094109c837a09b02b45e989d1ddac4aa`.

Both PRs were draft, mergeable, with no configured status checks or reviews. The owner explicitly requested merging the WIP economy foundation along with enemies, followed by direct integration on main. No teammate approval is claimed. Review used source generators, actual Blueprint graph inspection, catalogue/default inspection, existing runtime evidence and a temporary combined-tree compilation (62 Blueprints, zero errors/warnings).

- PR #1: checked guarded death -> registered enemy removal -> unique public notification; stopped generation and attacks; reset without rewards; initialization and parent controller respawn suppression; bounded Dash and existing test evidence. No merge blocker identified.
- PR #2: nine additions restricted to GroupC, no overlapping modified binary assets. Verified zero starting balance, positive-only AddCurrency, nonnegative affordability, spending, one-purchase ownership set, refund on delivery failure, wallet reset, Rifle row/cost/class, and E/F7/F8 mappings. The branch supplies foundations; it does not yet configure the combat GameMode or bind enemy rewards.
- Integration issue addressed on main: GiveWeaponToPlayer originally returned success immediately after calling a void weapon interface. Added an actual actor/class/inventory postcondition before success, retaining the existing refund path. Tests cover failed delivery without a possessed pawn, normal delivery and repeat purchase.
- Integration work connects the existing wallet to the combat controller, subscribes once to the wave dispatcher, replaces the free rifle with a validated E interaction, displays live wallet state and resets each run.
- First combat regression exposed the new terminal blocking projectiles. Corrected the component BodyInstance and actor collision, moved the terminal beside the spawn, and reran the affected suites successfully.

Merge commits, preserving both histories and source branches:

- PR #1: `1618a6441f0977364106c5ce6c841e8c1b65f128`
- PR #2: `9ad1344c4acab5d8039d1a4a38c9e052f5f97620`

The main integration retains existing public wave/death signatures. No candidate branch, squash, rebase, force push or source-branch deletion was used.

# Ghost Protocol

Unreal Engine 5.8 project. Download binary assets with `git lfs pull` before opening `Ghost_Protocol_Game.uproject`.

The original First Person template remains the default map.

## Alpha integration (in progress)

See [Alpha source provenance and maintenance documentation](Docs/Alpha/README.md)
for the exact merged branches/commits, teammate Blueprint ownership and the
status of each planned upgrade. The formal Alpha is being integrated into the
team modules; the historical demo below is not its acceptance build.

## Integrated combat and economy demo

Open `/Game/GroupB/Testing/L_GroupB_CombatRing` and press Play. On macOS, `Play-Enemy-Lab.command` opens this map directly. Start with a pistol, earn tokens from kills, and press **E** within 3 m of the terminal to buy a rifle for **150**. **Q** switches weapons, **Shift** dashes, **Enter** restarts with zero tokens and a pistol.

- [Controls, Blueprint assets and cross-group interfaces](Docs/GroupB/README.md)
- [Combat, economy and restart integration](Docs/GroupB/ECONOMY_INTEGRATION.md)
- [TDD coverage, regression tests and human acceptance checklist](Docs/GroupB/TESTING.md)

Integrated on `main` through PR #1 (enemies) and PR #2 (economy). The old `/Game/GroupB/Testing/L_GroupB_AITest` remains available for isolated AI debugging.

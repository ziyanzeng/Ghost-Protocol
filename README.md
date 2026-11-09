# Ghost Protocol

Unreal Engine 5.8 project. Download binary assets with `git lfs pull` before opening `Ghost_Protocol_Game.uproject`.

The original First Person template remains the default map.

## Integrated combat and economy demo

Open `/Game/GroupB/Testing/L_GroupB_CombatRing` and press Play. On macOS, `Play-Enemy-Lab.command` opens this map directly. Start with a pistol, earn tokens from kills, and press **E** within 3 m of the terminal to buy a rifle for **150**. **Q** switches weapons, **Shift** dashes, **Enter** restarts with zero tokens and a pistol.

- [操作说明、Blueprint 入口与组间接口](Docs/GroupB/README.md)
- [战斗、经济与重开联调](Docs/GroupB/ECONOMY_INTEGRATION.md)
- [TDD 对照、回归测试与人工验收清单](Docs/GroupB/TESTING.md)

Integrated on `main` through PR #1 (enemies) and PR #2 (economy). The old `/Game/GroupB/Testing/L_GroupB_AITest` remains available for isolated AI debugging.

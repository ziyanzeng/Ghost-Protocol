# Progression, story clues and game UI (NewMap)

> Historical implementation record. Final startup, controls and campaign behavior are in the [current README](../../README.md). E-to-open supply, area purchases and death/retry flows described here have been superseded.

## Buy-to-open barriers
`/Game/GroupD/Progression/BP_ProgressionBarrier` is one purchasable gate. Stand within its
radius and press **E** during a run to buy it (`BP_AlphaPlayerController.TryAlphaBarrierPurchase`,
called first by `ToggleAlphaShop`; with no barrier in range E keeps its shop behaviour).

| Gate | Count | Visual | Cost |
| --- | --- | --- | --- |
| Building doors (9 interiors) | 20 | boarded doorway + blocking box | 500 Pawn/Diner, 750 Hotel/Apothecary/Precinct/Flatiron, 1000 Gun shop, 1250 Exchange/Lodge |
| Vacant-lot hoarding panels | 5 | the existing hoarding panel (hidden when bought) | 300-400 |
| Collapsed-El debris piles | 4 | the existing debris pile | 600 each |

Barriers sharing a `ZoneId` open together. Opening a zone spawns its `ZoneSpawnLocations`
as ordinary `BP_EnemySpawnPoint`s, so the unchanged wave director only spawns enemies in areas
the player has opened. `ResetProgression` (from `HandleAlphaEnter`) re-locks everything and
removes zone spawn points on every new run. Navigation uses **Dynamic** runtime generation so
opened barriers re-carve the navmesh.

Tune prices/labels on the placed `GP_Barrier_*` actors or in `Tools/GroupD/place_progression.py`.

## Story clues
`/Game/GroupD/Lore/BP_LoreDirector` (placed once as `GP_LoreDirector`) only watches run state and
shows `WBP_LoreFeed`: a memory fragment on every death, a signal intercept every other stage,
and the reveal at stage 10. Lines live in the director's class defaults.

## Game UI
`/Game/GroupD/UI/BP_GameUI` (placed once as `GP_GameUI`) follows `FlowState` and owns menus and cursor:

| State | Screen |
| --- | --- |
| 0 start | `WBP_GameMenu` start mode: title, Mission Control line, ENTER SIMULATION / QUIT, controls panel |
| 2 pause | PAUSED: RESUME / RESTART RUN (`BP_AlphaPlayerController.RestartAlphaRun`) / QUIT, controls panel |
| 4 run over | TERMINATED: sector, kills and tokens; RE-ESTABLISH LINK / QUIT; the memory fragment shows top-left |
| 1 combat | `WBP_GameHUD`: crosshair, plus an "OPEN <ZONE>" prompt with price, dimmed when unaffordable |

Keyboard flow (Enter / Esc) is unchanged. The style follows the blue Mission Control language of Zi's
`BP_TacticalAwarenessHUD`; its minimap is switched off at runtime through `MinimapEnabled`
(that asset is locked by its owner and is not edited). The legacy "+" crosshair is hidden.

## Scripts (run in an open editor via `py "<project>/Tools/GroupD/<script>.py"`)
- `build_progression.py`: barrier Blueprint + controller wiring.
- `place_progression.py`: places barriers in NewMap, assigns zone spawn points.
- `build_lore.py`: lore widget + director, places it in NewMap.
- `build_game_ui.py`: menus, HUD prompt/crosshair, `BP_GameUI`, `RestartAlphaRun`; places `GP_GameUI`.
- `capture_states.py`: PIE screenshots of start/combat/barrier/pause/death into `Saved/GroupD/Shots`.
- `check_progression.py`: PIE smoke check, writes `Saved/GroupD/progression-check.json`.
- `bpkit.py`: helpers over Epic's MCP Blueprint/UMG toolsets (the GroupBEditor plugin does not
  build on machines without the .NET Framework SDK).

Last check (2026-12-09, on main `b62435e`): 13/13 passed: purchase through E, whole-zone opening,
zone spawn points, shop fallback, death lore line, and re-lock on retry. Editor path tests showed
Exchange, Lodge and Precinct doorways may not connect through their steps, so check those in playtest.

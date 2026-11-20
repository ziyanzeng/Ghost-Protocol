# Feature merge validation

Input commits: release `c2fc79f0e59570a235e51059f5c6b84527c7b0a1` and
teammate `33fd007d0569ed9f9c16a1a87a345002dce0e2ed`. November 20, 2026.

`feature-merge-sequence.json` records **16 passing suites**: 737 runtime
assertions, 105 Blueprint compilations, and the existing authored-English audit.
The Blueprint compiler reports zero errors and six warnings in the unused
`AnimStarterPack/Ue4ASP_Character` example. They exactly match the release's
historical compile report; the changed gameplay Blueprints have no warnings.

The runtime suites cover:

- New double-jump/dash input, 1/2/Q selection, source ammo/type mirrors,
  finite-reserve reload adapters, pistol semi-auto and rifle full-auto: 32.
- Confirmed enemy-death rewards/ammo/healing: 24.
- Paired reload presentation: 26.
- Pursuit, melee stagger and sniper movement policy: 63.
- Real-view recoil and Vitality: 33.
- Stage/batch configurations and progression: 275.
- Automatic empty reload and cleanup: 27.
- Input, melee and weapon feedback: 50.
- Actual wallet/shop transactions and widget states: 84 + 8.
- Sniper lock admission and damage traits: 10 + 25.
- Start/pause/death/retry flow and team-map navigation: 35 + 45.

Fixtures deliberately grant equipment/currency, set ammunition, place actors or
apply controlled damage. Passing them is not normal-economy stage completion.
The separate `native-smoke.json` records a short standalone keyboard/mouse and
visual test without the optional editor helper. No three-stage or ten-stage
acceptance claim is made.

`preservation.json` verifies 73 graph records: existing Alpha shooter/weapon
nodes, imported source helper nodes and source movement nodes, with only the two
documented redundant/conflicting input nodes removed. `layout-only.json`
verifies that the final readability pass changed neither pins nor graph edges.
`release-isolation.json` verifies the original release checkout and protected
map, enemy, shop and presentation assets remain unchanged.

Initial failures remain visible in the retained records:

- `team-merge-failed-dash.json`: a real binding conflict, fixed by Alt-owned
  dash while Shift retains sprint.
- `team-merge-fixture-enum-error.json`: the test passed Python integers to a
  typed Unreal enum; corrected to reflected enum values.
- `team-merge-fixture-release-timing.json` and
  `recoil-fixture-release-timing.json`: the input fixture sampled before the
  release event reached the next engine frame. Tests now wait for that frame
  and assert the trigger is released; recovery precision was not weakened.

All affected runtime checks were rerun after their correction. Four already
passing suites were carried forward when the remaining sequence resumed after
the recoil fixture correction; no gameplay changes were made between them.
The subsequent Blueprint layout change preserved topology and compiled cleanly.

A fresh commandlet without GroupBEditor cold-compiled the saved project and exited
0: see `cold-compile.json` and its filtered compiler log. The raw log counts 13 warnings
(load/compile repeats of the six example-character warnings plus an engine MCP
notice); the per-Blueprint audit counts six. `launcher-check.json` separately
checks startup with editor automation toolsets disabled only by launcher flags.

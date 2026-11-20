# Team level integration

## Source and preservation

`/Game/FirstPerson/Lvl_AlphaPrototype` is an Unreal Save Map copy of the merged
`/Game/FirstPerson/Lvl_FirstPerson`, including its World Partition packages.
All 68 source actors retain their class and transform. The original level file
remains unchanged (SHA-256
`f8b70b20e6f5759799d6f4e1ea34d5a9006f2b4635b4e0efbebce2a9b27c5e85`).
The source geometry is the team's existing template-based arena, not a newly
submitted level by Yousif. Source branch attribution is in [the ledger](INTEGRATION.md).

## Alpha additions

- Sixteen partitions use the existing cube mesh and material. Four corner rooms
  each have two 300 cm entrances; existing ramps, raised platforms and cover remain.
- Forty source `BP_EnemySpawnPoint` actors support the original atomic batch
  preparation. Eight source `BP_TacticalCoverPoint` actors include elevated positions.
- Separate baked Recast data serve Standard (34 cm radius) and Tank (44 cm radius)
  agents. Both use 180 cm height. The director holds explicit references to both.
- One `BP_AlphaWaveDirector` is configured with automatic start disabled. The
  Alpha game mode will coordinate the formal start/retry flow.
- The existing central platform is tagged `AlphaSupplyTerminal`; its geometry
  is unchanged. The later anywhere-shop change no longer requires this tag or
  proximity to the platform. Source weapon pickup actors remain authored. Their Alpha runtime
  availability is part of the flow integration, not an edit to the original map.

Open the copied level to inspect these ordinary level actors. The authoring tools
in `Tools/Alpha/prepare_team_alpha_map.py`, `add_alpha_room_partitions.py` and
`bake_team_navigation.py` are editor migrations, not runtime dependencies.
Do not rerun map preparation over later manual level work.

World Partition navigation must be rebuilt after the asynchronous load lock has
cleared. The bake script waits for that state, builds both datasets, marks the
navigation actors and director modified, and saves their external packages.
Saving only the level omitted the navigation packages in an earlier attempt.
A fresh editor session subsequently resolved both saved director references.

## Verification and limits

[The runtime fixture](Validation/team-navigation-checks.json) passed 45 checks:
both agents have complete bidirectional paths between the central platform and
all four rooms; actual stage 8 and stage 12 batches spawn 40+40 and 40+40+40;
the six-second warning runs on the world clock; no batch exceeds 40; stage-clear
occurs only after the final batch; health, growth, currency and ammunition carry
across batches. Confirmed fixture kills use the real reward path.

The fixture freezes enemies after spawning and uses explicit test damage. It
does **not** establish normal combat, economy balance, sniper positioning quality
or a continuous ten-stage playthrough. Those remain separate acceptance work.

Authoring evidence: [source actors](Validation/team-map-authoring.json),
[room partitions](Validation/room-partition-authoring.json),
[navigation bake](Validation/team-navigation-bake.json).

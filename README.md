# Ghost Protocol

A single-player science-fiction FPS built in **Unreal Engine 5.8** for CS 415. The final campaign has six environments and twelve rounds, four weapon types, two carried slots, upgrades, randomized weather, permanent-death records and a tactical archive. **Use `main` for the current game.** The final gameplay integration is `c300757`; subsequent submission documentation does not change that gameplay baseline.

## Open and play

1. Install Unreal Engine **5.8** with support for your operating system.
2. From a Git clone, run `git lfs install` and `git lfs pull`. A source ZIP produced by our submission script already contains the real binary assets and needs no Git checkout.
3. Open `Ghost_Protocol_Game.uproject`. Wait for initial asset discovery and shader compilation.
4. The editor and game default map is **`/Game/map/NewMap`**. Press Play, then select **ENTER SIMULATION** / begin a new test from the start menu.
5. The opening link check asks you to press **L**. The failed logout is part of the story; its loading sequence begins round one.

This is a Blueprint project. Its runtime does not require Python, GroupBEditor, MCP toolsets or an external process. Optional authoring toolsets are disabled in the submitted project descriptor. Built-in Unreal plugins remain enabled as required. Do not regenerate assets to start the game.

On macOS, `Play-Feature-Merge.command` launches this checkout in standalone game mode. Its historical filename does not switch branches. Set `UE_ENGINE` if Unreal is installed somewhere other than `/Applications/UE_5.8`.

## Controls and campaign flow

| Input | Action |
| --- | --- |
| WASD / mouse | Move / look |
| Shift / Alt / Space | Sprint / dash / jump; a second airborne jump requires the 250-token upgrade |
| Left mouse / hold right mouse | Fire / aim down sights |
| R / B | Reload / change supported firing mode |
| 1 / 2 | Select carried slot 1 / 2 |
| Q / mouse wheel | Switch between the two carried slots |
| Esc | Pause in combat; cancel an active drag in supply |
| L | Attempt logout during a new file's opening link check |
| Hold F for 1.2 seconds | Leave supply and load the next round; releasing cancels |
| Tab / Space or Enter | Navigate / activate menu controls |

Clear all contacts to enter supply automatically. Purchased weapons enter the owned library; drag them into either carried slot to equip them. There is no E-to-open shop and no area-unlock purchase in the final campaign. Weapons, ammunition, health, upgrades, tokens and weather persist at checkpoints. Continue restores the latest pre-battle checkpoint, not an encounter in progress. Death permanently terminates that file; only a new file can be played. Completed and terminated records remain readable in the archive.

| Rounds | Environment |
| --- | --- |
| 1–2 | Station Street (`NewMap`), basic enemies only |
| 3–4 | Factory (`L2_Factory`) |
| 5–6 | Skyscraper Street (`L3_SkyscraperStreet`) |
| 7–8 | Shipyard (`L4_Shipyard`) |
| 9–10 | Field (`L5_Field`) |
| 11–12 | Military Base (`L6_MilitaryBase`), no basic enemies |

Each environment's two rounds receive different random weather presets. Continuing a saved checkpoint preserves its selected weather.

## Build and submission

See [build, packaging and handoff instructions](Docs/Submission/README.md). All six maps are listed in `Config/DefaultGame.ini` for cooking. Use Unreal's Platforms menu to package for a platform whose SDK/toolchain is installed. Opening and playing this source project is separate from producing a packaged executable; a Windows shipping build has not been certified on this Mac.

The source-package tool refuses dirty checkouts and unresolved LFS pointers, packages tracked working-tree files rather than pointer blobs, checks archive CRCs and writes a SHA-256 receipt:

```sh
python3 Tools/Submission/package_source.py --output-dir /path/to/submission
```

## Documentation and validation

- [Documentation index](Docs/README.md): current guides versus historical evidence.
- [Campaign design](Docs/Campaign/DESIGN.md), [story and round rosters](Docs/Campaign/STORY_FLOW.md), [weather](Docs/Campaign/WEATHER_LIGHTING.md), [native UI](Docs/Campaign/UI_INTEGRATION_v2.md).
- [Recorded validation and limitations](Docs/Campaign/VALIDATION.md): 113 full-route, 29 save/metrics, 13 death/archive, 16 automatic-supply/open-map and 26 native UI checks; 17 compact UI composition states. Weather and high-ground checks are documented separately.
- [Authoring and regression tools](Tools/Campaign/README.md): optional developer workflow, not player startup.

The recorded route uses controlled combat/currency fixtures. It verifies the twelve-round route but does not certify normal-economy difficulty, human play feel or every target platform. Teammates should capture the final narrated video from an ordinary run on the recording machine.

## Provenance

The final project integrates all four members' contributions; [the submission guide](Docs/Submission/README.md) links the updated team documents. Unreal template/Lyra and purchased Fab content remain third-party assets. Claude-assisted map/UI/audio source packages and Codex-assisted integration are retained with their handoff notes under `SourceArt`; they are not claimed as individually hand-modeled team art.

`release/alpha` (`c2fc79f`), the November 20 demo (`bc416be`) and `test/feature-merge` are historical references. `Docs/Alpha`, `Docs/FeatureMerge`, `Docs/GroupB` and `Docs/GroupD` preserve implementation provenance; their old controls and acceptance results are not the final campaign specification.

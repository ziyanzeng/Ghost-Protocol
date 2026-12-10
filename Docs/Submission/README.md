# Final source and document handoff — December 9, 2026

## Source project

Use the current `main` branch of https://github.com/ziyanzeng/Ghost-Protocol. Gameplay baseline: `c300757`. Required engine: Unreal Engine 5.8. The runtime is Blueprint-only; `Content/`, `Config/` and `Ghost_Protocol_Game.uproject` are the build inputs. The six campaign maps are configured in `MapsToCook` in `Config/DefaultGame.ini`.

For a clone:

```sh
git clone https://github.com/ziyanzeng/Ghost-Protocol.git
cd Ghost-Protocol
git lfs install
git lfs pull
```

Open the `.uproject`, allow initial shader compilation, and Play `/Game/map/NewMap`. On the start screen begin a new test; press L at the opening link-check prompt to proceed through the intended logout-failure story beat. The [root README](../../README.md) documents final controls and the complete route.

For a source ZIP, extract the entire `GhostProtocol` directory and open its `.uproject`. The submission script includes materialized LFS assets, not pointer files. Do not use `git archive` as a substitute without independently resolving LFS content.

To build a packaged executable, install the target platform toolchain required by Unreal, open Platforms > the target platform > Package Project, and choose an output directory outside the source tree. Platform SDKs are not bundled. Windows packaging requires the appropriate Windows development environment. Mac editor/PIE evidence does not certify a Windows shipping build.

Optional MCP/editor automation toolsets are disabled in the project descriptor; they are not runtime dependencies. Built-in Python and editor scripting are authoring conveniences only. `Tools/GroupBEditor` is optional editor-helper source, not a required game module. Regeneration scripts under `Tools/` are not startup steps and must not be run indiscriminately on submitted assets.

## Reproduce the source archive

From a clean, fully materialized checkout:

```sh
python3 Tools/Submission/package_source.py --output-dir /path/to/submission
```

The script verifies required maps/configuration, rejects missing files and LFS pointer stubs, copies all tracked working-tree files under one root, tests ZIP CRCs and writes a receipt with commit, file count, raw/archive sizes and SHA-256. `.git`, local saves, DerivedDataCache, Intermediate and editor logs are not included. Content stays editable in Unreal.

## Final team documents

The originals were edited in Chrome and their original Office formats preserved. Pre-update copies are in the [December 9 backup folder](https://drive.google.com/drive/u/3/folders/1M9ojc7JsmwfmxrBTc7OmZiDPQkPQHLO9).

- [Project Summary](https://docs.google.com/document/d/1MAxxUE8lp1HaFlE9MpVMm28SZcwmsNcq/edit)
- [Vision Canvas](https://docs.google.com/spreadsheets/d/1APJyXvfB9j_x7c-itm5gZkYq1PFOCPfj/edit)
- [Technical Design Document](https://docs.google.com/spreadsheets/d/1wIhbwUnm1qr_kl96b1a9bJOSnHrxfnIq/edit)
- [Collaboration Plan](https://docs.google.com/document/d/1yImeZDa3pogtSdMLbHmU8_Pr_KRKL0uA/edit)

These document the delivered scope, deferred features, source-derived team attribution and recorded validation. They do not invent Alpha feedback or claim that controlled fixtures establish ordinary-play balance. Summary and Collaboration are DOCX; Vision and TDD are XLSX in Drive's editor. Download the original formats for submission if file attachments are required.

## Final recording and submission boundary

A teammate is preparing the narrated screen capture (maximum ten minutes). Show the opening narrative, movement/ADS/firing/reload/two slots, enemy roles and high-ground behavior, supply purchases/upgrades, six environments/weather, campaign transitions and completion/permanent-death archives. A deliberately accelerated feature demonstration should be identified as such.

See [runtime validation](../Campaign/VALIDATION.md) for checks and known acceptance limits. Source and documents are prepared here; the video and actual course-platform upload are separate steps. No submission receipt is claimed.

## Submission-preparation check

The cleaned descriptor was opened in a separate UE 5.8 Mac editor with optional authoring toolsets disabled. NewMap loaded and Unreal MapCheck reported zero errors and zero warnings. This headless startup check does not replace a rendered playthrough or packaged build. The log also contains engine startup diagnostic assertions and a pre-existing CampaignState warning about an unconnected `DoesSaveGameExist` node; it is not an entirely warning-free log. Existing save/death runtime results remain documented separately.

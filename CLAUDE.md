# Ghost Protocol — notes for Claude

Unreal Engine 5.8, **Blueprint-only** (no `Source/`). Team project; teammates work on macOS, so keep commands and paths cross-platform where possible. Gameplay lives in binary `.uasset`/`.umap` files tracked by Git LFS (`lockable`).

## Layout
- `Content/GroupB/` — Group B gameplay: `Enemies/`, `Waves/`, `AI/`, `UI/`, `Testing/`. Other groups own `Content/GroupC/`, `Variant_Shooter/`, etc.; don't modify their assets without asking.
- `Tools/GroupB/*.py` — editor Python that **generates and revises** Group B Blueprints (`build_*`, `revise_*`) and runs PIE checks (`run_*`). `graph.py` is the Blueprint-authoring DSL.
- `Tools/GroupBEditor/` — editor-only C++ plugin used by the generators. Not enabled in `.uproject`; built on demand with `RunUAT BuildPlugin` (see `Docs/GroupB/README.md`).
- `Docs/GroupB/` — design, test procedures (`TESTING.md`, `COMBAT_REVISION.md`) and archived evidence in `Validation/`.
- Demo map: `/Game/GroupB/Testing/L_GroupB_CombatRing`.

## How to change gameplay
1. **Durable changes go through the scripts.** Assets can't be diffed or reviewed, so a change worth committing belongs in a `Tools/GroupB` script that produces it. Never edit `.uasset` bytes directly.
2. `build_all.py` and the `build_*` generators **overwrite** the graphs/actors they own. Make sure hand edits are committed before running them.
3. Incremental combat rebuild: `build_combat_revision.py` with `REVISION_STAGE` = `all` | `enemies` | `hitzones` | `weapons` | `recoil`. Run `bake_revision_navigation.py` after changing nav agents or geometry.
4. Before editing a shared asset, check for or take an LFS lock (`git lfs locks`, `git lfs lock <path>`) to avoid unmergeable binary conflicts.

## Unreal MCP (live editor access)
Epic's experimental **Unreal MCP** plugin and editor toolsets (Editor, AutomationTest, AIModule, UMG, StateTree) are enabled editor-only in `.uproject`. The server auto-starts with the editor at `http://localhost:8000/mcp` (`Config/DefaultEditorPerProjectUserSettings.ini`); `.mcp.json` registers it as `unreal`.
- The editor must be open for MCP tools to work. Tools are discovered via `list_toolsets` → `describe_toolset` → `call_tool`.
- Use MCP for inspection, PIE runs, logs, screenshots and experiments. When an MCP-made change should be kept, port it into a `Tools/GroupB` script before committing.
- Don't save maps or assets through MCP outside `Content/GroupB/` without asking.

## Editor command queue (alternative to MCP)
With `editor_session.py` running in an open editor, write Python to `Saved/GroupB/command.py`; it is executed on the next tick and the outcome is written to `Saved/GroupB/result.json` (`{"ok": true}` or `{"ok": false, "error": ...}`). `ready.json` signals the queue is live.

## Verification
Run checks in a fresh editor session (close the project's editor first). Windows:
```
"C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "<project>/Ghost_Protocol_Game.uproject" /Game/GroupB/Testing/L_GroupB_AITest -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities -ExecutePythonScript="<project>/Tools/GroupB/run_checks.py" -unattended
```
macOS uses `${UE_ENGINE:-/Applications/UE_5.8}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor` with the same arguments.
- `run_checks.py` needs only built-in plugins. `run_revision_regression.py` (all current combat suites) and the combat/economy checks also need the built GroupBEditor plugin: add `-PLUGIN=<built>/GroupBEditor.uplugin -EnablePlugins=GroupBEditor,...`.
- Results land in `Saved/GroupB/*.json` (ignored); failures in `*-error.txt`. Read them, plus `Saved/Logs/Ghost_Protocol_Game.log`, rather than assuming success.
- Report Blueprint compile errors/warnings. Automated checks do not replace the human playtest items in `Docs/GroupB/TESTING.md`, so don't tick those.

## Conventions
- Commit messages: conventional style (`feat:`, `fix:`, `docs:`), lowercase summary.
- Update the relevant `Docs/GroupB/*.md` and `Validation/` evidence when behavior or test results change.

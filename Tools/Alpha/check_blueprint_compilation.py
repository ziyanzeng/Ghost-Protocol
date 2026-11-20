"""Compile project Blueprints without saving or regenerating their graphs.

Run with the optional GroupBEditor helper in an editor with PIE stopped.
The report includes compiler warnings as well as errors; compilation is not
visual or gameplay acceptance.
"""
import json
from pathlib import Path
import unreal

assert not unreal.EditorLevelLibrary.get_game_world(), 'Stop PIE before compiling.'
root = Path(unreal.Paths.project_dir()).resolve()
results = []
registry = unreal.AssetRegistryHelpers.get_asset_registry()
for data in registry.get_assets_by_path('/Game', recursive=True):
    if str(data.asset_class_path.asset_name) not in ['Blueprint', 'WidgetBlueprint', 'AnimBlueprint']:
        continue
    path = str(data.package_name)
    result = json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='compile', asset=path))))
    results.append(dict(asset=path, **result))
report = dict(
    passed=all(not r.get('error') and r.get('compile_errors') == 0 for r in results),
    assets=len(results),
    warnings=sum(r.get('compile_warnings', 0) for r in results),
    results=results,
    limitation='Compiler verification only; no assets are saved by this check.')
(root / 'Saved/Alpha/blueprint-compilation.json').write_text(json.dumps(report, indent=2))
assert report['passed'], 'Blueprint compilation failed; inspect the report.'

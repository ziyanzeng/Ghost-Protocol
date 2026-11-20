"""Read FabAssetLab shot/reload sound and muzzle-effect dependencies; save no assets.

Run in the source project's Python commandlet. The resulting closure contains
presentation data and the short-lived muzzle actor only, never lab gameplay.
"""
import json
from pathlib import Path
import unreal

root = Path(unreal.Paths.project_dir()).resolve()
out = root / 'Saved/AlphaFeedbackExport'
out.mkdir(parents=True, exist_ok=True)
roots = ['/Game/RelayNine/Armory/Effects/BP_ShotFlash',
         '/Game/COMBAT_EQS_AI/Effects/P_Muzzle_Large']
for folder, prefix, reload_names in [
    ('AssaultRifle', 'ar', ['01_magOut', '02_magDraw', '03_magIn', '04_charge']),
    ('Handgun', 'hgn', ['01_slideLock', '02_magOut', '03_magDraw', '04_magIn', '05_charge']),
]:
    base = f'/Game/FreeWeaponSFX/Cue/{folder}'
    roots += [f'{base}/Gunshots/sfx_wpn_{prefix}_gunshot_{i:02d}_Cue' for i in range(1, 4)]
    roots += [f'{base}/Reload/sfx_wpn_{prefix}_reload_{name}_Cue' for name in reload_names]

registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
options = unreal.AssetRegistryDependencyOptions(
    include_hard_package_references=True, include_soft_package_references=False,
    include_searchable_names=False, include_soft_management_references=False,
    include_hard_management_references=False)
assets, pending = {}, list(roots)
while pending:
    package = pending.pop()
    if package in assets or not package.startswith('/Game/'):
        continue
    asset = unreal.load_asset(package)
    assert asset, package
    dependencies = [str(x) for x in registry.get_dependencies(package, options)]
    assets[package] = dict(asset_class=asset.get_class().get_name(), dependencies=dependencies)
    pending.extend(dependencies)
(out / 'source-dependencies.json').write_text(json.dumps(dict(roots=roots, assets=assets), indent=2) + '\n')
unreal.log('ALPHA_WEAPON_FEEDBACK_DEPENDENCIES_READY ' + str(len(assets)))

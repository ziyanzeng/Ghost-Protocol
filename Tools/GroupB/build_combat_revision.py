"""Incrementally author approved combat changes; saved gameplay remains Blueprint-only.
Set REVISION_STAGE to enemies / hitzones / weapons / recoil / all in the editor queue.
Dependent layers are reapplied so an incremental rebuild cannot revert later behavior.
"""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_revision'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
stage=globals().get('REVISION_STAGE','all')
# Git LFS lockable files become read-only after commits. Only known revision targets.
for folder in ['Content/GroupB/AI','Content/GroupC/UI','Content/GroupB/Enemies','Content/GroupB/Waves','Content/GroupB/Testing','Content/GroupB/UI','Content/Variant_Shooter/Blueprints/Pickups']:
    for path in (ROOT/folder).rglob('*.uasset'):path.chmod(path.stat().st_mode|0o200)
if stage in ['enemies','all']:
    exec((ROOT/'Tools/GroupB/revise_enemies.py').read_text());enemy_revision()
    exec((ROOT/'Tools/GroupB/revise_waves.py').read_text());wave_revision()
if stage in ['enemies','hitzones','all']:
    exec((ROOT/'Tools/GroupB/revise_hitzones.py').read_text());hitzone_revision()
if stage in ['enemies','hitzones','all']:
    exec((ROOT/'Tools/GroupB/revise_tactics.py').read_text());tactical_revision()
    TACTICAL_DEFINITIONS_ONLY=True
    exec((ROOT/'Tools/GroupB/build_tactical_demo.py').read_text());observation_graphs()
    TACTICAL_DEFINITIONS_ONLY=False
if stage in ['weapons','all']:
    exec((ROOT/'Tools/GroupB/revise_weapons.py').read_text());weapon_revision()
    exec((ROOT/'Tools/GroupB/revise_settings.py').read_text());settings_revision()
    exec((ROOT/'Tools/GroupB/revise_hud.py').read_text());revision_hud()
if stage in ['weapons','recoil','all']:
    exec((ROOT/'Tools/GroupB/revise_weapons.py').read_text())
    exec((ROOT/'Tools/GroupB/revise_recoil.py').read_text());recoil_revision()
if stage in ['weapons','all'] and unreal.EditorAssetLibrary.does_asset_exist('/Game/GroupC/Testing/BP_ShopTest_PlayerController'):
    exec((ROOT/'Tools/GroupB/fix_shop_input.py').read_text())
if stage in ['enemies','hitzones','all'] and unreal.load_asset('/Game/GroupB/Robots/Vision/SK_Vision'):
    exec((ROOT/'Tools/GroupB/robot_runtime.py').read_text())
unreal.log('GROUPB_REVISION_'+stage.upper()+'_BUILT')

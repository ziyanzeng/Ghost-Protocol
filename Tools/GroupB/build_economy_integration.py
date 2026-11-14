"""Update only combat adapters, wallet postcondition and one terminal.

Does not regenerate the arena geometry, navigation, enemies or wave director.
Run with the optional GroupBEditor plugin and built-in Python/editor scripting.
"""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
COMBAT_DEFINITIONS_ONLY=True
exec((ROOT/'Tools/GroupB/build_combat_ring.py').read_text())
globals().pop('COMBAT_DEFINITIONS_ONLY',None)
setup_economy();player();controller();hud();harden_wallet()
for asset in [CP,CPC,CGM,CHUD,WALLET,TERMINAL]:
    assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)
REVISION_STAGE='weapons'
exec((ROOT/'Tools/GroupB/build_combat_revision.py').read_text())
level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert level.load_level(MAP)
place_terminal()
assert level.save_current_level()
unreal.log('GROUPB_ECONOMY_INTEGRATED')

"""Author the one-shot Alpha shotgun flash with Unreal's NiagaraToolsets plugin."""

import json
from pathlib import Path
import sys

import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT / 'Tools/Alpha'), str(ROOT / 'Tools/GroupB')]
from add_shop_weapons import SHOTGUN
from blueprint_patches import save
from graph import run


FAB_MUZZLE = '/Game/MuzzleFlash/MuzzleFlash/Niagara/NS_MuzzleFlash'
SHOTGUN_MUZZLE = '/Game/Alpha/Weapons/Effects/NS_AlphaShotgunMuzzle'
TOOLSET = 'NiagaraToolsets.NiagaraToolset_System'
ONCE = 'ENiagara_EmitterStateOptions::NewEnumerator1'


def tool(name, **arguments):
    result = u.ToolsetRegistry.execute_tool(TOOLSET, name, json.dumps(arguments))
    assert result.is_complete and not result.error, (name, result.error)
    return json.loads(result.value)['returnValue']


def stack_input(system, name, emitter=''):
    return dict(
        system={'refPath': system.get_path_name()}, emitterName=emitter,
        scriptName='EmitterUpdateScript' if emitter else 'SystemUpdateScript',
        moduleName='EmitterState' if emitter else 'SystemState',
        rendererIndex=-1, inputNameStack=[name],
    )


def set_once(system, emitter=''):
    ref = stack_input(system, 'Loop Behavior', emitter)
    selection = tool('GetStackInputData', stackInputRef=ref)
    if selection['value']['enumName'] != ONCE:
        selection['value'].update(enumName=ONCE, displayName='Once')
        selected = tool('SetStackInputData', stackInputRef=ref, inputData=selection)
        assert selected['value']['enumName'] == ONCE, (emitter, selected)


def build_muzzle_asset():
    assert u.ToolsetRegistry.is_toolset_registered(TOOLSET), 'Enable the NiagaraToolsets editor plugin.'
    library = u.EditorAssetLibrary
    flash = (u.load_asset(SHOTGUN_MUZZLE) if library.does_asset_exist(SHOTGUN_MUZZLE)
             else library.duplicate_asset(FAB_MUZZLE, SHOTGUN_MUZZLE))
    assert isinstance(flash, u.NiagaraSystem)
    summary = tool('GetSystemSummary', system={'refPath': flash.get_path_name()})

    # The Fab preview loops both the system and its self-managed emitters.
    # Keep each original burst and its particle lifetimes, then let pooling reclaim it.
    set_once(flash)
    for emitter in summary['emitters']:
        set_once(flash, emitter['emitterName'])

    duration = tool('GetStackInputData',
                    stackInputRef=stack_input(flash, 'Loop Duration', 'DirectionalBurst'))
    assert duration['value']['linkedVariable']['name'] == 'User.Delay', duration
    tool('SetStackInputData', stackInputRef=stack_input(flash, 'Loop Duration'), inputData=duration)
    assert library.save_loaded_asset(flash, only_if_is_dirty=False)
    return flash


def main():
    flash = build_muzzle_asset()
    (ROOT / 'Saved/GroupB').mkdir(parents=True, exist_ok=True)
    run('defaults', SHOTGUN, props={'AlphaNiagaraMuzzle': flash.get_path_name()})
    save(SHOTGUN)


if __name__ == '__main__':
    main()

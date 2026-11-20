"""INT-002: repair Michael's component-inventory wiring in place.

Editor-only, one-time migration of Weapons_System 92accac. This does NOT rebuild
BP_ShooterCharacter, change its parent, replace widget/level assets or import
Group B test weapon actors. Source functions and presentation remain intact.
Run through the editor queue; review Docs/Alpha/INTEGRATION.md before rerunning.
"""
import json
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
CHARACTER = '/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
WEAPON = '/Game/_Project/Props/Weapons/BP_WeaponMaster'
RIFLE = '/Game/_Project/Props/Weapons/BP_KA47_X'
ACTIVE = 'Active Weapon Component'
MARKER = 'INT-002: Component inventory wiring repair'
OUT = ROOT / 'Saved/Alpha'


def request(action, asset=CHARACTER, **kw):
    result = json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action, asset=asset, **kw))))
    if result.get('error') or result.get('errors'):
        raise RuntimeError(json.dumps(result))
    return result


def main():
    before = request('inspect')
    graph = next(g for g in before['graphs'] if g['name'] == 'EventGraph')
    if any(n.get('comment') == MARKER for n in graph['nodes']):
        raise RuntimeError('INT-002 is already applied. Review later manual edits; do not regenerate this graph.')
    (OUT / 'inventory-before.json').write_text(json.dumps(before, indent=2))
    # Only these invalid map-as-object references and their typed reroutes are
    # removed. The source map, lookup/store functions and all other nodes remain.
    removed = [
        '69AB60F9456A5EE7ECECEAB5A7834597',  # old pickup component incorrectly read as map
        '43D6A0524E6CFA17FFCC81B153249E6F',  # incorrectly assigns a component to map
        'BBA9D8394344972E65611C8186DBE3D2',  # firing component incorrectly read as map
        'FD5289F94BBE158ED4DF49B1480D6D59',  # range component incorrectly read as map
        'CA0FAE4A411CB8558AB680B193D32F47',
        'CD6B899A4D349D7527BF489394347BDA',
        'D4318834419A10FFBB00298EEF86CA0B',
    ]
    assert set(removed).issubset({n['id'] for n in graph['nodes']}), 'Source graph changed; inspect before patching.'
    # This intermediate compile still reports the source's known Map errors.
    request('var', name=ACTIVE, type='object', subtype=WEAPON+'.BP_WeaponMaster_C',
            category='Alpha | Inventory', default='')
    nodes = [
        dict(id='Remember equipped component', kind='set', name=ACTIVE, x=3200, y=2500),
        dict(id='Equipped component for firing', kind='get', name=ACTIVE, x=3800, y=3400),
        dict(id='Store component in existing inventory map', kind='call',
             function='Set Weapon of Type', x=4300, y=2500),
        dict(id='Previous equipped component', kind='get', name=ACTIVE, x=-1300, y=2600),
        dict(id='Has previous equipped component', kind='call',
             **{'class':'/Script/Engine.KismetSystemLibrary'}, function='IsValid', x=-1000, y=2600),
        dict(id='Holster only when equipped', kind='branch', x=-650, y=2500),
        dict(id='Hide previous equipped component', kind='call',
             **{'class':'/Script/Engine.SceneComponent'}, function='SetVisibility', x=-300, y=2400,
             defaults={'bNewVisibility':'false','bPropagateToChildren':'true'}),
        dict(id=MARKER, kind='comment', text=MARKER, x=-1450, y=2150, w=6100, h=140),
        dict(id='Inventory repair explanation', kind='comment',
             text='Michael\'s _Weapons map and Get/Set Weapon of Type are retained. Lookup selects the old slot component; Add Component supplies the new object. Active Weapon Component is an equipped reference, not a second inventory. Mesh, socket, pose and attach rules are unchanged.',
             x=-1450,y=3700,w=6100,h=200),
    ]
    lookup='A950EE9A44C54276EEA02EAFC2206007'
    slot='274659214C4F31B9238B91A96E329144'
    added='038A0795436BA9DA0B29608BD6CA427B'
    attach='BCD40C1B42CFA083C0AE038D21ED496C'
    links = [
        [slot,'Weapon Class',lookup,'Weapon Type'],
        [lookup,'Has Weapon of Type','97E4210C48ABD566A84AECAE77251926','Condition'],
        [lookup,'Current Weapon of Type','720E185A474A8FF669CC63851CD26F92','self'],
        [lookup,'Current Weapon of Type','4C8124AD4FB389D44C697D9C7BF140B7','self'],
        [added,'then','Remember equipped component','execute'],
        [added,'ReturnValue','Remember equipped component',ACTIVE],
        ['Remember equipped component','then','D635019749189F9B9E8EB7B9C8D951B0','execute'],
        ['Remember equipped component','Output_Get','4E7A7FDA4EA072EB6EC2E08711FBDB9A','self'],
        ['Remember equipped component','Output_Get','9E55D08942442B1BF62BA3804A1C46C7','self'],
        ['Remember equipped component','Output_Get',attach,'self'],
        [attach,'then','Store component in existing inventory map','execute'],
        [slot,'Weapon Class','Store component in existing inventory map','WeaponType'],
        ['Remember equipped component','Output_Get','Store component in existing inventory map','WeaponToSet'],
        ['730237864200A2142F35CE84F5B9EFC2','then','Holster only when equipped','execute'],
        ['Previous equipped component',ACTIVE,'Has previous equipped component','Object'],
        ['Has previous equipped component','ReturnValue','Holster only when equipped','Condition'],
        ['Holster only when equipped','then','Hide previous equipped component','execute'],
        ['Holster only when equipped','else','0C63F4844F85CFEF6F01139AC6601488','execute'],
        ['Previous equipped component',ACTIVE,'Hide previous equipped component','self'],
        ['Hide previous equipped component','then','0C63F4844F85CFEF6F01139AC6601488','execute'],
    ]
    for target in ['8AC6CD8345E6D67F10F4948BD72433B2','5016938B4E3E387CD37B1F8D688DFDAD',
                   '3CD465504653A3FB795375A7AB7F1B1C','9FEAB9184A0869DE125DA08D4C0C75E0']:
        links.append(['Equipped component for firing',ACTIVE,target,'self'])
    result = request('graph', graph='EventGraph', clear=False, remove_guids=removed, nodes=nodes, links=links)
    assert result.get('compile_errors') == 0, json.dumps(result.get('messages'))
    # Both source guns were SECONDARY. Put KA47 in PRIMARY so the source map
    # can retain both carried components instead of replacing the pistol.
    rifle_result=request('defaults',RIFLE,props={'Weapon Class':'NewEnumerator1'})
    assert rifle_result.get('compile_errors') == 0, rifle_result
    after=request('inspect')
    after_graph=next(g for g in after['graphs'] if g['name']=='EventGraph')
    retained={n['id'] for n in after_graph['nodes']}
    expected={n['id'] for n in graph['nodes']} - set(removed)
    assert expected.issubset(retained), 'An unrelated source node was removed'
    # Every other graph remains byte-for-byte equal in the inspection export.
    assert [g for g in before['graphs'] if g['name']!='EventGraph'] == [g for g in after['graphs'] if g['name']!='EventGraph']
    for asset in [CHARACTER,RIFLE]:
        disk=ROOT/'Content'/(asset.removeprefix('/Game/')+'.uasset')
        disk.chmod(disk.stat().st_mode|0o200)
        assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)
    (OUT/'inventory-after.json').write_text(json.dumps(after,indent=2))
    report=dict(repair='INT-002',source='92accac0a98ecf968f8a1f381982ffd92c223776',
                source_event_nodes=len(graph['nodes']),preserved_event_nodes=len(expected),
                removed_invalid_nodes=removed,other_graphs_unchanged=True,
                compile_errors=result['compile_errors'],compile_warnings=result['compile_warnings'],
                messages=result.get('messages',[]),
                visual_and_runtime_acceptance='pending')
    (OUT/'inventory-repair.json').write_text(json.dumps(report,indent=2))


main()

"""INT-003: connect the teammate-authored rifle pose to its existing enum slot.

Changes one AnimGraph connection; preserves state machines, clips, mesh, sockets
and character attachment. Refuses to overwrite a later manually changed slot.
"""
import json
from pathlib import Path
import unreal

ROOT=Path(unreal.Paths.project_dir()).resolve()
ASSET='/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed'
BLEND='7D618BE348714621F80FE58899723BB2'
RIFLE='9D7E674549963563C9F151BD934EAD63'
OLD_PISTOL='327B486649B0D5BFA20ABB9DDCCA2D98'


def request(action, asset=ASSET, **kw):
    result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action,asset=asset,**kw))))
    assert not result.get('error') and not result.get('errors') and not result.get('compile_errors'), result
    return result


before=request('inspect')
graph=next(g for g in before['graphs'] if g['name']=='AnimGraph')
nodes={n['id']:n for n in graph['nodes']}
assert "SK_KA47_X_Anims" in nodes[RIFLE]['title']
assert any(e['direction']=='in' and e['pin']=='BlendPose_3' and e['node']==OLD_PISTOL
           for e in nodes[BLEND]['edges']), 'Source pose connection changed; inspect before patching.'
result=request('graph',graph='AnimGraph',clear=False,nodes=[dict(
    id='INT-003: use the existing rifle pose',kind='comment',
    text='INT-003: Assault Rifle now uses Michael\'s existing SK_KA47_X_Anims cached pose. The source connected the pistol cache to both Pistol and Assault Rifle. No clips, state machines, sockets or mesh offsets were replaced.',
    x=nodes[RIFLE]['x']-80,y=nodes[RIFLE]['y']-200,w=1700,h=140)],
    links=[[RIFLE,'Pose',BLEND,'BlendPose_3']])
after=request('inspect')
assert {n['id'] for n in graph['nodes']}.issubset({n['id'] for n in next(g for g in after['graphs'] if g['name']=='AnimGraph')['nodes']})
assert [g for g in before['graphs'] if g['name']!='AnimGraph']==[g for g in after['graphs'] if g['name']!='AnimGraph']
disk=ROOT/'Content/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.uasset'
disk.chmod(disk.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(ASSET,only_if_is_dirty=False)
(ROOT/'Saved/Alpha/weapon-pose-repair.json').write_text(json.dumps(dict(
    repair='INT-003',source='92accac0a98ecf968f8a1f381982ffd92c223776',
    changed_connection=dict(from_node=RIFLE,from_pin='Pose',to_node=BLEND,to_pin='BlendPose_3'),
    original_nodes_retained=len(graph['nodes']),other_graphs_unchanged=True,
    compile_errors=result['compile_errors'],compile_warnings=result['compile_warnings'],messages=result.get('messages',[]),
    visual_acceptance='pending'),indent=2))
character=request('inspect','/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter')
(ROOT/'Saved/Alpha/inventory-layout-before.json').write_text(json.dumps(character,indent=2))

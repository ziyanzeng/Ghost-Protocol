"""INT-003: attach the component weapon to the visible first-person skeleton.

Keep Michael's socket name and snap rules. Both hand mesh and weapon use the
same first-person projection; no hand/weapon transform offsets are invented.
"""
import json
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
ASSET='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'

def request(action,**kw):
 r=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action,asset=ASSET,**kw))))
 assert not r.get('error') and not r.get('errors') and not r.get('compile_errors'),r
 return r

before=request('inspect')
g=next(g for g in before['graphs'] if g['name']=='EventGraph')
nodes={n['id']:n for n in g['nodes']}
attach='BCD40C1B42CFA083C0AE038D21ED496C'
assert any(e['pin']=='Parent' and e['node']=='EE64A1D6481A02496BE2A1A11A358777' for e in nodes[attach]['edges']), 'Attachment already edited'
store=next(n['id'] for n in g['nodes'] if n['comment']=='Store component in existing inventory map')
active=next(n['id'] for n in g['nodes'] if n['comment']=='Remember equipped component')
result=request('graph',graph='EventGraph',clear=False,nodes=[
 dict(id='Visible first person hands',kind='get',name='FirstPersonMesh',x=350,y=2650),
 dict(id='Match the hands first person projection',kind='call',
      **{'class':'/Script/Engine.PrimitiveComponent'},function='SetFirstPersonPrimitiveType',
      x=1300,y=2224,defaults={'Value':'FirstPerson'}),
 dict(id='INT-003: matching hand and weapon attachment',kind='comment',
      text='INT-003: Use the visible FirstPersonMesh and its projection for the component gun. Keep the authored Socket Name, mesh, snap rules and transforms. World-space CharacterMesh0 follows a different pose and projection.',
      x=200,y=2800,w=2200,h=150),
],links=[['Visible first person hands','FirstPersonMesh',attach,'Parent'],
         [attach,'then','Match the hands first person projection','execute'],
         [active,'Output_Get','Match the hands first person projection','self'],
         ['Match the hands first person projection','then',store,'execute']])
request('layout',graph='EventGraph',nodes=[dict(id=store,x=1800,y=2224)])
after=request('inspect')
assert {n['id'] for n in g['nodes']}.issubset({n['id'] for n in next(g for g in after['graphs'] if g['name']=='EventGraph')['nodes']})
assert unreal.EditorAssetLibrary.save_asset(ASSET,only_if_is_dirty=False)
# Update the existing rig comment so it describes the repaired behavior.
rig=unreal.load_asset('/Game/FirstPerson/Anims/CtrlRig_FPWarp');model=rig.get_all_models()[0]
controller=rig.get_controller(model)
comment=next(n for n in model.get_nodes() if n.get_name()=='EdGraphNode_Comment_3')
assert controller.set_comment_text(comment,'Alpha INT-003: preserve animated shoulder transforms. Unconnected Value inputs previously moved both upper arms to the origin. Existing transform getters now supply each matching arm.',18,False,False)
assert unreal.EditorAssetLibrary.save_asset('/Game/FirstPerson/Anims/CtrlRig_FPWarp',only_if_is_dirty=False)
(ROOT/'Saved/Alpha/weapon-attachment-repair.json').write_text(json.dumps(dict(
 repair='INT-003',source='92accac0a98ecf968f8a1f381982ffd92c223776',
 original_nodes_retained=len(g['nodes']),socket_and_snap_rules_unchanged=True,
 compile_errors=result['compile_errors'],compile_warnings=result['compile_warnings'],
 visual_acceptance='pending'),indent=2))

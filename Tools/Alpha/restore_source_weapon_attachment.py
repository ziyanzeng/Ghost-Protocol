"""Withdraw the Alpha attachment experiment and restore Michael's source path.

A controlled PIE comparison showed that FirstPersonMesh attachment clips the
weapon at the camera. Keep original CharacterMesh0/socket/snap configuration.
"""
import json,pathlib,unreal
root=pathlib.Path(unreal.Paths.project_dir()).resolve();asset='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
def request(action,**kw):
 result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action,asset=asset,**kw))))
 assert not any(result.get(k) for k in ['error','errors','compile_errors']),result
 return result
before=request('inspect');graph=next(g for g in before['graphs'] if g['name']=='EventGraph');by_comment={n['comment']:n for n in graph['nodes'] if n.get('comment')}
added=['Visible first person hands','Match the hands first person projection','INT-003: Use the visible FirstPersonMesh and its projection for the component gun. Keep the authored Socket Name, mesh, snap rules and transforms. World-space CharacterMesh0 follows a different pose and projection.']
remove=[by_comment[name]['id'] for name in added]
attach='BCD40C1B42CFA083C0AE038D21ED496C';source_mesh='EE64A1D6481A02496BE2A1A11A358777'
getter=next(n for n in graph['nodes'] if n['id']==source_mesh);pin=next(p['name'] for p in getter['pins'] if p['direction']=='out')
store=by_comment['Store component in existing inventory map']['id']
result=request('graph',graph='EventGraph',clear=False,remove_guids=remove,nodes=[],links=[[source_mesh,pin,attach,'Parent'],[attach,'then',store,'execute']])
after=next(g for g in request('inspect')['graphs'] if g['name']=='EventGraph')
assert {n['id'] for n in graph['nodes']}-set(remove)=={n['id'] for n in after['nodes']}
p=root/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset';p.chmod(p.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)
(root/'Saved/Alpha/source-attachment-restoration.json').write_text(json.dumps(dict(source='92accac0a98ecf968f8a1f381982ffd92c223776',restored_parent='CharacterMesh0',source_socket_and_snap_rules_retained=True,removed_only_three_alpha_experiment_nodes=True,compile_errors=result['compile_errors'],visual_acceptance='Gun position improved in controlled comparison; hand alignment and full gameplay remain pending'),indent=2))

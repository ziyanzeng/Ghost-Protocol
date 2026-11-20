"""Bound Alpha health at zero while retaining the source damage/death graph."""
import json,pathlib,unreal
root=pathlib.Path(unreal.Paths.project_dir()).resolve()
p='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
r=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='inspect',asset=p))))
g=next(g for g in r['graphs'] if g['name']=='EventGraph');nodes={n['id']:n for n in g['nodes']}
target=nodes['5AD1481D4ED9AAEF19E9B8AC1F9B394F'];edge=next(e for e in target['edges'] if e['pin']=='Current HP' and e['direction']=='in')
assert edge['node']=='0699D2774164C480F483549242AC2362','Source damage path changed; inspect before applying.'
request=dict(action='graph',asset=p,graph='EventGraph',clear=False,nodes=[
 dict(id='Alpha health lower bound',kind='call',**{'class':'/Script/Engine.KismetMathLibrary'},function='FMax',defaults={'B':'0'},x=target.get('x',0)-800,y=target.get('y',0)+300),
 dict(id='Alpha or source damage value',kind='call',**{'class':'/Script/Engine.KismetMathLibrary'},function='SelectFloat',x=target.get('x',0)-400,y=target.get('y',0)+300),
 dict(id='Alpha health enabled',kind='get',name='AlphaRunActive',x=target.get('x',0)-800,y=target.get('y',0)+600),
],links=[[edge['node'],edge['other_pin'],'Alpha health lower bound','A'],['Alpha health lower bound','ReturnValue','Alpha or source damage value','A'],[edge['node'],edge['other_pin'],'Alpha or source damage value','B'],['Alpha health enabled','AlphaRunActive','Alpha or source damage value','bPickA'],['Alpha or source damage value','ReturnValue',target['id'],'Current HP']])
result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(request)))
assert not any(result.get(k) for k in ['error','errors','compile_errors']),result
path=root/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset';path.chmod(path.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(p,only_if_is_dirty=False)

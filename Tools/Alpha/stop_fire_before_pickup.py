"""Prevent a holstered automatic component retaining a held trigger on pickup."""
import json,pathlib,unreal
root=pathlib.Path(unreal.Paths.project_dir()).resolve()
a='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
def r(action,**kw):
 x=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action,asset=a,**kw))))
 assert not x.get('error') and not x.get('errors') and not x.get('compile_errors'),x
 return x
g=next(g for g in r('inspect')['graphs'] if g['name']=='EventGraph')
n={n['comment']:n for n in g['nodes'] if n.get('comment')}
assert 'Stop trigger before pickup equip' not in n
r('graph',graph='EventGraph',clear=False,nodes=[dict(id='Stop trigger before pickup equip',kind='call',**{'class':'/Game/_Project/Props/Weapons/BP_WeaponMaster.BP_WeaponMaster_C'},function='StopFiring',x=-4550,y=2500)],links=[
[n['Holster only when equipped']['id'],'then','Stop trigger before pickup equip','execute'],
[n['Previous equipped component']['id'],'Active Weapon Component','Stop trigger before pickup equip','self'],
['Stop trigger before pickup equip','then',n['Hide previous equipped component']['id'],'execute']])
f=root/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset';f.chmod(f.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(a,only_if_is_dirty=False)

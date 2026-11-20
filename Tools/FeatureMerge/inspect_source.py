"""Read-only snapshot of the twelve assets touched by Weapons_System 33fd007."""
import json
from pathlib import Path
import unreal
root=Path(unreal.Paths.project_dir()).resolve()
assets=['FirstPerson/Blueprints/BP_FirstPersonCharacter','GroupB/Testing/BP_TestPlayer','Variant_Shooter/Anims/ABP_FP_Pistol','Variant_Shooter/Anims/ABP_FP_Weapon','Variant_Shooter/Blueprints/AI/BP_ShooterNPC','Variant_Shooter/Blueprints/BP_ShooterCharacter','Variant_Shooter/Blueprints/Pickups/BP_ShooterWeaponBase','_Project/Props/Weapons/BP_KA47_X','_Project/Props/Weapons/BP_SKM_Pistol','_Project/Props/Weapons/BP_WeaponMaster']
out={}
for name in assets:
 path='/Game/'+name
 try:
  item=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='inspect',asset=path))))
  bp=unreal.load_asset(path);cdo=unreal.get_default_object(bp.generated_class());values={}
  for prop in [v['name'] for v in item.get('variables',[])]+['JumpMaxCount','JumpMaxHoldTime']:
   try:values[prop]=str(cdo.get_editor_property(prop))
   except Exception:pass
  item['cdo']=values;out[path]=item
 except Exception as e:out[path]={'error':str(e)}
folder=root/'Saved/FeatureMerge';folder.mkdir(parents=True,exist_ok=True)
(folder/'snapshot.json').write_text(json.dumps(out,indent=2))

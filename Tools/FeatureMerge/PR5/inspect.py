import json
from pathlib import Path
import unreal
root=Path(unreal.Paths.project_dir()).resolve()
assert root.name=='Ghost-Protocol-Feature-Merge'
assets=['FirstPerson/Blueprints/BP_FirstPersonCharacter','GroupC/Core/BP_PlayerState','GroupC/UI/WBP_ShopItemRow','GroupC/UI/WBP_ShopMenu','Variant_Shooter/Blueprints/BP_ShooterCharacter']
out={}
for name in assets:
 path='/Game/'+name
 item=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='inspect',asset=path))))
 cdo=unreal.get_default_object(unreal.load_asset(path).generated_class());item['cdo']={}
 for v in item.get('variables',[]):
  try:item['cdo'][v['name']]=str(cdo.get_editor_property(v['name']))
  except Exception:pass
 out[path]=item
(root/'Saved/FeatureMerge/pr5-inspect.json').write_text(json.dumps(out,indent=2))
rows=unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset('/Game/GroupC/Data/DT_AlphaShopItems'))
(root/'Saved/FeatureMerge/pr5-shop.json').write_text(rows)

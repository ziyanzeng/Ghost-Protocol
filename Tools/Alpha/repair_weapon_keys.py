"""Retain the team's IMC_Weapons, remap Q and repair its E pickup action."""
from pathlib import Path
import json
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
path='/Game/Variant_Shooter/Input/IMC_Weapons'
context=unreal.load_asset(path)
settings=context.get_editor_property('default_key_mappings')
mappings=list(settings.get_editor_property('mappings'))
changes=[]
for mapping in mappings:
 action=mapping.action.get_path_name()
 key=str(unreal.InputLibrary.key_get_display_name(mapping.key))
 if action.endswith('IA_SwapWeapon.IA_SwapWeapon') and key=='Left Shift':
  key_value=unreal.Key();key_value.set_editor_property('key_name','Q');mapping.key=key_value;changes.append('IA_SwapWeapon: Left Shift -> Q')
 if action=='/Game/GroupC/Input/IA_Interact.IA_Interact' and key=='E':
  mapping.action=unreal.load_asset('/Game/Variant_Shooter/Input/Actions/IA_My_Interact')
  changes.append('E: Group C action -> existing character pickup action IA_My_Interact')
assert len(changes)==2,'Input mapping source changed; inspect instead of overwriting.'
settings.set_editor_property('mappings',mappings)
context.set_editor_property('default_key_mappings',settings)
f=ROOT/'Content/Variant_Shooter/Input/IMC_Weapons.uasset';f.chmod(f.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(path,only_if_is_dirty=False)
(ROOT/'Saved/Alpha/weapon-key-repair.json').write_text(json.dumps(dict(changes=changes,other_mappings_preserved=True,runtime_acceptance='pending'),indent=2))

"""Read the approved FabAssetLab animation dependency closure in a source commandlet. No assets are saved."""
import unreal,json,pathlib
root=pathlib.Path(unreal.Paths.project_dir()).resolve();out=root/'Saved/AlphaReloadExport';out.mkdir(parents=True,exist_ok=True)
registry=unreal.AssetRegistryHelpers.get_asset_registry();registry.search_all_assets(True)
pack='/Game/FirstPersonRifleAnimations'
roots=[pack+'/Hands/Female/SKM_FirstPersonHand_Female',pack+'/Hands/Female/SKM_GlovesHalf_Female','/Game/RelayNine/Armory/Deadghost/SK_DeadghostKA47','/Game/RelayNine/Armory/Animations/SK_FP_Pistol','/Game/RelayNine/Armory/Animations/A_FP_Pistol_Reload','/Game/RelayNine/Armory/Animations/A_FP_Pistol_Magazine']
roots += [pack+'/Animations/AS_Rifle_'+s for s in ['Idle','Walk','Sprint','Fire','Reload','Reload_Empty']]
roots += [pack+'/Animations/Weapons/AS_Weapon_Rifle_'+s for s in ['Idle','Fire','Reload','Reload_Empty']]
options=unreal.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=False,include_searchable_names=False,include_soft_management_references=False,include_hard_management_references=False)
seen={};pending=list(roots)
while pending:
 p=pending.pop()
 if p in seen or not p.startswith('/Game/'):continue
 asset=unreal.load_asset(p)
 assert asset,p
 deps=[str(x) for x in registry.get_dependencies(p,options)]
 seen[p]={'class':asset.get_class().get_name(),'dependencies':deps}
 pending += [x for x in deps if x not in seen]
info={}
for p in roots:
 a=unreal.load_asset(p);v={'class':a.get_class().get_name()}
 for prop in ['skeleton','sequence_length']:
  try:v[prop]=str(a.get_editor_property(prop))
  except:pass
 info[p]=v
out.joinpath('source-dependencies.json').write_text(json.dumps({'roots':roots,'assets':seen,'info':info},indent=2))
unreal.log('ALPHA_ANIMATION_DEPENDENCIES_READY '+str(len(seen)))

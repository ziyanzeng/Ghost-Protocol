"""Incremental licensed robot import + per-character IK retargeting (UE 5.8).
Run in editor_session after robot_blender.py and robot_poses.py. Optional ROBOT_NAMES.
Only /Game/GroupB/Robots is authored; source mannequin assets remain unchanged.
"""
import unreal,json,pathlib
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();WORK=ROOT/'Saved/GroupB';BASE='/Game/GroupB/Robots'
RIGGED=WORK/'RobotRigged' if (WORK/'RobotRigged/cap/SK_Cap.fbx').exists() else ROOT/'SourceArt/Robots'
SOURCE=WORK/'RobotSource/humanoid-robot-pack-v1.0.0';AT=unreal.AssetToolsHelpers.get_asset_tools();LIB=unreal.EditorAssetLibrary
NAMES=globals().get('ROBOT_NAMES',['cap','crimson','titan','vision'])
def asset(name,path,typ,factory):return unreal.load_asset(path+'/'+name) or AT.create_asset(name,path,typ,factory)
def save(obj):assert LIB.save_loaded_asset(obj,only_if_is_dirty=False)
def task(file,path,name,options=None):
 t=unreal.AssetImportTask();t.filename=str(file);t.destination_path=path;t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=True;t.options=options;AT.import_asset_tasks([t]);assert t.imported_object_paths,str(file);return unreal.load_asset(path+'/'+name)
# Supplemental poses derived locally from the project's Epic mannequin idle clips.
mannyskel=unreal.load_asset('/Game/Characters/Mannequins/Meshes/SK_Mannequin')
for pose in ['CrouchRifle','CoverRifle','ShieldUpper','KnifeStrike']:
 f=unreal.FbxImportUI();f.automated_import_should_detect_type=False;f.mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION;f.import_mesh=False;f.import_as_skeletal=True;f.import_animations=True;f.skeleton=mannyskel;f.import_materials=False;f.import_textures=False
 task(RIGGED/'Poses'/f'{pose}.fbx',BASE+'/SourcePoses',pose,f)
source=unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
src=asset('IK_MannySource',BASE,unreal.IKRigDefinition,unreal.IKRigDefinitionFactory());ic=unreal.IKRigController.get_controller(src);assert ic.set_skeletal_mesh(source);assert ic.apply_auto_generated_retarget_definition();ic.apply_auto_fbik();save(src)
manifest={}
for name in NAMES:
 title=name.title();path=BASE+'/'+title
 f=unreal.FbxImportUI();f.import_mesh=True;f.import_as_skeletal=True;f.import_animations=False;f.import_materials=False;f.import_textures=False;f.automated_import_should_detect_type=False;f.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH
 for key,val in [('import_uniform_scale',1.0),('import_morph_targets',False),('update_skeleton_reference_pose',True),('use_t0_as_ref_pose',False)]:f.skeletal_mesh_import_data.set_editor_property(key,val)
 mesh=task(RIGGED/name/f'SK_{title}.fbx',path,'SK_'+title,f)
 assert abs(mesh.get_bounds().box_extent.z*2-180)<.1,mesh.get_bounds()
 mat=asset('M_'+title,path,unreal.Material,unreal.MaterialFactoryNew());unreal.MaterialEditingLibrary.delete_all_material_expressions(mat);mat.set_editor_property('used_with_skeletal_mesh',True)
 for i,(suffix,prop) in enumerate([('basecolor',unreal.MaterialProperty.MP_BASE_COLOR),('normal',unreal.MaterialProperty.MP_NORMAL),('roughness',unreal.MaterialProperty.MP_ROUGHNESS),('metallic',unreal.MaterialProperty.MP_METALLIC)]):
  tex=task(SOURCE/'characters'/name/'textures'/f'{name}_{suffix}.png',path+'/Textures','T_'+title+'_'+suffix)
  tex.set_editor_property('srgb',suffix=='basecolor')
  if suffix=='normal':tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_NORMALMAP);tex.set_editor_property('flip_green_channel',True)
  save(tex)
  e=unreal.MaterialEditingLibrary.create_material_expression(mat,unreal.MaterialExpressionTextureSample,-400,i*220);e.texture=tex
  e.sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if suffix=='normal' else (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if suffix=='basecolor' else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
  unreal.MaterialEditingLibrary.connect_material_property(e,'RGB' if suffix in ['basecolor','normal'] else 'R',prop)
 unreal.MaterialEditingLibrary.recompile_material(mat);save(mat)
 mats=mesh.get_editor_property('materials')
 for i,m in enumerate(mats):m.material_interface=mat;mats[i]=m
 mesh.set_editor_property('materials',mats)
 # Independent mesh sockets retain a place for per-model grip corrections.
 spec={'action':'robot_sockets','asset':mesh.get_path_name(),'sockets':[dict(name=n,bone=b,props={'RelativeLocation':'(X=0,Y=0,Z=0)','RelativeRotation':'(Pitch=0,Yaw=0,Roll=0)'}) for n,b in [('WeaponSocket','hand_r'),('KnifeSocket','hand_r'),('ShieldSocket','hand_l')]]}
 result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(spec)));assert not result.get('error'),result
 for n in ['WeaponSocket','KnifeSocket','ShieldSocket']:assert mesh.find_socket(n),n
 # Engine reduction builds two lower detail meshes, retaining bone weights.
 sub=unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
 assert sub.regenerate_lod(mesh,new_lod_count=3,regenerate_even_if_imported=True,generate_base_lod=False)
 save(mesh);save(mesh.get_editor_property('skeleton'))
 rig=asset('IK_'+title,path,unreal.IKRigDefinition,unreal.IKRigDefinitionFactory());ic=unreal.IKRigController.get_controller(rig);assert ic.set_skeletal_mesh(mesh);assert ic.apply_auto_generated_retarget_definition();ic.apply_auto_fbik();save(rig)
 rt=asset('RTG_Manny_'+title,path,unreal.IKRetargeter,unreal.IKRetargetFactory());c=unreal.IKRetargeterController.get_controller(rt)
 c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE,src);c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET,rig);c.remove_all_ops();c.add_default_ops();c.auto_map_chains(unreal.AutoMapChainType.EXACT,True)
 c.reset_retarget_pose(c.get_current_retarget_pose_name(unreal.RetargetSourceOrTarget.TARGET),[],unreal.RetargetSourceOrTarget.TARGET);c.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET);save(rt)
 paths=[]
 for weapon in ['Rifle','Pistol']:
  paths += [f'/Game/Characters/Mannequins/Anims/{weapon}/{anim}' for anim in [f'MF_{weapon}_Idle_ADS',f'Walk/MF_{weapon}_Walk_Fwd',f'Jog/MF_{weapon}_Jog_Fwd',f'MM_{weapon}_Fire']]
 paths += ['/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01','/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Lgt_01']
 paths += [BASE+'/SourcePoses/'+x for x in ['CrouchRifle','CoverRifle','ShieldUpper','KnifeStrike']]
 inputs=unreal.IKRetargetBatchOperationInputs();inputs.assets_to_retarget=[LIB.find_asset_data(x) for x in paths];inputs.source_mesh=source;inputs.target_mesh=mesh;inputs.ik_retarget_asset=rt;inputs.target_path=path+'/Anims';inputs.prefix=title+'_';inputs.include_referenced_assets=False;inputs.overwrite_existing_files=True
 results=unreal.IKRetargetBatchOperation.run_batch_retarget(inputs);assert len(results)==len(paths),(title,len(results),len(paths))
 for a in results:LIB.save_asset(str(a.package_name))
 manifest[title]={'height_cm':mesh.get_bounds().box_extent.z*2,'lod_count':sub.get_lod_count(mesh),'animations':[str(a.package_name) for a in results]}
(WORK/'robot-import-report.json').write_text(json.dumps(manifest,indent=2))
unreal.log('ROBOT_ASSETS_READY '+','.join(NAMES))

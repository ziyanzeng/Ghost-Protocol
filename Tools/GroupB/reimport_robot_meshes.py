"""Reimport corrected weights without rebuilding animations, gameplay or map geometry."""
import unreal,pathlib,json
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();WORK=ROOT/'Saved/GroupB';AT=unreal.AssetToolsHelpers.get_asset_tools()
for title in globals().get('ROBOT_MESH_NAMES',['Cap','Crimson','Titan','Vision']):
 path='/Game/GroupB/Robots/'+title;old=unreal.load_asset(path+'/SK_'+title);assert old
 f=unreal.FbxImportUI();f.import_mesh=True;f.import_as_skeletal=True;f.import_animations=False;f.import_materials=False;f.import_textures=False;f.automated_import_should_detect_type=False;f.mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH;f.skeleton=old.get_editor_property('skeleton')
 f.skeletal_mesh_import_data.set_editor_property('update_skeleton_reference_pose',False)
 t=unreal.AssetImportTask();t.filename=str(WORK/'RobotRigged'/title.lower()/('SK_'+title+'.fbx'));t.destination_path=path;t.destination_name='SK_'+title;t.automated=True;t.replace_existing=True;t.save=True;t.options=f;AT.import_asset_tasks([t])
 mesh=unreal.load_asset(path+'/SK_'+title);mats=mesh.get_editor_property('materials')
 for i,m in enumerate(mats):m.material_interface=unreal.load_asset(path+'/M_'+title);mats[i]=m
 mesh.set_editor_property('materials',mats)
 spec={'action':'robot_sockets','asset':mesh.get_path_name(),'sockets':[dict(name=n,bone=b) for n,b in [('WeaponSocket','hand_r'),('KnifeSocket','hand_r'),('ShieldSocket','hand_l')]]}
 result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(spec)));assert not result.get('error'),result
 assert unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(mesh)==3
 assert unreal.EditorAssetLibrary.save_loaded_asset(mesh)
unreal.log('ROBOT_WEIGHTS_REIMPORTED')

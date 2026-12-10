"""Import the user-selected cinematic pistol after local rigid rigging."""
import unreal as u,json,sys
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import save
FOLDER='/Game/Alpha/Weapons/Pistol001';PATH=FOLDER+'/SK_Pistol001'
t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Pistol001/SK_Pistol001.fbx');t.destination_path=FOLDER;t.destination_name='SK_Pistol001';t.automated=True;t.replace_existing=True;t.save=True
f=u.FbxImportUI();f.import_mesh=True;f.import_as_skeletal=True;f.import_animations=False;f.import_materials=False;f.import_textures=False;f.automated_import_should_detect_type=False;f.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
f.skeletal_mesh_import_data.set_editor_property('import_uniform_scale',1.);f.skeletal_mesh_import_data.set_editor_property('update_skeleton_reference_pose',True);t.options=f
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);mesh=u.load_asset(PATH);assert isinstance(mesh,u.SkeletalMesh),t.imported_object_paths
m=u.load_asset(FOLDER+'/M_Pistol001Metal') or u.AssetToolsHelpers.get_asset_tools().create_asset('M_Pistol001Metal',FOLDER,u.Material,u.MaterialFactoryNew())
lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m);m.set_editor_property('used_with_skeletal_mesh',True)
c=lib.create_material_expression(m,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(.045,.055,.065,1));lib.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
for val,prop in [(.7,u.MaterialProperty.MP_METALLIC),(.38,u.MaterialProperty.MP_ROUGHNESS)]:
 n=lib.create_material_expression(m,u.MaterialExpressionConstant);n.set_editor_property('r',val);lib.connect_material_property(n,'',prop)
lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
mats=mesh.materials
for i,v in enumerate(mats):v.material_interface=m;mats[i]=v
mesh.set_editor_property('materials',mats)
sub=u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem);sub.regenerate_lod(mesh,new_lod_count=3,regenerate_even_if_imported=True,generate_base_lod=False)
save(PATH);save(mesh.get_editor_property('skeleton').get_path_name().split('.')[0])
es=u.get_editor_subsystem(u.EditorActorSubsystem);a=es.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector());c=a.skeletal_mesh_component;c.set_skeletal_mesh_asset(mesh)
report=dict(paths=list(t.imported_object_paths),bounds=str(mesh.get_bounds()),bones={str(n):str(c.get_socket_transform(n,u.RelativeTransformSpace.RTS_COMPONENT)) for n in c.get_all_socket_names()})
(ROOT/'Saved/Presentation/pistol001-import.json').write_text(json.dumps(report,indent=2));es.destroy_actor(a)

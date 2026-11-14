"""Compile project Blueprint classes and audit the imported robot package."""
import pathlib,json,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();OUT=ROOT/'Saved/GroupB'
assert unreal.EditorLevelLibrary.get_game_world() is None,'Stop PIE before compilation'
results=[]
registry=unreal.AssetRegistryHelpers.get_asset_registry()
for asset in registry.get_assets_by_path('/Game',recursive=True):
 if str(asset.asset_class_path.asset_name) not in ['Blueprint','AnimBlueprint','WidgetBlueprint']:continue
 path=str(asset.package_name)
 r=json.loads(unreal.GroupBEditorLibrary.run(json.dumps({'action':'compile','asset':path})))
 results.append(dict(asset=path,errors=r.get('compile_errors',0),warnings=r.get('compile_warnings',0),**({'error':r['error']}if r.get('error')else{})))
robots={};sub=unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for title in ['Cap','Crimson','Titan','Vision']:
 path='/Game/GroupB/Robots/'+title;mesh=unreal.load_asset(path+'/SK_'+title);mat=unreal.load_asset(path+'/M_'+title)
 clips=[str(a.package_name) for a in registry.get_assets_by_path(path+'/Anims',recursive=True) if str(a.asset_class_path.asset_name)=='AnimSequence']
 robots[title]=dict(height_cm=mesh.get_bounds().box_extent.z*2,lods=sub.get_lod_count(mesh),animations=len(clips),skeletal_material=mat.get_editor_property('used_with_skeletal_mesh'),sockets=[str(s) for s in ['WeaponSocket','KnifeSocket','ShieldSocket'] if mesh.find_socket(s)])
passed=all(not r['errors'] and not r.get('error') for r in results) and all(abs(r['height_cm']-180)<.1 and r['lods']==3 and r['animations']==14 and r['skeletal_material'] and len(r['sockets'])==3 for r in robots.values())
(OUT/'robot-asset-audit.json').write_text(json.dumps(dict(passed=passed,blueprints=results,robots=robots),indent=2))
assert passed,'See robot-asset-audit.json'

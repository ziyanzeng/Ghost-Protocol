"""Keep isolated mechanics fixtures independent of the formal start UI."""
import unreal,json,pathlib
path='/Game/Variant_Shooter/Blueprints/Alpha/Tests/BP_AlphaMechanicsTestGameMode'
for request in [dict(action='create',asset=path,parent='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode.BP_AlphaGameMode_C'),dict(action='defaults',asset=path,props={'PlayerControllerClass':'/Game/Variant_Shooter/Blueprints/BP_ShooterPlayerController.BP_ShooterPlayerController_C'})]:
 result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(request)));assert not any(result.get(k) for k in ['error','errors','compile_errors']),result
file=pathlib.Path(unreal.Paths.project_dir())/'Content'/(path.removeprefix('/Game/')+'.uasset')
if file.exists():file.chmod(file.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(path,only_if_is_dirty=False)

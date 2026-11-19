"""Real crouch/stand collision checks under a temporary ceiling; no map edits."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='robot-clearance';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
exec((ROOT/'Tools/GroupB/run_tactical_checks.py').read_text().split('def tactical_checks():')[0].replace("CHECK_SUITE='tactical'","CHECK_SUITE='robot-clearance'"))
def clearance_checks():
 while True:
  refresh()
  if DIRECTOR and prop(DIRECTOR,'ObservationReady'):break
  yield .2
 for kind,name in enumerate(['Cap','Crimson','Titan','Vision']):
  tactical_fixture();move_player((4500,0,100));e=tactical_spawn(kind,(4500,800,98));yield .2;freeze(e)
  e.character_movement.set_movement_mode(unreal.MovementMode.MOVE_WALKING);e.crouch();yield .2
  p=e.get_actor_location();floor=p.z-e.capsule_component.get_scaled_capsule_half_height()
  t=unreal.Transform(location=unreal.Vector(p.x,p.y,floor+165),scale=unreal.Vector(2,2,.2))
  game=unreal.get_default_object(unreal.GameplayStatics.static_class());ceiling=game.call_method('BeginDeferredActorSpawnFromClass',(WORLD,unreal.StaticMeshActor.static_class(),t,unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
  c=ceiling.static_mesh_component;c.set_mobility(unreal.ComponentMobility.MOVABLE);c.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS);c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_BLOCK)
  game.call_method('FinishSpawningActor',(ceiling,t,unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));yield .1
  e.un_crouch();yield .3
  record(name+' cannot stand through a low ceiling',e.capsule_component.get_scaled_capsule_half_height()==70)
  ceiling.destroy_actor();yield .3
  record(name+' stands when headroom becomes clear',e.capsule_component.get_scaled_capsule_half_height()==90)
 call(DIRECTOR,'ResetRun')
TEST_ITER=clearance_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
 unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

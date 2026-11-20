"""Explicit four-role presentation fixture in the unchanged team level.

Not normal gameplay: director state/positions are configured for inspection,
AI is stopped, and the player's hands are hidden so only enemy models are shown.
"""
import json
from pathlib import Path
import time
import traceback
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
OUT=ROOT/'Saved/Alpha/lyra-presentation-check.json'
OUT.unlink(missing_ok=True)
class LyraPresentationCheck:
 def __init__(self):
  self.phase=0;self.started=time.time();self.enemies=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
  self.kind=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
  self.fixture_actor=self.actors.spawn_actor_from_class(self.kind,unreal.Vector(0,0,0))
  self.fixture_actor.set_actor_label('TemporaryLyraPresentationFixture')
  self.levels.editor_request_begin_play()
  self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def tick(self,dt):
  try:
   if time.time()-self.started>40:raise TimeoutError('Lyra presentation fixture timed out')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world:return
   if self.phase==0:
    if unreal.GameplayStatics.get_time_seconds(world)<1:return
    self.pawn=unreal.GameplayStatics.get_player_pawn(world,0);self.pc=unreal.GameplayStatics.get_player_controller(world,0)
    self.director=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,self.kind) if a.get_name()==self.fixture_actor.get_name())
    self.director.set_editor_property('Player',self.pawn);self.director.set_editor_property('Running',True)
    self.director.set_editor_property('WaveIndex',1)
    for index,x in enumerate([-540,-180,180,540]):
     enemy=self.director.call_method('SpawnKind',(index,unreal.Vector(x,950,110)))
     assert enemy,(index,'spawn failed')
     enemy.call_method('StopEnemy');enemy.set_actor_rotation(unreal.Rotator(yaw=-90),False);self.enemies.append(enemy)
    for component in self.pawn.get_components_by_class(unreal.SkeletalMeshComponent):component.set_visibility(False,True)
    self.pawn.set_actor_location(unreal.Vector(0,200,500),False,True)
    self.pawn.character_movement.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
    self.pc.set_control_rotation(unreal.Rotator(pitch=-31,yaw=90,roll=0))
    self.phase=1;self.due=unreal.GameplayStatics.get_time_seconds(world)+2
   elif self.phase==1:
    if unreal.GameplayStatics.get_time_seconds(world)<self.due:return
    results=[]
    for enemy in self.enemies:
     mesh=enemy.mesh
     boxes=[]
     for component in enemy.get_components_by_class(unreal.BoxComponent):
      if component.get_collision_enabled()!=unreal.CollisionEnabled.NO_COLLISION:
       boxes.append(dict(name=component.get_name(),visible=component.is_visible(),hidden=component.get_editor_property('hidden_in_game'),extent=str(component.get_unscaled_box_extent())))
     row=dict(role=int(enemy.get_editor_property('Kind')),enemy_class=enemy.get_class().get_path_name(),mesh=mesh.get_skinned_asset().get_path_name(),animation=mesh.get_anim_instance().get_class().get_path_name(),material=mesh.get_material(0).get_path_name(),boxes=boxes,health=enemy.get_editor_property('Health'))
     row['passed']=row['mesh'].startswith('/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny.') and sorted(b['name'] for b in boxes)==['HeadHit','LegsHit','TorsoHit'] and all(b['visible'] and not b['hidden'] for b in boxes)
     results.append(row)
    OUT.write_text(json.dumps(dict(fixture='Models only; explicit director/positions; stopped AI; player hands hidden',results=results,passed=all(r['passed'] for r in results)),indent=2))
    unreal.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(ROOT/'Saved/Alpha/lyra-team-map-fixture.png'),self.pc)
    self.phase=2;self.due=unreal.GameplayStatics.get_time_seconds(world)+1
   elif self.phase==2:
    if unreal.GameplayStatics.get_time_seconds(world)<self.due:return
    self.levels.editor_request_end_play()
    unreal.unregister_slate_post_tick_callback(self.handle)
    self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,error=traceback.format_exc()),indent=2))
   self.levels.editor_request_end_play()
   unreal.unregister_slate_post_tick_callback(self.handle)
   self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
 def finish_cleanup(self,dt):
  if unreal.EditorLevelLibrary.get_game_world():return
  self.actors.destroy_actor(self.fixture_actor);unreal.unregister_slate_post_tick_callback(self.cleanup_handle)
lyra_presentation_check=LyraPresentationCheck()

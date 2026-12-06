"""Editor-only fixture lifecycle; never saved into the formal map.

Uses the existing GroupBEditor floating PIE request. Embedded viewport teardown
can assert GameViewport.IsUnique in this UE build during sequential tests.
"""
import json,time,traceback
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
class AlphaPIEFixture:
 def __init__(self,label,report):
  self.started=time.time();self.results=[];self.phase=0;self.due=1;self.report=ROOT/'Saved/Alpha'/report;self.report.unlink(missing_ok=True)
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);self.actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.settings=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
  self.previous_mode=self.settings.get_editor_property('default_game_mode')
  self.settings.set_editor_property('default_game_mode',unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/Alpha/Tests/BP_AlphaMechanicsTestGameMode.BP_AlphaMechanicsTestGameMode_C'))
  self.director_class=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
  self.fixture=self.actors.spawn_actor_from_class(self.director_class,unreal.Vector());self.fixture.set_actor_label(label)
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def prepare(self,world):
  self.world=world;self.player=unreal.GameplayStatics.get_player_pawn(world,0);self.controller=unreal.GameplayStatics.get_player_controller(world,0)
  self.director=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,self.director_class) if a.get_name()==self.fixture.get_name())
  self.wallet=self.controller.player_state;self.wallet.call_method('ResetWallet');self.player.call_method('InitializeAlphaRun')
  self.director.set_editor_property('Player',self.player);self.director.set_editor_property('Running',True);self.director.set_editor_property('Phase',2)
  self.player.set_editor_property('AlphaDirector',self.director)
  self.wallet.set_editor_property('AlphaPurchases',True);self.wallet.set_editor_property('Catalogue',unreal.load_asset('/Game/GroupC/Data/DT_AlphaShopItems'))
 def finish(self,limitation):
  self.report.write_text(json.dumps(dict(passed=True,fixture=limitation,results=self.results),indent=2));self.cleanup()
 def cleanup(self):
  self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
  self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
 def finish_cleanup(self,dt):
  if unreal.EditorLevelLibrary.get_game_world():return
  self.actors.destroy_actor(self.fixture);self.settings.set_editor_property('default_game_mode',self.previous_mode)
  unreal.unregister_slate_post_tick_callback(self.cleanup_handle)
 def tick(self,dt):
  try:
   if time.time()-self.started>60:raise TimeoutError('Alpha PIE fixture timed out')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world or unreal.GameplayStatics.get_time_seconds(world)<self.due:return
   if self.phase==0:self.prepare(world)
   self.step()
  except Exception:
   self.report.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()

"""Real NewMap movement/damage sound dispatch, with explicit test enemies."""
import unreal as u,time,json,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class EnemyAudioCheck:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,actual=None):
  self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .5
  self.p=u.GameplayStatics.get_player_pawn(self.world,0);self.d=get(self.pc,'AlphaDirector')
  for e in list(get(self.d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.d,'ActiveEnemies',[]);put(self.d,'Phase',2);put(self.d,'PendingSpawns',0)
  self.p.character_movement.disable_movement();nav=get(self.d,'StandardNav');base=u.NavigationSystemV1.project_point_to_navigation(self.world,u.Vector(-4180,2820,40),nav,None,u.Vector(500,500,150));assert base
  self.p.set_actor_location(base+u.Vector(-1000,0,100),False,True)
  for kind in [0,2]:
   e=self.d.call_method('SpawnKind',(kind,base+u.Vector(0,0,95)));ai=e.get_controller()
   if ai.brain_component:ai.brain_component.stop_logic('Audio acceptance fixture')
   put(e,'Stopped',False);e.character_movement.stop_movement_immediately();yield .4
   count=get(e,'AudioFootstepCount');yield .4;self.check(f'Role {kind} idle emits no footsteps',get(e,'AudioFootstepCount')==count)
   target=u.NavigationSystemV1.project_point_to_navigation(self.world,base+u.Vector(550,0,0),nav,None,u.Vector(500,500,150));ai.move_to_location(target,30);yield 2
   self.check(f'Role {kind} actual navigation emits footsteps',get(e,'AudioFootstepCount')>count,dict(count=get(e,'AudioFootstepCount'),location=str(e.get_actor_location())))
   ai.stop_movement();e.character_movement.stop_movement_immediately();yield .2
   before=get(e,'AudioSwingCount');put(e,'AttackState',1);yield .15;self.check(f'Role {kind} swing emits audio',get(e,'AudioSwingCount')==before+1)
   put(e,'AttackState',0);count=get(e,'AudioHitCount')
   for i in range(8):u.GameplayStatics.apply_damage(e,1,self.pc,self.p,None)
   yield .15;self.check(f'Role {kind} same-frame pellet hits coalesce',get(e,'AudioHitCount')==count+1, get(e,'AudioHitCount')-count)
   self.check(f'Role {kind} dispatches body or armor cue',get(e,'AudioLastEvent')==(5 if kind==0 else 6),get(e,'AudioLastEvent'))
   old=get(e,'AudioLastSound');e.call_method('PlayEnemyAudio',(5 if kind==0 else 6,));self.check(f'Role {kind} avoids immediate same-variant repeat',get(e,'AudioLastSound')!=old)
   if kind==2:
    e.call_method('TacticalDeployShield');yield .2
    shield=get(e,'ShieldActor');before=get(e,'AudioHitCount');u.GameplayStatics.apply_damage(shield,get(shield,'ShieldHealth')+1,self.pc,self.p,None);yield .15
    self.check('Shield break overrides its impact in the same frame',get(e,'AudioHitCount')==before+1 and get(e,'AudioLastEvent')==8,get(e,'AudioLastEvent'))
   e.call_method('StopEnemy');c=get(e,'AudioFootstepCount');yield .3;self.check(f'Role {kind} stopped emits no footsteps',get(e,'AudioFootstepCount')==c);e.destroy_actor()
  att=u.load_asset('/Game/Alpha/ShopV2/Audio/ATT_Footsteps').get_editor_property('attenuation')
  self.check('Footsteps spatialize and attenuate over 25m with occlusion',att.get_editor_property('attenuate') and att.get_editor_property('spatialize') and att.get_editor_property('enable_occlusion') and att.get_editor_property('attenuation_shape_extents').x+att.get_editor_property('falloff_distance')==2500)
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'enemy-audio-runtime.json').write_text(json.dumps(dict(passed=ok,fixture='NewMap actual navigation, actual ApplyDamage and shield break; dispatch/attenuation verified, not a claim of human listening.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>70:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
enemy_audio_check=EnemyAudioCheck()

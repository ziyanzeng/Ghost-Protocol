"""Sample real camera positions every frame while wheel-switching PST/AR."""
import unreal as u,json,time,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation';OUT.mkdir(parents=True,exist_ok=True)
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
def key(k,on):return u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=k,event='press' if on else 'release')))
class CameraSwitchCheck:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,actual=None):self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .4
  p=u.GameplayStatics.get_player_pawn(self.world,0);d=get(self.pc,'AlphaDirector');wallet=self.pc.player_state
  for e in list(get(d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(d,'ActiveEnemies',[]);put(d,'Phase',2);put(d,'PendingSpawns',0);wallet.call_method('AddCurrency',(10000,));p.character_movement.stop_movement_immediately();p.character_movement.disable_movement()
  self.pc.call_method('OpenAlphaShop');yield .2;wallet.call_method('TryBuyItem',(u.Name('Rifle'),))
  typ=get(u.get_default_object(u.load_class(None,'/Game/_Project/Props/Weapons/BP_KA47_X.BP_KA47_X_C')),'Weapon Class');ar=p.call_method('Get Weapon of Type',(typ,))[0];p.call_method('AssignCarriedSlot',(2,ar));self.pc.call_method('CloseAlphaShop');yield .4
  camera=get(p,'FirstPersonCamera');self.check('Camera follows character capsule rather than arm skeleton',camera.get_attach_parent()==p.capsule_component,camera.get_attach_parent().get_name())
  origin=camera.get_world_location();max_drift=0;max_view_drift=0;samples=0
  for index in range(8):
   before=get(p,'ActiveCarriedSlot');expected=2 if before==1 else 1;k='MouseScrollUp' if index%2==0 else 'MouseScrollDown';key(k,True);yield .001;key(k,False)
   seen_switch=False;end=u.GameplayStatics.get_time_seconds(self.world)+.60
   while u.GameplayStatics.get_time_seconds(self.world)<end:
    seen_switch|=get(p,'SwitchingWeapon');pos=camera.get_world_location();view=self.pc.get_player_view_point()[0];max_drift=max(max_drift,pos.distance(origin));max_view_drift=max(max_view_drift,view.distance(origin));samples+=1;yield .001
   self.check(f'Wheel transition {index+1} has holster/draw and selects the other slot',seen_switch and get(p,'ActiveCarriedSlot')==expected and not get(p,'SwitchingWeapon'),dict(slot=get(p,'ActiveCarriedSlot'),camera_drift=max_drift,view_drift=max_view_drift))
  self.check('No camera translation through eight PST/AR wheel switches',max_drift<.05 and max_view_drift<.05,dict(samples=samples,max_component_cm=max_drift,max_view_cm=max_view_drift))
  key('RightMouseButton',True);yield .5;key('MouseScrollUp',True);yield .001;key('MouseScrollUp',False);yield .7
  self.check('Held ADS while switching does not shift eye position',camera.get_world_location().distance(origin)<.05);key('RightMouseButton',False);yield .3
  old=p.get_actor_location();p.set_actor_location(old+u.Vector(50,0,30),False,True);yield .1
  self.check('Stable camera still follows actual character movement',camera.get_world_location().distance(origin+u.Vector(50,0,30))<.05)
  self.finish(True)
 def finish(self,ok,error=None):
  key('RightMouseButton',False);(OUT/'camera-switch-runtime.json').write_text(json.dumps(dict(passed=ok,fixture='NewMap, real MouseScrollUp/Down key path, camera and PlayerController view sampled each frame; fixture currency.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>60:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
camera_switch_check=CameraSwitchCheck()

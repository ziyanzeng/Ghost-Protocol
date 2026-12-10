"""NewMap inventory, switch, grip, ADS and reload integration fixtures."""
import unreal as u,json,time,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation';OUT.mkdir(parents=True,exist_ok=True)
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
def key(k,down):return json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=k,event='press' if down else 'release'))))
class WeaponHandlingCheck:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,actual=None):
  self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def shot(self,n):u.SystemLibrary.execute_console_command(self.world,'HighResShot 1 filename='+str(OUT/(n+'.png')),self.pc)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .5
  p=u.GameplayStatics.get_player_pawn(self.world,0);d=get(self.pc,'AlphaDirector');wallet=self.pc.player_state
  for e in list(get(d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(d,'ActiveEnemies',[]);put(d,'Phase',2);put(d,'PendingSpawns',0);wallet.call_method('AddCurrency',(10000,));p.character_movement.stop_movement_immediately();p.character_movement.disable_movement()
  self.pc.call_method('OpenAlphaShop');yield .3
  for name in ['Rifle','Shotgun','MachineGun']:wallet.call_method('TryBuyItem',(u.Name(name),))
  self.pc.call_method('CloseAlphaShop');yield .2
  first=get(p,'Active Weapon Component');camera=get(p,'FirstPersonCamera')
  for ix,(name,meshpart) in enumerate([('BP_SKM_Pistol','SK_Pistol001'),('BP_KA47_X','SKM_SCAL_Receiver'),('BP_Shotgun','SKM_V80'),('BP_MachineGun','SKM_A15_Receiver')]):
   typ=u.get_default_object(u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C')).get_editor_property('Weapon Class');wp=p.call_method('Get Weapon of Type',(typ,))[0]
   self.pc.call_method('OpenAlphaShop');yield .15;p.call_method('AssignCarriedSlot',(2,wp));p.call_method('SelectCarriedSlot',(1,));self.pc.call_method('CloseAlphaShop');yield .2
   previous=get(p,'Active Weapon Component');ammo=get(wp,'Magazine Ammo');p.call_method('SelectCarriedSlot',(2,))
   if previous!=wp:
    self.check(name+' starts with the old weapon holstering',get(p,'SwitchingWeapon') and get(p,'SwitchPhase')==1 and get(p,'Active Weapon Component')==previous)
    before=get(previous,'Shots Fired');previous.call_method('StartFiring');self.check(name+' cannot fire during transition',get(previous,'Shots Fired')==before)
   yield .6
   self.check(name+' completes draw with unchanged ammo',get(p,'Active Weapon Component')==wp and not get(p,'SwitchingWeapon') and get(wp,'Magazine Ammo')==ammo)
   self.check(name+' uses the requested model',wp.skeletal_mesh.get_name()==meshpart,wp.skeletal_mesh.get_name())
   self.shot('handling-'+name+'-hip');yield .2
   if ix:
    hands=get(p,'AlphaRifleHands');point=u.MathLibrary.inverse_transform_location(wp.get_socket_transform('None'),hands.get_socket_location('hand_l'));target=get(wp,'AlphaSupportHandPoint');self.check(name+' support hand reaches its model grip point',point.distance(target)<1,str(point))
   pressed=key('RightMouseButton',True);yield .55
   self.check(name+' held RMB enters ADS',get(p,'AlphaAiming') and get(p,'AlphaAimAmount')>.98 and abs(camera.field_of_view-get(wp,'AlphaAimFOV'))<1,dict(fov=camera.field_of_view,amount=get(p,'AlphaAimAmount'),pressed=pressed,flow=get(self.pc,'FlowState'),active=get(p,'AlphaRunActive'),sprint=get(p,'AlphaSprinting'),reload=get(wp,'Reloading'),switching=get(p,'SwitchingWeapon'),shown=get(wp,'AlphaViewShown'),captured=get(p,'AlphaAimCaptured'),hp=get(p,'Current HP'),held=get(p,'AlphaAimHeld'),allowed=get(p,'AlphaAimAllowed')))
   local=u.MathLibrary.inverse_transform_location(camera.get_socket_transform('None'),u.MathLibrary.transform_location(wp.get_socket_transform('None'),get(wp,'AlphaAimPoint')))
   self.check(name+' sight point is centered in the camera',abs(local.y)<1 and abs(local.z)<1,dict(point=str(local),parent=wp.get_attach_parent().get_name(),view=get(p,'AlphaAimView').get_name(),hand_location=str(get(p,'AlphaAimView').get_relative_transform())))
   self.shot('handling-'+name+'-ads');yield .2
   key('RightMouseButton',False);yield .5
   self.check(name+' releasing RMB restores camera FOV',not get(p,'AlphaAiming') and abs(camera.field_of_view-get(p,'AlphaAimBaseFOV'))<.1)
   wp.call_method('StartFiring');wp.call_method('StopFiring');yield .15;self.check(name+' firing consumes real ammunition',get(wp,'Magazine Ammo')<ammo)
   wp.call_method('BeginReload');yield .3
   hands=get(p,'AlphaRifleHands') if ix else get(p,'FirstPersonMesh');self.check(name+' reload animates both hands and mechanism',get(wp,'Reloading') and hands.get_anim_instance().is_any_montage_playing() and wp.is_playing())
   key('RightMouseButton',True);yield .2;self.check(name+' reload rejects aiming',not get(p,'AlphaAiming'));key('RightMouseButton',False)
   yield get(wp,'Base Reload Seconds')+.3
   self.check(name+' reload completes its ammo transfer',not get(wp,'Reloading') and get(wp,'Magazine Ammo')==get(wp,'Magazine Capacity'))
  self.finish(True)
 def finish(self,ok,error=None):
  key('RightMouseButton',False);(OUT/'handling-runtime.json').write_text(json.dumps(dict(passed=ok,fixture='NewMap actual component inventory, input-key path, reload and animation state; explicit test currency.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>100:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
handling_check=WeaponHandlingCheck()

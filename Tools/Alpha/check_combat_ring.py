"""Real NewMap readout checks with explicit fixture inventory and health."""
import unreal as u,json,time,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Vertical'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class CombatRingCheck:
 def __init__(self):
  self.started=time.monotonic();self.due=self.started+1;self.actions=None;self.results=[]
  self.report=OUT/'combat-ring-runtime.json';self.report.unlink(missing_ok=True)
  self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
  if not u.EditorLevelLibrary.get_game_world():u.GroupBEditorLibrary.run('{"action":"play"}')
  self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def screenshot(self,label):u.SystemLibrary.execute_console_command(self.world,f'HighResShot 1 filename={OUT/(label+".png")}',self.pc)
 def numbers(self,weapon):
  return [get(self.hud,'DisplayedMagazine'),get(self.hud,'DisplayedCapacity'),get(self.hud,'DisplayedReserve')]==[get(weapon,'Magazine Ammo'),get(weapon,'Magazine Capacity'),get(weapon,'Reserve Ammo')]
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .5
  self.player=u.GameplayStatics.get_player_pawn(self.world,0);self.hud=self.pc.get_hud();self.legacy=get(self.pc,'AlphaHUD')
  self.director=get(self.pc,'AlphaDirector')
  for e in list(get(self.director,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.director,'ActiveEnemies',[]);put(self.director,'Phase',2);put(self.director,'PendingSpawns',0)
  self.pc.set_control_rotation(u.Rotator(yaw=0,pitch=0,roll=0))
  self.check('Combat ring is visible in the live game',get(self.hud,'CombatReadoutVisible'))
  self.check('Legacy panels are replaced by the unified ring and status rail',get(self.legacy,'AlphaFieldHitPoints').get_render_opacity()==0 and get(self.legacy,'AlphaFieldLoaded').get_render_opacity()==0 and get(self.legacy,'WaveText').get_render_opacity()==0 and get(self.hud,'MissionStage')==str(get(self.legacy,'WaveText').get_text()))
  for kind,name in enumerate(['BP_SKM_Pistol','BP_KA47_X','BP_Shotgun','BP_MachineGun']):
   weapon_class=u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C')
   self.player.call_method('GrantComponentWeapon',(weapon_class,));yield .15
   enum=u.get_default_object(weapon_class).get_editor_property('Weapon Class')
   owned=self.player.call_method('Get Weapon of Type',(enum,))[0]
   self.pc.call_method('OpenAlphaShop');yield .15
   self.player.call_method('AssignCarriedSlot',(2,owned));self.pc.call_method('CloseAlphaShop');self.player.call_method('SelectCarriedSlot',(2,));yield .55
   weapon=get(self.player,'Active Weapon Component')
   self.check(name+' selects its own readout and icon',get(self.hud,'ReadoutWeaponKind')==kind and self.numbers(weapon),dict(kind=get(self.hud,'ReadoutWeaponKind'),label=get(self.hud,'ReadoutWeaponName'),ammo=get(self.hud,'DisplayedMagazine')))
   self.screenshot('combat-'+name);yield .15
   before=get(weapon,'Magazine Ammo');weapon.call_method('StartFiring');weapon.call_method('StopFiring');yield .2
   self.check(name+' firing updates the magazine arc and number',get(weapon,'Magazine Ammo')<before and self.numbers(weapon) and 0<get(self.hud,'MagazineFraction')<1)
   weapon.call_method('BeginReload');yield .3
   self.check(name+' real reload drives the progress arc',get(self.hud,'ReadoutReloading') and 0<get(self.hud,'ReloadFraction')<1,get(self.hud,'ReadoutStatus'))
   if kind==3:self.screenshot('combat-reload')
   yield get(weapon,'Base Reload Seconds')+.2
   self.check(name+' completed reload matches actual reserve transfer',not get(self.hud,'ReadoutReloading') and self.numbers(weapon) and abs(get(self.hud,'MagazineFraction')-1)<.001)
   put(weapon,'Magazine Ammo',1);put(weapon,'Reserve Ammo',0);yield .15
   weapon.call_method('StartFiring');weapon.call_method('StopFiring');yield .2
   self.check(name+' empty/no-reserve display stays bounded',get(self.hud,'DisplayedMagazine')==0 and get(self.hud,'MagazineFraction')==0 and get(self.hud,'ReadoutStatus')=='OUT OF AMMO')
  weapon.call_method('AddReserveAmmo',(12345,));yield .2
  self.check('Unbounded reserve is displayed as an honest count',get(self.hud,'DisplayedReserve')==12345,get(self.hud,'DisplayedReserve'))
  hp=get(self.player,'Current HP');u.GameplayStatics.apply_damage(self.player,125,self.pc,None,None);yield .2
  self.check('Real player damage updates health arc and value',get(self.player,'Current HP')<hp and abs(get(self.hud,'DisplayedHealth')-get(self.player,'Current HP'))<.01)
  self.player.call_method('ApplyAlphaUpgrade',(1,1));yield .2
  self.check('Health upgrades update the actual maximum',get(self.hud,'DisplayedMaxHealth')==get(self.player,'Max HP') and get(self.hud,'DisplayedMaxHealth')>500,get(self.hud,'DisplayedMaxHealth'))
  u.GameplayStatics.apply_damage(self.player,get(self.player,'Current HP')-get(self.player,'Max HP')*.2,self.pc,None,None);yield .2
  self.check('Low health uses the actual health fraction',abs(get(self.hud,'HealthFraction')-.2)<.001)
  self.screenshot('combat-low-health');yield .2
  put(self.hud,'RingEnabled',False);yield .2
  self.check('Disabling the ring restores original readout panels',not get(self.hud,'CombatReadoutVisible') and get(self.legacy,'AlphaFieldHitPoints').get_render_opacity()==1)
  put(self.hud,'RingEnabled',True);yield .2
  self.check('Reenabling the ring suppresses duplicate panels',get(self.hud,'CombatReadoutVisible') and get(self.legacy,'AlphaFieldHitPoints').get_render_opacity()==0)
  self.pc.call_method('ToggleAlphaPause');yield .3
  self.check('Pause hides the combat ring',get(self.pc,'FlowState')==2 and not get(self.hud,'CombatReadoutVisible'))
  self.pc.call_method('ToggleAlphaPause');yield .3
  self.check('Resume restores the combat ring',get(self.pc,'FlowState')==1 and get(self.hud,'CombatReadoutVisible'))
  self.pc.call_method('OpenAlphaShop');yield .3
  self.check('Shop keeps combat arcs out of its layout',get(self.pc,'FlowState')==3 and not get(self.hud,'CombatReadoutVisible'))
  self.pc.call_method('CloseAlphaShop');yield .3
  self.check('Closing the shop restores the readout',get(self.hud,'CombatReadoutVisible'))
  self.pc.call_method('EndAlphaRun');yield .3
  self.check('Run end hides combat readouts',get(self.pc,'FlowState')==4 and not get(self.hud,'CombatReadoutVisible'))
  self.finish(True)
 def finish(self,passed,error=None):
  self.report.write_text(json.dumps(dict(passed=passed,fixture='NewMap with explicitly granted weapons and low-health/empty-ammo edge values; real firing, reload timers, damage, upgrade and flow functions.',results=self.results,error=error),indent=2))
  u.GameplayStatics.set_game_paused(self.world,False);self.levels.editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>120:raise TimeoutError('HUD fixture timed out')
   if time.monotonic()<self.due:return
   world=u.EditorLevelLibrary.get_game_world()
   if not world:return
   if self.actions is None:
    self.world=world;self.pc=u.GameplayStatics.get_player_controller(world,0);self.actions=self.cases()
   try:self.due=time.monotonic()+next(self.actions)
   except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
combat_ring_check=CombatRingCheck()

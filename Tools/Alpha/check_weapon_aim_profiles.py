"""NewMap fixture: actual input timings, ray distribution, recoil and sustained fire."""
import unreal as u,json,time,traceback,math
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation';OUT.mkdir(parents=True,exist_ok=True)
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
def key(k,on):return u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=k,event='press' if on else 'release')))
class AimProfilesCheck:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];self.metrics={};u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,actual=None):self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def shot(self,n):u.SystemLibrary.execute_console_command(self.world,'HighResShot 1 filename='+str(OUT/(n+'.png')),self.pc)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .4
  p=u.GameplayStatics.get_player_pawn(self.world,0);d=get(self.pc,'AlphaDirector');wallet=self.pc.player_state
  for e in list(get(d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(d,'ActiveEnemies',[]);put(d,'Phase',2);put(d,'PendingSpawns',0);wallet.call_method('AddCurrency',(10000,));p.character_movement.stop_movement_immediately();p.character_movement.disable_movement()
  self.pc.call_method('OpenAlphaShop');yield .2
  for name in ['Rifle','Shotgun','MachineGun']:wallet.call_method('TryBuyItem',(u.Name(name),))
  self.pc.call_method('CloseAlphaShop');yield .2
  base_rotation=self.pc.get_control_rotation();timings=[]
  for name,expected in [('BP_SKM_Pistol',.12),('BP_KA47_X',.24),('BP_Shotgun',.24),('BP_MachineGun',.42)]:
   typ=get(u.get_default_object(u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C')),'Weapon Class');w=p.call_method('Get Weapon of Type',(typ,))[0]
   self.pc.call_method('OpenAlphaShop');yield .1;p.call_method('AssignCarriedSlot',(2,w));p.call_method('SelectCarriedSlot',(2,));self.pc.call_method('CloseAlphaShop');yield .3
   p.call_method('ResetAlphaRecoil');self.pc.set_control_rotation(base_rotation);p.call_method('ResetAlphaAim');yield .1
   t=u.GameplayStatics.get_time_seconds(self.world);key('RightMouseButton',True)
   while get(p,'AlphaAimAmount')<.999:
    # Viewport focus/UI flush can release an injected key. Reassert the held
    # test input; the measured transition starts when gameplay accepts it.
    if not json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key='RightMouseButton',event='query')))).get('down',False):key('RightMouseButton',True)
    if u.GameplayStatics.get_time_seconds(self.world)-t>2:raise AssertionError(dict(weapon=name,aim=get(p,'AlphaAimAmount'),held=get(p,'AlphaAimHeld'),allowed=get(p,'AlphaAimAllowed'),flow=get(self.pc,'FlowState'),switch=get(p,'SwitchingWeapon'),reload=get(w,'Reloading'),target=get(p,'AlphaAimBlendTarget')))
    yield .001
   elapsed=u.GameplayStatics.get_time_seconds(self.world)-get(p,'AlphaAimBlendStartedAt');timings.append(elapsed)
   self.check(name+' full ADS follows configured duration',abs(elapsed-expected)<.065,dict(elapsed=elapsed,configured=get(w,'AlphaAimInSeconds')))
   self.shot('final-'+name+'-ads');yield .15;key('RightMouseButton',False);yield .4
   self.shot('final-'+name+'-hip');yield .15
   spreads=[];kicks=[];sg=name=='BP_Shotgun'
   for aimed in [False,True]:
    put(p,'AlphaAimAmount',1. if aimed else 0.);w.call_method('UpdateAlphaAccuracy');angles=[];directions=[]
    for i in range(128):
     if sg:
      put(w,'AlphaNiagaraImpactsRemaining',0);w.call_method('TraceAlphaPellet',(u.Vector(0,0,100000),u.Vector(0,0,1)));direction=get(w,'AlphaLastPelletDirection');dot=direction.z
     else:
      w.call_method('PrepareAlphaShotAim');direction=get(w,'AlphaShotSpreadDirection');axis=get(w,'AlphaShotAimDirection');dot=direction.dot(axis)
     angles.append(math.degrees(math.acos(max(-1,min(1,dot)))));directions.append((round(direction.x,6),round(direction.y,6),round(direction.z,6)))
    cone=get(w,'AlphaEffectiveSpreadDegrees');rms=math.sqrt(sum(a*a for a in angles)/len(angles));spreads.append(rms)
    self.check(name+(' ADS' if aimed else ' hip')+' traces vary within their intended cone',len(set(directions))>120 and max(angles)<=cone+.001 and rms>cone*.5,dict(cone=cone,rms=rms,max=max(angles),unique=len(set(directions))))
    self.pc.set_control_rotation(base_rotation);p.call_method('ResetAlphaRecoil');put(p,'AlphaRecoilMultiplier',.92);p.call_method('ApplyAlphaShotRecoil',(w,));kick=get(p,'AlphaLastRecoilPitch');kicks.append(kick)
    expected_multiplier=.92*get(w,'AlphaADSRecoilScale' if aimed else 'AlphaHipRecoilScale')
    self.check(name+' keeps Vitality composed with '+('ADS' if aimed else 'hip')+' recoil',abs(get(p,'AlphaEffectiveShotRecoilMultiplier')-expected_multiplier)<.0001,dict(multiplier=get(p,'AlphaEffectiveShotRecoilMultiplier'),pitch=kick))
   self.check(name+' ADS improves shot grouping and recoil',spreads[0]>spreads[1]*1.2 and kicks[0]>kicks[1],dict(rms=spreads,pitch=kicks))
   if name=='BP_MachineGun':self.check('Machine gun has a pronounced hip-fire penalty',spreads[0]>spreads[1]*10 and kicks[0]>kicks[1]*2,dict(rms=spreads,pitch=kicks))
   self.metrics[name]=dict(ads_seconds=elapsed,spread_rms=spreads,recoil_pitch=kicks)
   put(p,'AlphaAimAmount',0.);put(p,'AlphaRecoilMultiplier',1.);p.call_method('ResetAlphaRecoil');self.pc.set_control_rotation(base_rotation)
   # Capture accepted fire frames, then a sustained burst using the real timer.
   for aimed in [False,True]:
    key('RightMouseButton',aimed);yield .55
    before=get(w,'Shots Fired');ammo=get(w,'Magazine Ammo');w.call_method('StartFiring');self.shot('muzzle-'+name+('-ads' if aimed else '-hip')+'-first');yield .045
    self.shot('muzzle-'+name+('-ads' if aimed else '-hip')+'-follow')
    burst_end=u.GameplayStatics.get_time_seconds(self.world)+.4
    while u.GameplayStatics.get_time_seconds(self.world)<burst_end:yield .001
    w.call_method('StopFiring')
    self.check(name+(' ADS' if aimed else ' hip')+' accepted fire consumes ammo and emits feedback',get(w,'Shots Fired')>before and get(w,'Magazine Ammo')<ammo and get(w,'AlphaShotFeedbackCount')>0)
    if name=='BP_MachineGun':self.check('Machine gun sustained fire uses its real cadence',get(w,'Shots Fired')-before>=3,get(w,'Shots Fired')-before)
    key('RightMouseButton',False);yield .3;p.call_method('ResetAlphaRecoil');self.pc.set_control_rotation(base_rotation)
  self.check('ADS speed ordering: pistol, equal rifle/shotgun, machine gun',timings[0]<min(timings[1:3]) and abs(timings[1]-timings[2])<.04 and max(timings[1:3])<timings[3],timings)
  self.finish(True)
 def finish(self,ok,error=None):
  key('RightMouseButton',False);(OUT/'aim-profiles-runtime.json').write_text(json.dumps(dict(passed=ok,fixture='NewMap fixture currency; real weapon components, accepted shots, player input, random trace directions and control rotation.',metrics=self.metrics,results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>120:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
aim_profiles_check=AimProfilesCheck()

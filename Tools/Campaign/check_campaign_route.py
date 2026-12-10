"""PIE accelerated campaign fixture; enemies die through real damage/reward paths."""
import unreal as u,time,json,traceback
from pathlib import Path
from campaign_data import MAPS,ROSTERS
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Campaign'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class Route:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];self.snapshots=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def refs(self):
  self.world=u.EditorLevelLibrary.get_game_world();self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.p=u.GameplayStatics.get_player_pawn(self.world,0);self.d=get(self.pc,'AlphaDirector');self.s=get(self.pc,'CampaignState')
 def check(self,n,b,actual=None):
  self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def shot(self,n):u.SystemLibrary.execute_console_command(self.world,'Shot showui filename='+str(OUT/(n+'.png')),self.pc)
 def waitmode(self,mode,timeout=18):
  deadline=time.monotonic()+timeout
  while time.monotonic()<deadline:
   self.refs()
   if get(self.pc,'CampaignMode')==mode:return
   yield .05
  raise AssertionError(dict(expected=mode,mode=get(self.pc,'CampaignMode'),flow=get(self.pc,'FlowState'),map=self.world.get_name(),stage=get(self.d,'WaveIndex'),failure=get(self.d,'FailureReason')))
 def weapon(self,bp):
  kind=get(u.get_default_object(u.load_class(None,f'/Game/_Project/Props/Weapons/{bp}.{bp}_C')),'Weapon Class');return self.p.call_method('Get Weapon of Type',(kind,))[0]
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2);yield .4;self.refs()
  total=0;expected_ammo=None
  for stage,roster in enumerate(ROSTERS,1):
   self.refs();put(self.p,'can_be_damaged',False)
   deadline=time.monotonic()+12
   while get(self.d,'Phase')!=1 and time.monotonic()<deadline:yield .1;self.refs()
   enemies=list(get(self.d,'ActiveEnemies'));actual=[sum(get(e,'Kind')==k for e in enemies) for k in range(4)]
   self.check(f'Round {stage} exact roster and one batch',actual==list(roster) and get(self.d,'BatchCount')==1,actual)
   self.check(f'Round {stage} correct map',self.world.get_name()==MAPS[(stage-1)//2]['name'],self.world.get_name())
   hud=self.pc.get_hud();self.check(f'Round {stage} matching minimap',get(hud,'MapSupported') and str(get(hud,'MapTexture').get_path_name()).startswith(MAPS[(stage-1)//2]['texture']),str(get(hud,'MapTexture').get_path_name()))
   if stage in [3,5,7,9,11]:
    self.check(f'Round {stage} retained rifle and both carried slots',self.weapon('BP_KA47_X') is not None and get(self.p,'CarriedSlot1') is not None and get(self.p,'CarriedSlot2') is not None)
    self.check(f'Round {stage} retained damage upgrade',get(self.p,'DamageLevel')==1,get(self.p,'DamageLevel'))
   self.shot(f'round-{stage:02}-map');yield .15
   env=get(self.pc,'CampaignEnvironment');selected=get(self.s,'WeatherRound'+str(stage));self.check(f'Round {stage} applies its saved weather',get(env,'Profile')==selected,[get(env,'Profile'),selected])
   if stage%2==0:self.check(f'Map {(stage+1)//2} second round has different weather',selected!=get(self.s,'WeatherRound'+str(stage-1)))
   # Exercise authoritative damage accounting with a real region hit. No raw stat assignments.
   w=self.weapon('BP_SKM_Pistol');before=get(self.s,'BodyDamage');head_before=get(self.s,'HeadHits');health=get(enemies[0],'Health')
   w.call_method('ApplyAlphaHit',(enemies[0],get(enemies[0],'HeadHit'),100000.,True))
   self.check(f'Round {stage} overkill clamps to target health',abs(get(self.s,'BodyDamage')-before-health)<.02,[before,get(self.s,'BodyDamage'),health])
   self.check(f'Round {stage} confirmed head hit increments once',get(self.s,'HeadHits')==head_before+1)
   for e in enemies[1:]:
    if u.SystemLibrary.is_valid(e) and not get(e,'Dead'):w.call_method('ApplyAlphaHit',(e,get(e,'TorsoHit'),100000.,True))
   total+=sum(roster)
   if stage==12:break
   yield from self.waitmode(3);yield .35
   if stage==1:self.shot('center-tile-dissolve')
   yield from self.waitmode(4);yield .25
   self.check(f'Round {stage} opens supply only after clear',get(self.pc,'FlowState')==3 and get(self.d,'Phase')==2)
   if stage==1:
    wallet=self.pc.player_state;wallet.call_method('AddCurrency',(10000,));wallet.call_method('TryBuyItem',(u.Name('Rifle'),));wallet.call_method('TryBuyItem',(u.Name('Damage_L01'),));self.p.call_method('AssignCarriedSlot',(2,self.weapon('BP_KA47_X')));self.pc.call_method('SaveSupplyCheckpoint');self.shot('campaign-supply')
   self.pc.call_method('SetCampaignReadyKey',(True,));yield .3;self.check('Short F hold does not depart '+str(stage),get(self.pc,'CampaignMode')==4);self.pc.call_method('SetCampaignReadyKey',(False,));yield .1
   self.pc.call_method('SetCampaignReadyKey',(True,));yield from self.waitmode(2,30);yield .4
  yield from self.waitmode(6);yield .3
  self.check('Twelve rounds finish and archive exactly once',get(self.s,'Completed') and get(self.s,'Archived') and not get(self.s,'HasCheckpoint') and get(self.s,'Stage')==12)
  self.check('All confirmed kills survive travel',get(self.s,'TotalKills')==total,[get(self.s,'TotalKills'),total])
  self.check('Final result persisted successfully',get(self.s,'SaveSucceeded'))
  self.shot('campaign-complete');self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'route.json').write_text(json.dumps(dict(passed=ok,fixture='PIE; fixture currency and lethal real ApplyAlphaHit damage accelerate progression. Not a normal-economy or human difficulty playthrough.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>300:raise TimeoutError()
   if time.monotonic()<self.due:return
   if self.seq is None:
    world=u.EditorLevelLibrary.get_game_world()
    if not world:return
    pc=u.GameplayStatics.get_player_controller(world,0)
    if not pc or pc.get_class().get_name()!='BP_AlphaPlayerController_C':return
    if not get(pc,'AlphaReady') or not get(pc,'CampaignInitialized'):return
    self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
if __name__=='__main__':campaign_route=Route()

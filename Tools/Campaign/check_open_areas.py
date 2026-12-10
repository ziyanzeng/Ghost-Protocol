"""Focused PIE regression for the retired area feature and automatic supply."""
from check_campaign_route import Route,get,put,ROOT,OUT
import unreal as u,json,time
B='/Game/GroupD/Progression/BP_ProgressionBarrier.BP_ProgressionBarrier_C'
SP='/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C'
class OpenAreas(Route):
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2);yield .5;self.refs();put(self.p,'can_be_damaged',False)
  gates=list(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,B)))
  points=list(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,SP)))
  self.check('No area barriers exist in actual PIE world',not gates)
  self.check('All original and formerly gated spawns exist at round one',len(points)==72,len(points))
  migrated=[a for a in points if a.get_actor_label().startswith('Campaign_OpenZone_')]
  self.check('39 locked-area spawn points migrated exactly once',len(migrated)==39,len(migrated))
  for name in ['StandardNav','TankNav']:
   nav=get(self.d,name);start=u.NavigationSystemV1.project_point_to_navigation(self.world,self.p.get_actor_location(),nav,None,u.Vector(200,200,300));unreachable=[]
   for a in migrated:
    end=u.NavigationSystemV1.project_point_to_navigation(self.world,a.get_actor_location(),nav,None,u.Vector(100,100,300))
    path=u.NavigationSystemV1.find_path_to_location_synchronously(self.world,start,end,nav) if start and end else None
    if not path or not path.is_valid() or path.is_partial():unreachable.append(a.get_actor_label())
   self.check(name+' reaches all formerly gated spawn points',not unreachable,unreachable)
  before=get(self.pc.player_state,'Balance');self.pc.call_method('ResetProgression');self.pc.call_method('TryAlphaBarrierPurchase');self.pc.call_method('ToggleAlphaShop');yield .1
  self.check('Legacy reset/purchase/E neither spends nor recreates barriers',get(self.pc.player_state,'Balance')==before and len(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,B)))==0 and get(self.pc,'FlowState')==1)
  self.check('Legacy calls cannot duplicate spawn points',len(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,SP)))==72)
  w=self.weapon('BP_SKM_Pistol')
  for e in list(get(self.d,'ActiveEnemies')):w.call_method('ApplyAlphaHit',(e,get(e,'TorsoHit'),100000.,True))
  yield from self.waitmode(4);yield .3
  self.check('Round clear automatically opens supply',get(self.pc,'FlowState')==3 and get(self.pc,'AlphaShop').is_in_viewport())
  shop=get(get(self.pc,'AlphaShop'),'SupplyV2');self.check('Obsolete close button is hidden',get(shop,'Close').get_visibility()==u.SlateVisibility.COLLAPSED)
  self.shot('supply-grid-final');yield .2
  self.check('Supply statistics use independent live grid cells','500' in str(get(shop,'V2_Supply_Stats_Health_Value').get_text()) and all(get(shop,name).get_visibility()==u.SlateVisibility.COLLAPSED for name in ['Vitals','Combat']+['Stat'+name for name in ['Health','Walk','Sprint','Regen','KillHeal','DoubleJump','Damage','FireRate','Reload','Recoil','Ricochet','Pierce']]))
  before=get(self.pc.player_state,'Balance')
  for fn in ['ToggleAlphaShop','ToggleAlphaPause','CloseAlphaShop']:self.pc.call_method(fn)
  shop.call_method('CloseTerminal');get(self.pc,'AlphaShop').call_method('CloseSupplyV2');yield .2
  self.check('E/Esc/legacy close cannot return to the cleared field',get(self.pc,'CampaignMode')==4 and get(self.pc,'FlowState')==3 and get(self.pc,'AlphaShop').is_in_viewport())
  self.check('Discarded actions do not spend currency',before==get(self.pc.player_state,'Balance'))
  self.check('Supply hint contains F and no E/close instruction','Hold [F]' in str(get(shop,'Hint').get_text()) and '[E' not in str(get(shop,'Hint').get_text()))
  self.pc.call_method('SetCampaignReadyKey',(True,));yield .35;self.pc.call_method('SetCampaignReadyKey',(False,));yield .2
  self.check('Released short hold stays in supply with zero progress',get(self.pc,'CampaignMode')==4 and get(self.pc,'CampaignFProgress')==0)
  self.pc.call_method('SetCampaignReadyKey',(True,));yield from self.waitmode(2);self.refs()
  self.check('Completed hold loads round two, no E required',get(self.s,'Stage')==2 and get(self.pc,'FlowState')==1)
  self.check('Map stays fully open after advancing',not u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,B)) and len(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,SP)))==72)
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'open-areas.json').write_text(json.dumps(dict(passed=ok,results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
open_areas=OpenAreas()

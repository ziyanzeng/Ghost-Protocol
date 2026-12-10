"""Capture actual UMG states and audit foreground art/text separation."""
from check_campaign_route import Route,get,put,ROOT,OUT
from ui_geometry_audit import audit
import unreal as u,json
class Composition(Route):
 def capture(self,w,label):
  report=audit(w);self.results.append(dict(check=label,passed=not report['issues'],actual=report));self.shot('composition-'+label);return .2
 def cases(self):
  self.refs();vp=u.WidgetLayoutLibrary.get_viewport_size(self.world);self.viewport=[vp.x,vp.y];self.tag='compact' if vp.y<900 else 'normal'
  gui=u.GameplayStatics.get_actor_of_class(self.world,u.load_class(None,'/Game/GroupD/UI/BP_GameUI.BP_GameUI_C'));menu=get(gui,'Menu');old=get(self.s,'HasCheckpoint')
  put(self.s,'HasCheckpoint',False);menu.call_method('SetMode',(0,''));yield .2;yield self.capture(menu,'start-empty-'+self.tag)
  put(menu,'V2Controls',True);menu.call_method('RefreshV2Menu');yield .2;yield self.capture(menu,'controls-'+self.tag)
  put(self.s,'HasCheckpoint',True);put(menu,'V2Controls',False);menu.call_method('RefreshV2Menu');menu.call_method('RequestV2New');yield .2;yield self.capture(menu,'new-confirm-'+self.tag)
  put(self.pc,'FlowState',2);menu.call_method('SetMode',(2,''));yield .2;yield self.capture(menu,'pause-'+self.tag)
  put(self.pc,'FlowState',5);put(self.pc,'CampaignMode',0);screen=get(self.pc,'CampaignScreen');screen.set_visibility(u.SlateVisibility.SELF_HIT_TEST_INVISIBLE)
  for label,initial,command in [('initialization',True,''),('logout-denied',False,'Log out failed'),('transfer',False,'Environment transfer')]:
   put(self.s,'NeedLogout',initial);put(self.pc,'CampaignCommands',command);put(self.pc,'CampaignElapsed',2.2);screen.call_method('DisplayScreen',(5,1.,.6,'','',''));yield .2;yield self.capture(screen,label+'-'+self.tag)
  screen.set_visibility(u.SlateVisibility.COLLAPSED);put(self.pc,'FlowState',0);put(self.s,'HasCheckpoint',old);put(self.s,'NeedLogout',False)
  self.pc.call_method('OpenTestRecords');yield .2;a=get(self.pc,'ArchiveWidget');yield self.capture(a,'gallery-'+self.tag)
  for i in range(min(get(a,'V2PageSize'),get(a,'V2Count'))):yield self.capture(get(a,'V2_Card'+str(i)),'card'+str(i)+'-'+self.tag)
  a.call_method('OpenDossier',(-1,));yield .2;yield self.capture(a,'dossier-'+self.tag)
  completed=get(self.s,'Completed');put(self.s,'Completed',True);put(self.pc,'FlowState',6);a.call_method('InitializeRecords');yield 1.8;yield self.capture(a,'reveal-'+self.tag)
  a.call_method('RevealNext');yield .2;yield self.capture(a,'complete-'+self.tag)
  put(self.s,'Completed',False);a.call_method('ShowDebrief');yield .2;yield self.capture(a,'death-'+self.tag)
  put(a,'V2Help',True);a.call_method('RefreshV2Archive');yield .2;yield self.capture(a,'help-'+self.tag)
  put(self.s,'Completed',completed);put(self.s,'HasCheckpoint',old)
  self.finish(all(r['passed'] for r in self.results))
 def finish(self,ok,error=None):
  (OUT/('ui-composition-'+getattr(self,'tag','unknown')+'.json')).write_text(json.dumps(dict(passed=ok,viewport=getattr(self,'viewport',None),fixture='Native PIE UMG state previews. No synthetic result is saved.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
ui_composition=Composition()

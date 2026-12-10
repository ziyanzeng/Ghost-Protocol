"""Native UMG state/binding validation. Synthetic long values are explicitly test fixtures."""
from check_campaign_route import Route,get,put,ROOT,OUT
from campaign_data import MAPS
import unreal as u,json
from ui_geometry_audit import geometry
class CampaignUI(Route):
 def bounds(self,widget,prefixes,label):
  manifest=json.loads((OUT/'UIV2'/(widget.get_class().get_name().removesuffix('_C')+'-layout.json')).read_text());bad=[];checked=0
  widget.force_layout_prepass()
  for id in manifest['texts']:
   if not any(id.startswith(prefix) for prefix in prefixes):continue
   name='V2_'+id.replace('.','_');w=get(widget,name)
   if w.get_visibility()==u.SlateVisibility.COLLAPSED or not str(w.get_text()):continue
   _,size=geometry(w);desired=w.get_desired_size();checked+=1
   if desired.y>size.y+3 or (not get(w,'auto_wrap_text') and desired.x>size.x+3):bad.append(dict(id=id,desired=[desired.x,desired.y],allocated=[size.x,size.y],text=str(w.get_text())))
  self.results.append(dict(check=label+' native text bounds',passed=not bad,actual=dict(count=checked,overflow=bad)))
 def cases(self):
  self.refs();vp=u.WidgetLayoutLibrary.get_viewport_size(self.world);self.viewport=[vp.x,vp.y];self.pc.call_method('OpenTestRecords');yield .5;a=get(self.pc,'ArchiveWidget');self.check('Archive is native and shows real record count',get(a,'V2ScreenMode')==0 and get(a,'V2Count')>=len(get(self.s,'RecordTitles')))
  self.bounds(a,['Archive.'],'Gallery');self.shot('ui-v2-gallery');yield .15
  card=get(a,'V2_Card0');self.check('Folder has no white default backdrop',get(card,'V2_Backdrop').get_visibility()==u.SlateVisibility.COLLAPSED)
  self.bounds(card,['Archive.Card.'],'Folder')
  original={n:get(self.s,n) for n in ['Stage','RunSeconds','TotalKills','ConfirmedHits','HeadHits','DamageTaken','BodyDamage','ShieldDamage','DamagePST','DamageAR','DamageSG','DamageMG','Completed','HasCheckpoint']}
  for i,spec in enumerate(MAPS):
   put(self.s,'Stage',2*i+1);a.call_method('OpenDossier',(-1,));yield .1
   image=get(a,'V2_DossierThumb');mid=image.get_dynamic_material();tex=mid.get_texture_parameter_value('TacticalMap')
   self.check(spec['name']+' dossier uses exact tactical overview',tex is not None and tex.get_path_name().startswith(spec['texture']),tex.get_path_name() if tex else None)
   card.call_method('ConfigureFolder',(-1,a));self.check(spec['name']+' folder uses exact tactical overview',get(card,'V2_Thumb').get_dynamic_material().get_texture_parameter_value('TacticalMap')==tex)
   self.shot('ui-v2-dossier-'+spec['name']);yield .1
  put(self.s,'RunSeconds',3661.);put(self.s,'TotalKills',12345);put(self.s,'HeadHits',999);put(self.s,'ConfirmedHits',1000)
  for n in ['DamageTaken','BodyDamage','ShieldDamage','DamagePST','DamageAR','DamageSG','DamageMG']:put(self.s,n,1234567.)
  a.call_method('RefreshV2Archive');yield .2
  self.check('Active dossier Continue remains pointer-interactive',get(a,'V2_DossierContinue').get_visibility()==u.SlateVisibility.VISIBLE)
  self.check('Long duration retains hours',str(get(a,'V2_Dossier_Time_Active_Value').get_text())=='01:01:01')
  self.bounds(a,['Dossier.'],'Dossier long fixture');self.shot('ui-v2-dossier-long');yield .1
  for result in [False,True]:
   put(self.s,'Completed',result);put(self.s,'HasCheckpoint',False);a.call_method('ShowDebrief');yield .2
   self.check('Correct '+('completion' if result else 'death')+' state',get(a,'V2ScreenMode')==(2 if result else 3))
   self.bounds(a,['Debrief.' if result else 'Death.'],'Completion' if result else 'Death');self.shot('ui-v2-complete' if result else 'ui-v2-death');yield .15
  a.call_method('OpenDossier',(-1,));yield .1;self.check('Read-only dossier never offers Continue',get(a,'V2_DossierContinue').get_visibility()==u.SlateVisibility.COLLAPSED and get(a,'V2_Dossier_Action_Continue_Label').get_visibility()==u.SlateVisibility.COLLAPSED)
  legacy=get(self.s,'RecordLegacy')
  if True in legacy:
   idx=list(legacy).index(True);a.call_method('OpenDossier',(idx,));yield .15
   self.check('Legacy original telemetry is accessible',get(a,'V2_LegacyScroll').get_visibility()!=u.SlateVisibility.COLLAPSED and str(get(a,'V2_Dossier_LegacyBody').get_text())==str(get(self.s,'RecordDetails')[idx]));self.shot('ui-v2-legacy')
  for n,v in original.items():put(self.s,n,v)
  self.pc.call_method('CloseTestRecords');yield .2
  gui=u.GameplayStatics.get_actor_of_class(self.world,u.load_class(None,'/Game/GroupD/UI/BP_GameUI.BP_GameUI_C'));menu=get(gui,'Menu')
  self.check('Returning from archive restores menu keyboard focus',menu.has_keyboard_focus())
  self.finish(all(r['passed'] for r in self.results))
 def finish(self,ok,error=None):
  (OUT/'ui-v2-runtime.json').write_text(json.dumps(dict(passed=ok,viewport=getattr(self,'viewport',None),fixture='Native UMG in PIE. Long telemetry is synthetic and never persisted; overview references are real maps.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
ui_validation=CampaignUI()

"""Actual lethal damage, immutable death record and a fresh-session no-resume check."""
from check_campaign_route import Route,get,put,ROOT,OUT
import unreal as u,time,json,traceback
class DeathArchive(Route):
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9)
  before=get(self.s,'RunSeconds');yield .6;self.check('Prologue does not count active run time',abs(get(self.s,'RunSeconds')-before)<.02)
  self.check('Prologue contains no active enemies',len(get(self.d,'ActiveEnemies'))==0)
  self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2);yield .3;self.refs();put(self.p,'can_be_damaged',False)
  self.pc.call_method('ToggleAlphaPause');yield .2;before=get(self.s,'RunSeconds');yield .6
  self.check('Pause does not count active run time',abs(get(self.s,'RunSeconds')-before)<.02)
  self.pc.call_method('ToggleAlphaPause');yield .2
  oldid=get(self.s,'ActiveRecordId');count=len(get(self.s,'RecordTitles'));hp=get(self.p,'Current HP');before=get(self.s,'DamageTaken');put(self.p,'can_be_damaged',True)
  u.GameplayStatics.apply_damage(self.p,100000,self.pc,self.p,None);yield from self.waitmode(7);yield .2
  self.check('Death immediately opens the statistics archive',get(self.pc,'FlowState')==6 and get(self.pc,'CampaignArchiveOpen') and get(self.pc,'ArchiveWidget').is_in_viewport())
  self.check('Lethal damage records actual HP loss only',abs(get(self.s,'DamageTaken')-before-hp)<.01,[get(self.s,'DamageTaken')-before,hp])
  self.check('Dead file has no checkpoint and one terminated record',not get(self.s,'HasCheckpoint') and get(self.s,'Archived') and get(self.s,'Deaths')==1 and len(get(self.s,'RecordTitles'))==count+1 and 'TERMINATED' in str(get(self.s,'RecordTitles')[-1]))
  self.check('Dead file stops enemies and disables Continue',not get(self.d,'Running') and get(get(self.pc,'ArchiveWidget'),'V2ScreenMode')==3)
  self.pc.call_method('ContinueCampaign');yield .2;self.check('Direct Continue cannot bypass the dead-file rule',get(self.pc,'CampaignMode')==7)
  self.shot('terminated-file');yield .2
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();yield 1.4;u.GroupBEditorLibrary.run('{"action":"play"}');yield 1.6;self.refs()
  self.check('Death checkpoint remains invalid after a fresh session',not get(self.s,'HasCheckpoint') and get(self.s,'Archived') and get(self.s,'Deaths')==1)
  self.pc.call_method('ContinueCampaign');yield .4;self.check('Fresh-session dead file cannot launch',get(self.pc,'CampaignMode')==0)
  self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.refs()
  self.check('Only a new file restarts at the first-round prologue',get(self.s,'ActiveRecordId')==oldid+1 and get(self.s,'Stage')==1 and get(self.s,'NeedLogout') and get(self.s,'Deaths')==0 and get(self.s,'RunSeconds')==0)
  self.check('Terminated history survives starting a new file',len(get(self.s,'RecordTitles'))==count+1 and 'TERMINATED' in str(get(self.s,'RecordTitles')[-1]))
  weather=[get(self.s,'WeatherRound'+str(i)) for i in range(1,13)]
  self.check('All six map pairs receive different valid random weather',all(0<=v<6 for v in weather) and all(weather[i]!=weather[i+1] for i in range(0,12,2)),weather)
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'death-archive.json').write_text(json.dumps(dict(passed=ok,fixture='PIE actual lethal damage; save to disk and fresh GameInstance reload.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
death_archive=DeathArchive()

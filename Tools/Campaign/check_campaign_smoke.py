import unreal as u,time,json,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Campaign';OUT.mkdir(exist_ok=True)
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class Smoke:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def log(self):
  w=u.EditorLevelLibrary.get_game_world();p=u.GameplayStatics.get_player_controller(w,0);d=get(p,'AlphaDirector');s=get(p,'CampaignState')
  return dict(world=w.get_name(),flow=get(p,'FlowState'),mode=get(p,'CampaignMode'),ready=get(p,'AlphaReady'),initialized=get(p,'CampaignInitialized'),stage=get(s,'Stage') if s else None,dstage=get(d,'WaveIndex'),phase=get(d,'Phase'),running=get(d,'Running'),enemies=len(get(d,'ActiveEnemies')))
 def check(self,n,b):self.results.append(dict(check=n,passed=bool(b),state=self.log()));assert b,(n,self.log())
 def cases(self):
  self.check('GameInstance and controller initialize campaign',get(self.pc,'CampaignInitialized'))
  self.pc.call_method('BeginNewCampaign');yield 4
  self.check('New test enters prologue without enemies',get(self.pc,'CampaignMode')==9 and len(get(get(self.pc,'AlphaDirector'),'ActiveEnemies'))==0)
  u.SystemLibrary.execute_console_command(self.world,'Shot showui filename='+str(OUT/'prologue.png'),self.pc);yield .2
  self.pc.call_method('TryCampaignLogout');yield .4
  self.check('Logout failure enters loading before round one',get(self.pc,'CampaignMode')==5)
  u.SystemLibrary.execute_console_command(self.world,'Shot showui filename='+str(OUT/'logout-failed.png'),self.pc);yield 4
  self.check('Round one starts with six normal enemies',get(self.pc,'CampaignMode')==2 and get(get(self.pc,'AlphaDirector'),'WaveIndex')==1 and len(get(get(self.pc,'AlphaDirector'),'ActiveEnemies'))==6)
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'smoke.json').write_text(json.dumps(dict(passed=ok,results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>45:raise TimeoutError(str(self.log()))
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
campaign_smoke=Smoke()

"""Sequential independent NewMap regression fixtures; no test data is saved to assets."""
import unreal as u,runpy,time,json,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve()
class IntegrationBatch:
 def __init__(self):
  self.items=[('check_two_slots.py','Saved/Presentation/two-slot-runtime.json'),('check_weapon_handling.py','Saved/Presentation/handling-runtime.json'),('check_combat_ring.py','Saved/Vertical/combat-ring-runtime.json'),('check_presentation.py','Saved/Presentation/runtime.json')];self.current=None;self.due=time.monotonic()+1;self.results=[];self.start=time.time();self.handle=u.register_slate_post_tick_callback(self.tick)
 def tick(self,dt):
  try:
   if time.monotonic()<self.due:return
   if self.current:
    p=ROOT/self.current[1]
    if not p.exists() or p.stat().st_mtime<self.teststart:return
    data=json.loads(p.read_text());self.results.append(dict(script=self.current[0],passed=data['passed'],checks=len(data['results']),error=data.get('error')));self.current=None;self.due=time.monotonic()+1;return
   if u.EditorLevelLibrary.get_game_world():return
   if not self.items:
    (ROOT/'Saved/Presentation/integration-batch.json').write_text(json.dumps(self.results,indent=2));u.unregister_slate_post_tick_callback(self.handle);return
   self.current=self.items.pop(0);self.teststart=time.time();self.ns=runpy.run_path(str(ROOT/'Tools/Alpha'/self.current[0]));self.due=time.monotonic()+1
  except Exception:
   (ROOT/'Saved/Presentation/integration-batch-error.txt').write_text(traceback.format_exc());u.unregister_slate_post_tick_callback(self.handle)
integration_batch=IntegrationBatch()

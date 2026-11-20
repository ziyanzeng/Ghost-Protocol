"""Start an explicit-loadout PIE review. Use mouse / R / Q yourself; the observer never fires, reloads, swaps or changes ammo. Call native_reload_view.stop() in the editor queue to clean up."""
import unreal as u,json,sys,pathlib,time
r=pathlib.Path(u.Paths.project_dir());sys.path.insert(0,str(r/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
class NativeReloadView(AlphaPIEFixture):
 def __init__(self):
  self.native_events=[];self.captures=set();self.last=None
  super().__init__('Native input animation review - explicit loadout','native-reload-preview.json')
 def step(self):
  if self.phase==0:
   for n in ['BP_SKM_Pistol','BP_KA47_X']:self.player.call_method('GrantComponentWeapon',(u.load_class(None,'/Game/_Project/Props/Weapons/'+n+'.'+n+'_C'),))
   self.phase=1;self.due=u.GameplayStatics.get_time_seconds(self.world)+1
  else:
   u.unregister_slate_post_tick_callback(self.handle);self.observer=u.register_slate_post_tick_callback(self.observe)
 def observe(self,dt):
  w=self.player.get_editor_property('Active Weapon Component')
  if not u.SystemLibrary.is_valid(w):return
  p=lambda n:w.get_editor_property(n)
  state=dict(weapon=w.get_class().get_name(),magazine=p('Magazine Ammo'),reserve=p('Reserve Ammo'),reloading=p('Reloading'),shots=p('Shots Fired'),shown=p('AlphaViewShown'))
  if state!=self.last:
   self.native_events.append(dict(time=u.GameplayStatics.get_time_seconds(self.world),**state));self.last=state
   self.report.write_text(json.dumps(dict(scope='Explicit loadout; no scripted fire/reload/swap. Native input review, not normal-economy play.',events=self.native_events),indent=2))
  if p('Reloading'):
   remaining=p('AlphaReloadEndsAt')-u.GameplayStatics.get_time_seconds(self.world);fraction=1-remaining/max(p('AlphaReloadDuration'),.01);key=(state['weapon'],state['shots'])
   if fraction>.4 and key not in self.captures:
    self.captures.add(key);u.SystemLibrary.execute_console_command(self.world,'HighResShot 1 filename='+str(r/'Saved/Alpha/AnimationImport'/('native-'+state['weapon']+'-reload.png')),self.controller)
 def stop(self):
  u.unregister_slate_post_tick_callback(self.observer);self.levels.editor_request_end_play();self.cleanup_handle=u.register_slate_post_tick_callback(self.finish_cleanup)
native_reload_view=NativeReloadView()

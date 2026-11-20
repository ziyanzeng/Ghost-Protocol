"""Controlled PIE checks: actual component firing/reload timers, explicit ammo setup."""
import sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class AutomaticReloadCheck(AlphaPIEFixture):
 def __init__(self):super().__init__('Automatic reload follow-up fixture','automatic-reload-checks.json');self.actions=None
 def step(self):
  if self.actions is None:self.phase=1;self.actions=self.cases()
  try:self.due=u.GameplayStatics.get_time_seconds(self.world)+next(self.actions)
  except StopIteration:self.finish('Controlled component calls and explicit ammo/inventory setup. Actual game-time reload, firing, presentation and transfer paths; not normal economy or physical mouse acceptance.')
 def ammo(self,w):return [get(w,'Magazine Ammo'),get(w,'Reserve Ammo')]
 def cases(self):
  self.player.character_movement.disable_movement();self.player.set_actor_location(u.Vector(0,0,5000),False,True)
  for name in ['BP_SKM_Pistol','BP_KA47_X']:
   self.player.call_method('GrantComponentWeapon',(u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C'),));yield .1
   w=get(self.player,'Active Weapon Component');put(w,'Fire Mode',0);put(w,'Magazine Ammo',1);put(w,'Reserve Ammo',80)
   w.call_method('StartFiring');w.call_method('StopFiring')
   self.check(name+' last accepted shot starts reload without R',get(w,'Reloading') and self.ammo(w)==[0,80] and get(w,'AlphaReloadInstance') is not None,self.ammo(w))
   deadline=get(w,'AlphaReloadEndsAt');yield .25
   for _ in range(4):w.call_method('StartFiring');w.call_method('StopFiring')
   self.check(name+' empty trigger presses neither interrupt nor restart timer',get(w,'Reloading') and get(w,'AlphaReloadEndsAt')==deadline)
   yield max(0,deadline-u.GameplayStatics.get_time_seconds(self.world))+.2
   cap=get(w,'Magazine Capacity');self.check(name+' automatic reload transfers once',self.ammo(w)==[cap,80-cap],self.ammo(w))
   put(w,'Magazine Ammo',4);before=get(w,'Reserve Ammo');w.call_method('BeginReload');yield .2
   w.call_method('StartFiring');w.call_method('StopFiring')
   self.check(name+' loaded manual reload still cancels on fire',not get(w,'Reloading') and self.ammo(w)==[3,before],self.ammo(w))
   yield get(w,'AlphaReloadDuration')+.1
   self.check(name+' cancelled manual reload cannot transfer later',self.ammo(w)==[3,before])
   put(w,'Magazine Ammo',0);put(w,'Reserve Ammo',0);yield .15
   self.check(name+' no reserve produces no reload loop',not get(w,'Reloading'))
   w.call_method('AddReserveAmmo',(10,));yield .15
   self.check(name+' new reserve restarts empty equipped weapon automatically',get(w,'Reloading') and self.ammo(w)==[0,10])
   yield get(w,'AlphaReloadDuration')+.2
   self.check(name+' limited reserve transfers only available ten',self.ammo(w)==[10,0],self.ammo(w))
   put(w,'Magazine Ammo',1);put(w,'Reserve Ammo',100);put(w,'Fire Mode',2);put(w,'Reload Speed Multiplier',2)
   shots=get(w,'Shots Fired');w.call_method('StartFiring');yield .1
   self.check(name+' held automatic trigger survives auto reload',get(w,'Reloading') and get(w,'Trigger Held'))
   yield get(w,'AlphaReloadDuration')+.35
   w.call_method('StopFiring');self.check(name+' held automatic fire resumes after reload',get(w,'Shots Fired')>shots+1,get(w,'Shots Fired')-shots)
   # Inactive inventory components must not spend their reserve in the background.
   other='BP_KA47_X' if name=='BP_SKM_Pistol' else 'BP_SKM_Pistol'
   self.player.call_method('GrantComponentWeapon',(u.load_class(None,f'/Game/_Project/Props/Weapons/{other}.{other}_C'),));yield .15
   if get(self.player,'Active Weapon Component')==w:self.player.call_method('SwapComponentWeapon');yield .1
   put(w,'Magazine Ammo',0);put(w,'Reserve Ammo',50);yield .2
   self.check(name+' holstered empty weapon does not auto reload',not get(w,'Reloading') and self.ammo(w)==[0,50])
   self.player.call_method('SwapComponentWeapon');yield .15
   self.check(name+' equipping empty weapon starts normal reload',get(self.player,'Active Weapon Component')==w and get(w,'Reloading'))
   yield get(w,'AlphaReloadDuration')+.2
  put(w,'Magazine Ammo',0);put(w,'Reserve Ammo',50);put(self.director,'AlphaShopOpen',True);yield .2
  self.check('open shop blocks automatic reload',not get(w,'Reloading'))
  put(self.director,'AlphaShopOpen',False);yield .2
  self.check('closing shop permits automatic reload',get(w,'Reloading'))
  u.GameplayStatics.apply_damage(self.player,10000,self.controller,self.player,None);yield .2
  self.check('death clears automatic reload and held trigger',not get(w,'Reloading') and not get(w,'Trigger Held'))
automatic_reload_check=AutomaticReloadCheck()

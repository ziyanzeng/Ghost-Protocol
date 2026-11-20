"""Presentation fixture, not normal-economy play or mouse acceptance.

Use the existing source map and explicit grants to inspect paired clips,
real component reload timers, interruption, resupply, speed and bone motion.
"""
import json,sys,time
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
P='/Game/_Project/Props/Weapons/'
def prop(x,n):return x.get_editor_property(n)
def ammo(x):return [prop(x,'Magazine Ammo'),prop(x,'Reserve Ammo')]
class ReloadPresentationCheck(AlphaPIEFixture):
 def __init__(self):
  super().__init__('Alpha paired reload presentation fixture','reload-presentation-checks.json');self.iterator=None
 def later(self,seconds):self.due=u.GameplayStatics.get_time_seconds(self.world)+seconds
 def step(self):
  if self.iterator is None:self.phase=1;self.iterator=self.steps()
  try:self.later(next(self.iterator))
  except StopIteration:self.finish('Explicit grants and ammo setup. Component reload calls and sampled animated bones. Not a normal playthrough or physical mouse test.')
 def active(self):return prop(self.player,'Active Weapon Component')
 def input(self,key,event):
  result=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))));assert not result.get('error'),result
 def gunclass(self,name):return u.load_class(None,P+name+'.'+name+'_C')
 def playing(self,w):
  instance=prop(w,'AlphaReloadInstance');montage=prop(w,'AlphaReloadMontage')
  return bool(instance and montage and instance.montage_is_playing(montage))
 def screenshot(self,name):
  # Captures can stall rendering long enough to consume a two-second reload.
  # Keep timed regression separate from optional visual capture sessions.
  if globals().get('ALPHA_CAPTURE_RELOAD',False):u.SystemLibrary.execute_console_command(self.world,'HighResShot 1 filename='+str(ROOT/'Saved/Alpha/AnimationImport'/name),self.controller)
 def steps(self):
  self.player.call_method('GrantComponentWeapon',(self.gunclass('BP_SKM_Pistol'),))
  yield .35
  self.pistol=self.active();fp=prop(self.player,'FirstPersonMesh');cam=prop(self.player,'FirstPersonCamera')
  self.check('initial pistol remains source component',self.pistol.get_class()==self.gunclass('BP_SKM_Pistol'),str(self.pistol.get_class()))
  self.check('pistol animation view configured',prop(self.pistol,'AlphaViewShown'),str(self.pistol.get_skinned_asset()))
  self.rest=[prop(cam,'FirstPersonFieldOfView'),prop(cam,'FirstPersonScale')]
  self.pistol.set_editor_property('Magazine Ammo',17,u.PropertyAccessChangeNotifyMode.NEVER);self.pistol.call_method('BeginReload',());self.check('pistol reload starts immediately',prop(self.pistol,'Reloading'),{n:str(prop(self.pistol,n)) for n in ['Magazine Capacity','Magazine Ammo','Reserve Ammo','Reloading','AlphaReloadClip']});yield .32
  self.check('pistol hand montage is playing',self.playing(self.pistol),{n:str(prop(self.pistol,n)) for n in ['AlphaReloadClip','AlphaMechanicsClip','AlphaReloadDuration','AlphaReloadEndsAt','Reloading','Magazine Ammo','Reserve Ammo','AlphaViewShown','AlphaReloadInstance','AlphaReloadMontage']})
  self.check('pistol magazine uses paired clip',self.pistol.get_animation_mode()==u.AnimationMode.ANIMATION_SINGLE_NODE,str(self.pistol.get_animation_mode()))
  initial=self.pistol.get_socket_transform('Magazine',u.RelativeTransformSpace.RTS_COMPONENT).translation
  self.check('pistol reserve unchanged until completion',ammo(self.pistol)==[17,180],ammo(self.pistol));self.pistol.call_method('AddReserveAmmo',(10,))
  self.screenshot('pistol-reload-start.png');yield .4
  moved=self.pistol.get_socket_transform('Magazine',u.RelativeTransformSpace.RTS_COMPONENT).translation
  self.check('pistol magazine bone moves',initial.distance(moved)>1,[initial.to_tuple(),moved.to_tuple()]);self.screenshot('pistol-reload-middle.png');yield 1.
  self.check('pistol finishes with current reserve',ammo(self.pistol)==[18,189] and not prop(self.pistol,'Reloading'),ammo(self.pistol))
  self.check('pistol framing restored',all(abs(prop(cam,n)-v)<.01 for n,v in zip(['FirstPersonFieldOfView','FirstPersonScale'],self.rest)),str(cam))
  self.player.call_method('GrantComponentWeapon',(self.gunclass('BP_KA47_X'),));yield .5
  self.rifle=self.active();hands=prop(self.player,'AlphaRifleHands');gloves=prop(self.player,'AlphaRifleGloves')
  self.check('rifle keeps teammate class',self.rifle.get_class()==self.gunclass('BP_KA47_X'),str(self.rifle.get_class()))
  self.check('only rifle hands are shown',hands.is_visible() and gloves.is_visible() and not fp.is_visible(),[hands.is_visible(),gloves.is_visible(),fp.is_visible()])
  self.check('source paired attachment restored',self.rifle.get_attach_parent()==hands and str(self.rifle.get_attach_socket_name())=='hand_r',str(self.rifle.get_relative_transform()))
  self.screenshot('rifle-idle.png');yield .15
  self.rifle.set_editor_property('Magazine Ammo',8,u.PropertyAccessChangeNotifyMode.NEVER);self.rifle.call_method('BeginReload');yield .3
  self.check('partial rifle selects partial pair',str(prop(self.rifle,'AlphaReloadClip').get_name())=='AS_Rifle_Reload' and str(prop(self.rifle,'AlphaMechanicsClip').get_name())=='AS_Weapon_Rifle_Reload',str(prop(self.rifle,'AlphaReloadClip')))
  self.check('rifle hands actually play',self.playing(self.rifle),str(prop(self.rifle,'AlphaReloadMontage')))
  first=self.rifle.get_socket_transform('mag01',u.RelativeTransformSpace.RTS_COMPONENT).translation;hand_first=hands.get_socket_transform('hand_l',u.RelativeTransformSpace.RTS_COMPONENT).translation
  self.screenshot('rifle-reload-start.png');yield .55
  second=self.rifle.get_socket_transform('mag01',u.RelativeTransformSpace.RTS_COMPONENT).translation;hand_second=hands.get_socket_transform('hand_l',u.RelativeTransformSpace.RTS_COMPONENT).translation
  self.check('paired rifle magazine and hand move',first.distance(second)>1 and hand_first.distance(hand_second)>1,[first.distance(second),hand_first.distance(hand_second)])
  self.screenshot('rifle-reload-middle.png')
  # Bone inspection/capture and holster/resume use separate reloads, so slow
  # editor frames cannot consume the entire two-second interruption window.
  yield max(.1,prop(self.rifle,'AlphaReloadEndsAt')-u.GameplayStatics.get_time_seconds(self.world)+.15)
  self.rifle.set_editor_property('Magazine Ammo',8,u.PropertyAccessChangeNotifyMode.NEVER)
  self.rifle.set_editor_property('Reserve Ammo',400,u.PropertyAccessChangeNotifyMode.NEVER)
  self.rifle.call_method('BeginReload');yield .1
  self.player.call_method('SwapComponentWeapon');yield .2
  self.check('switch stops old montage and hides rifle hands',not prop(self.rifle,'AlphaViewShown') and not hands.is_visible() and fp.is_visible() and not self.playing(self.rifle),None)
  self.check('holster retains existing reload timer',prop(self.rifle,'Reloading') and ammo(self.rifle)==[8,400],ammo(self.rifle))
  self.player.call_method('SwapComponentWeapon');yield .15
  self.check('switch back resumes remaining animation',self.playing(self.rifle) and prop(self.rifle,'Reloading'),dict(playing=self.playing(self.rifle),reloading=prop(self.rifle,'Reloading'),ammo=ammo(self.rifle),remaining=prop(self.rifle,'AlphaReloadEndsAt')-u.GameplayStatics.get_time_seconds(self.world)))
  yield max(.1,prop(self.rifle,'AlphaReloadEndsAt')-u.GameplayStatics.get_time_seconds(self.world)+.15)
  self.check('single transfer after switch and resume',ammo(self.rifle)==[40,368] and not prop(self.rifle,'Reloading'),ammo(self.rifle))
  self.rifle.set_editor_property('Magazine Ammo',0,u.PropertyAccessChangeNotifyMode.NEVER);self.rifle.set_editor_property('Reload Speed Multiplier',1.9,u.PropertyAccessChangeNotifyMode.NEVER);self.rifle.call_method('BeginReload');yield .2
  self.check('empty rifle selects empty pair',str(prop(self.rifle,'AlphaReloadClip').get_name())=='AS_Rifle_Reload_Empty' and str(prop(self.rifle,'AlphaMechanicsClip').get_name())=='AS_Weapon_Rifle_Reload_Empty',None)
  self.check('upgraded duration follows existing timer',abs(prop(self.rifle,'AlphaReloadDuration')-2/1.9)<.01,prop(self.rifle,'AlphaReloadDuration'))
  self.rifle.call_method('AddReserveAmmo',(10,));self.check('resupply during empty reload stays in reserve',ammo(self.rifle)==[0,378],ammo(self.rifle));yield .3
  self.screenshot('rifle-empty-reload.png');yield .7
  self.check('upgraded reload completes exact transfer',ammo(self.rifle)==[40,338] and not prop(self.rifle,'Reloading'),ammo(self.rifle))
  self.rifle.call_method('BeginReload');yield .1
  self.check('full magazine does not replay reload',not prop(self.rifle,'Reloading') and not self.playing(self.rifle),None)
  self.rifle.set_editor_property('Magazine Ammo',0,u.PropertyAccessChangeNotifyMode.NEVER);self.rifle.set_editor_property('Reserve Ammo',0,u.PropertyAccessChangeNotifyMode.NEVER);self.rifle.call_method('BeginReload');yield .1
  self.check('empty reserve does not start animation',not prop(self.rifle,'Reloading') and not self.playing(self.rifle),None)
  u.GameplayStatics.apply_damage(self.player,10000,self.controller,self.player,None);yield .2
  self.check('death hides imported hands',not hands.is_visible() and not prop(self.rifle,'AlphaViewShown'),None)
reload_presentation_check=ReloadPresentationCheck()

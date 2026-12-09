"""Controlled PIE regression of corrected roles, mouse scale and cosmetics.

Explicit isolated placements, input injection, grants and ammo setup. These
checks are not a normal-economy playthrough or a subjective audio review.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
def get(x,n):return x.get_editor_property(n)
def put(x,n,v):x.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class CorrectionCheck(AlphaPIEFixture):
 def __init__(self):
  super().__init__('Alpha combat input and feedback fixture','combat-input-feedback-checks.json');self.iterator=None
 def step(self):
  if self.iterator is None:self.phase=1;self.iterator=self.steps()
  try:self.due=u.GameplayStatics.get_time_seconds(self.world)+next(self.iterator)
  except StopIteration:self.finish('Isolated airborne placements, direct attack/reload calls, injected analog input, grants and ammo setup. Not normal gameplay, visual or subjective audio acceptance.')
 def axis(self,key,value):
  result=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,value=value))));assert not result.get('error'),result
 def button(self,event):
  result=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key='LeftMouseButton',event=event))));assert not result.get('error'),result
 def place(self,actor,xyz):
  actor.character_movement.stop_movement_immediately();actor.character_movement.disable_movement()
  actor.set_actor_location(u.Vector(*xyz),False,True)
 def steps(self):
  self.place(self.player,(0,0,5000))
  self.check('both mouse axes default to tuned 0.15 multiplier',all(abs(get(self.player,'MouseSensitivity'+a)-.15)<1e-6 for a in ['X','Y']))
  for axis,field in [('X','yaw'),('Y','pitch')]:
   samples=[]
   for sensitivity in [1.,.1]:
    put(self.player,'MouseSensitivity'+axis,sensitivity);self.controller.set_control_rotation(u.Rotator());yield .1
    start=getattr(self.controller.get_control_rotation(),field);self.axis('Mouse'+axis,10);yield .15
    delta=(getattr(self.controller.get_control_rotation(),field)-start+180)%360-180;samples.append(delta)
   self.check('single mouse multiplier on '+axis,abs(samples[0])>.001 and abs(samples[1]/samples[0]-.1)<.005,samples)
  for kind in [0,1]:
   self.place(self.player,(0,0,5000));hp=get(self.player,'Current HP')
   enemy=self.director.call_method('SpawnKind',(kind,u.Vector(1000,0,5000)));assert enemy
   put(enemy,'AlphaContinuousMovement',False) # Isolate attacks; movement has its own formal-map fixture.
   ai=enemy.get_controller();ai.brain_component.stop_logic('Isolated Alpha melee regression');self.place(enemy,(1000,0,5000))
   self.check(f'role {kind} retains Lyra model and has no gun',enemy.mesh.get_skinned_asset().get_name()=='SKM_Manny' and not get(enemy,'TacticalGun').is_visible(),str(enemy.mesh.get_skinned_asset()))
   enemy.call_method('TryAttack');yield 1.6
   self.check(f'role {kind} cannot fire at range',get(self.player,'Current HP')==hp and get(enemy,'AttackState')==0 and not get(enemy,'TacticalMode'),[get(self.player,'Current HP'),get(enemy,'AttackState')])
   self.place(enemy,(120,0,5000));enemy.call_method('TryAttack');yield .2
   self.check(f'role {kind} telegraphs melee without contact damage',get(self.player,'Current HP')==hp and get(enemy,'AttackState')==1,[get(self.player,'Current HP'),get(enemy,'AttackState')])
   self.place(self.player,(0,500,5000));yield .45
   self.check(f'role {kind} misses a dodge and enters recovery',get(self.player,'Current HP')==hp and get(enemy,'AttackState')==4,[get(self.player,'Current HP'),get(enemy,'AttackState')])
   enemy.call_method('FinishRecovery');self.place(enemy,(120,0,5000));self.place(self.player,(0,0,5000));enemy.call_method('TryAttack');yield .65
   damage=get(enemy,'Damage')
   self.check(f'role {kind} applies one close-range hit',abs(get(self.player,'Current HP')-(hp-damage))<.001,[hp,get(self.player,'Current HP'),damage])
   enemy.call_method('FinishAttack');enemy.call_method('FinishAttack');yield .2
   self.check(f'role {kind} rejects repeated strike completion',abs(get(self.player,'Current HP')-(hp-damage))<.001)
   enemy.call_method('StopEnemy');enemy.destroy_actor();put(self.director,'ActiveEnemies',[])
  flashclass=u.load_class(None,'/Game/RelayNine/Armory/Effects/BP_ShotFlash.BP_ShotFlash_C')
  for name in ['BP_SKM_Pistol','BP_KA47_X']:
   asset='/Game/_Project/Props/Weapons/'+name
   self.player.call_method('GrantComponentWeapon',(u.load_class(None,asset+'.'+name+'_C'),));yield .3
   w=get(self.player,'Active Weapon Component');self.check(name+' has a muzzle socket',w.does_socket_exist('Muzzle'))
   shots=get(w,'Shots Fired');feedback=get(w,'AlphaShotFeedbackCount');ammo=get(w,'Magazine Ammo')
   w.call_method('TryFire')
   self.check(name+' accepted shot plays feedback once',get(w,'Shots Fired')==shots+1 and get(w,'AlphaShotFeedbackCount')==feedback+1 and get(w,'Magazine Ammo')==ammo-1)
   flashes=u.GameplayStatics.get_all_actors_of_class(self.world,flashclass)
   self.check(name+' muzzle actor attaches at actual socket',any(get(f,'RootComponent').get_attach_parent()==w and f.get_actor_location().distance(w.get_socket_location('Muzzle'))<1 for f in flashes),len(flashes))
   w.call_method('TryFire');self.check(name+' cooldown rejects duplicate feedback',get(w,'AlphaShotFeedbackCount')==feedback+1)
   yield .2
   put(w,'Magazine Ammo',0);put(w,'Reserve Ammo',0);w.call_method('TryFire');yield .1
   self.check(name+' dry shot produces no cosmetic event',get(w,'AlphaShotFeedbackCount')==feedback+1 and not get(w,'Reloading'))
   put(w,'Reserve Ammo',200);put(w,'Reload Speed Multiplier',1.9)
   start=get(w,'AlphaReloadCueCount');w.call_method('BeginReload');duration=get(w,'AlphaReloadDuration');yield duration*.22
   elapsed=1-(get(w,'AlphaReloadEndsAt')-u.GameplayStatics.get_time_seconds(self.world))/duration
   expected_step=sum(elapsed>=p for p in [.16,.38,.65,.83])
   self.check(name+' reload cues follow normalized game time',get(w,'AlphaReloadAudioStep')==expected_step and expected_step>=1,[get(w,'AlphaReloadAudioStep'),elapsed,get(w,'AlphaLastReloadCue')])
   voice=get(w,'AlphaReloadAudio')
   if u.SystemLibrary.is_valid(voice):self.check(name+' sampled reload audio is a game sound',not get(voice,'bIsUISound'),str(voice))
   yield duration*.72
   expected=5 if name=='BP_SKM_Pistol' else 4
   self.check(name+' empty reload plays exact source phases',get(w,'AlphaReloadCueCount')-start==expected and get(w,'AlphaReloadAudioStep')==4,[get(w,'AlphaReloadCueCount')-start,get(w,'AlphaReloadAudioStep')])
   yield duration*.2
   self.check(name+' completion clears reload voice',not get(w,'Reloading') and get(w,'AlphaReloadAudio') is None)
   put(w,'Magazine Ammo',get(w,'Magazine Capacity')-1);start=get(w,'AlphaReloadCueCount');w.call_method('BeginReload');yield duration*1.15
   self.check(name+' partial reload omits empty charge',get(w,'AlphaReloadCueCount')-start==3,get(w,'AlphaReloadCueCount')-start)
   put(w,'Magazine Ammo',get(w,'Magazine Capacity')-3);put(w,'Fire Mode',0)
   before_ammo=[get(w,'Magazine Ammo'),get(w,'Reserve Ammo')];w.call_method('BeginReload');yield duration*.3
   self.button('press');yield .15;self.button('release')
   expected_ammo=[before_ammo[0]-1,before_ammo[1]]
   self.check(name+' fire press interrupts loaded reload and fires immediately',not get(w,'Reloading') and [get(w,'Magazine Ammo'),get(w,'Reserve Ammo')]==expected_ammo,[get(w,'Reloading'),get(w,'Magazine Ammo'),get(w,'Reserve Ammo')])
   self.check(name+' interruption stops montage and reload voice',get(w,'AlphaReloadInstance') is None and get(w,'AlphaReloadAudio') is None)
   yield duration+.1
   self.check(name+' cancelled timer does not transfer ammo later',[get(w,'Magazine Ammo'),get(w,'Reserve Ammo')]==expected_ammo)
   w.call_method('CompleteReload')
   self.check(name+' stale completion cannot transfer ammo',[get(w,'Magazine Ammo'),get(w,'Reserve Ammo')]==expected_ammo)
   put(w,'Magazine Ammo',0);before_reserve=get(w,'Reserve Ammo');shots=get(w,'Shots Fired')
   w.call_method('BeginReload');yield duration*.2
   self.button('press');yield .15;self.button('release')
   self.check(name+' fire press cannot interrupt empty reload',get(w,'Reloading') and get(w,'Magazine Ammo')==0 and get(w,'Reserve Ammo')==before_reserve and get(w,'Shots Fired')==shots)
   yield duration
   self.check(name+' empty reload still transfers exactly once',not get(w,'Reloading') and get(w,'Magazine Ammo')==get(w,'Magazine Capacity') and get(w,'Reserve Ammo')==before_reserve-get(w,'Magazine Capacity'))
  w=get(self.player,'Active Weapon Component');put(w,'Magazine Ammo',0);w.call_method('BeginReload');yield get(w,'AlphaReloadDuration')*.2
  self.player.call_method('SwapComponentWeapon');yield .15
  self.check('switch stops holstered reload audio',get(w,'AlphaReloadAudio') is None)
  u.GameplayStatics.apply_damage(self.player,10000,self.controller,self.player,None);yield .25
  for weapon in get(self.player,'_Weapons').values():
   if u.SystemLibrary.is_valid(weapon):self.check('death leaves no component reload voice '+weapon.get_name(),get(weapon,'AlphaReloadAudio') is None)
correction_check=CorrectionCheck()

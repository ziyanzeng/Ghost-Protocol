"""Exercise actual tracking-to-lock transitions with ten controlled snipers."""
import math,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
class SniperLockCheck(AlphaPIEFixture):
 def __init__(self):super().__init__('TemporarySniperLockFixture','sniper-lock-checks.json')
 def locked(self):return [e for e in self.snipers if not e.get_editor_property('Dead') and not e.get_editor_property('Stopped') and e.get_editor_property('CombatActive') and e.get_editor_property('AttackState')==3]
 def update(self,e):e.call_method('TacticalUpdateAttack')
 def step(self):
  if self.phase==0:
   self.director.set_editor_property('WaveIndex',1)
   self.player.set_actor_location(unreal.Vector(0,0,5000),False,True);self.player.character_movement.disable_movement()
   self.snipers=[]
   for i in range(10):
    angle=math.pi*2*i/10
    enemy=self.director.call_method('SpawnKind',(3,unreal.Vector(1000*math.cos(angle),1000*math.sin(angle),5000)))
    assert enemy
    enemy.set_actor_tick_enabled(False);enemy.character_movement.disable_movement()
    controller=enemy.get_controller()
    if controller and controller.brain_component:controller.brain_component.stop_logic('Controlled sniper lock fixture')
    enemy.set_editor_property('TacticalMoving',False);self.snipers.append(enemy)
   self.phase=1;self.due=unreal.GameplayStatics.get_time_seconds(self.world)+.3
  elif self.phase==1:
   for e in self.snipers:
    e.set_editor_property('AttackState',2);e.set_editor_property('StateEndsAt',-1.0);self.update(e)
   states=[e.get_editor_property('AttackState') for e in self.snipers]
   self.check('ten simultaneous tracking snipers produce only four locks',len(self.locked())==4 and states.count(2)==6,dict(states=states,has_sight=[e.get_editor_property('HasSight') for e in self.snipers],ranges=[e.get_editor_property('AttackRange') for e in self.snipers],player_location=str(self.player.get_actor_location()),capsule_visibility=str(self.player.capsule_component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)),targets=[str(e.get_editor_property('Target')) for e in self.snipers]))
   locked=self.locked();waiting=[e for e in self.snipers if e not in locked]
   self.check('waiting snipers retain tracking with a short retry',all(e.get_editor_property('StateEndsAt')>unreal.GameplayStatics.get_time_seconds(self.world) for e in waiting),[e.get_editor_property('DebugState') for e in waiting])
   self.check('admitted snipers retain the original warning duration',all(e.get_editor_property('StateEndsAt')-unreal.GameplayStatics.get_time_seconds(self.world)>=e.get_editor_property('TacticalLock')-.03 for e in locked),[e.get_editor_property('TacticalLock') for e in locked])
   direction=locked[0].get_editor_property('ShotDirection');self.player.set_actor_location(unreal.Vector(0,100,5000),False,True);self.update(locked[0])
   self.check('locked shot direction stays fixed while player moves',locked[0].get_editor_property('ShotDirection')==direction,str(direction))
   locked[0].call_method('TacticalRecover');waiting[0].set_editor_property('StateEndsAt',-1.0);self.update(waiting[0])
   self.check('recovery releases one slot for a waiting sniper',waiting[0] in self.locked() and len(self.locked())==4,[e.get_name() for e in self.locked()])
   unreal.GameplayStatics.apply_damage(locked[1],999999,self.controller,self.player,None)
   waiting[1].set_editor_property('StateEndsAt',-1.0);self.update(waiting[1])
   self.check('death releases a lock without a stale reservation',waiting[1] in self.locked() and len(self.locked())==4)
   locked[2].call_method('StopEnemy');waiting[2].set_editor_property('StateEndsAt',-1.0);self.update(waiting[2])
   self.check('stopping an enemy releases its lock',waiting[2] in self.locked() and len(self.locked())==4)
   waiting[3].set_editor_property('Kind',0)
   self.check('other enemy roles do not use the sniper quota',waiting[3].call_method('CanEnterAlphaSniperLock'))
   waiting[3].set_editor_property('Kind',3);waiting[3].set_editor_property('LyraPresentation',False)
   self.check('historical robot snipers retain their original transition',waiting[3].call_method('CanEnterAlphaSniperLock'))
   waiting[3].set_editor_property('LyraPresentation',True)
   self.director.call_method('StopRun')
   self.check('stopping the run leaves no active lock slots',len(self.locked())==0,len(self.locked()))
   self.finish('Ten real sniper actors with frozen movement and controlled tracking deadlines; original range, aim and tracking-to-lock graphs execute. Normal combat readability and evasion still need playtesting.')
sniper_lock_check=SniperLockCheck()

"""Controlled PIE geometry checks for one finite component-weapon damage chain.

Enemies and blockers are frozen above the map to isolate trace behavior. These
are explicit mechanic fixtures, not normal combat or navigation acceptance.
"""
import sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
class DamageChainCheck(AlphaPIEFixture):
 def __init__(self):
  self.victims=[];self.blockers=[];self.actions=None
  super().__init__('TemporaryDamageChainFixture','damage-chain-checks.json')
 def spawn(self,kind=0,x=0,y=0):
  e=self.director.call_method('SpawnKind',(kind,unreal.Vector(x,y,5000)))
  assert e,'Fixture enemy did not spawn'
  e.set_actor_tick_enabled(False);e.character_movement.disable_movement()
  ai=e.get_controller()
  if ai and ai.brain_component:ai.brain_component.stop_logic('Controlled damage-chain fixture')
  self.victims.append(e);return e
 def clear(self):
  for e in self.victims:
   shield=e.get_editor_property('ShieldActor')
   if unreal.SystemLibrary.is_valid(shield):shield.destroy_actor()
   e.destroy_actor()
  for b in self.blockers:b.destroy_actor()
  self.victims=[];self.blockers=[];self.director.set_editor_property('ActiveEnemies',[])
 def layout(self,positions):
  self.clear()
  return [self.spawn(kind,x,y) for kind,x,y in positions]
 def ready_boxes(self):
  for e in self.victims:e.call_method('UpdateLyraHitBoxes')
 def hp(self,e):return e.get_editor_property('Health')
 def fire(self,target,damage=10,region='TorsoHit'):
  component=target.get_editor_property(region)
  self.weapon.call_method('ResolveProjectileHit',(target,component,component.get_world_location(),damage))
 def shield(self,tank):
  tank.call_method('TacticalDeployShield');shield=tank.get_editor_property('ShieldActor')
  assert unreal.SystemLibrary.is_valid(shield),'Tank shield missing'
  return shield
 def shield_fire(self,shield,damage=100):
  panel=shield.get_editor_property('Panel')
  self.weapon.call_method('ResolveProjectileHit',(shield,panel,panel.get_world_location(),damage))
 def close(self,a,b):return abs(a-b)<.01
 def cases(self):
  self.player.set_editor_property('BounceLevel',0);self.player.set_editor_property('PierceLevel',0)
  for level,falloff in [(1,.5),(2,.55),(3,.6)]:
   enemies=self.layout([(0,i*150,0) for i in range(5)]);self.player.set_editor_property('BounceLevel',level)
   yield .2;self.ready_boxes();before=list(map(self.hp,enemies));self.fire(enemies[0])
   losses=[a-self.hp(e) for a,e in zip(before,enemies)];expected=[10*falloff**i if i<=level else 0 for i in range(5)]
   self.check(f'ricochet level {level} obeys hop limit and per-hop decay',all(self.close(a,b) for a,b in zip(losses,expected)),dict(losses=losses,expected=expected))
   visited=list(self.weapon.get_editor_property('ChainVisitedEnemies'))
   self.check(f'ricochet level {level} visits each enemy once',len(visited)==len(set(visited))==level+1,len(visited))
  enemies=self.layout([(0,0,0),(0,200,0)]);self.player.set_editor_property('BounceLevel',1)
  yield .2;self.ready_boxes();before=list(map(self.hp,enemies));head=enemies[0].get_editor_property('HeadMultiplier');self.fire(enemies[0],10,'HeadHit')
  self.check('initial head multiplier is not inherited by the next hit',self.close(before[0]-self.hp(enemies[0]),10*head) and self.close(before[1]-self.hp(enemies[1]),5),[before[0]-self.hp(enemies[0]),before[1]-self.hp(enemies[1]),head])
  enemies=self.layout([(0,0,0),(0,700,0)])
  yield .2;self.ready_boxes();self.fire(enemies[0]);self.check('target beyond six meters is untouched',self.hp(enemies[1])==100,self.hp(enemies[1]))
  enemies=self.layout([(0,0,0),(0,150,0),(0,0,220)])
  library=unreal.get_default_object(unreal.GameplayStatics.static_class())
  transform=unreal.Transform(location=unreal.Vector(75,0,5000))
  blocker=library.call_method('BeginDeferredActorSpawnFromClass',(self.world,unreal.StaticMeshActor.static_class(),transform,unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
  library.call_method('FinishSpawningActor',(blocker,transform,unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
  blocker.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
  blocker.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube.Cube'))
  blocker.set_actor_scale3d(unreal.Vector(.2,1,4));blocker.static_mesh_component.set_collision_profile_name('BlockAll')
  blocker.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
  blocker.set_actor_enable_collision(True);self.blockers.append(blocker)
  yield .2;self.ready_boxes()
  points=[e.get_editor_property('TorsoHit').get_world_location() for e in enemies]
  blocker.set_actor_location((points[0]+points[1])*.5,False,False);self.fire(enemies[0])
  self.check('wall blocks nearer target and next reachable target is selected',self.hp(enemies[1])==100 and self.close(self.hp(enemies[2]),95),dict(health=[self.hp(e) for e in enemies],points=list(map(str,points)),blocker=str(blocker.get_actor_bounds(False))))
  enemies=self.layout([(0,0,0),(0,150,0)]);self.player.set_editor_property('BounceLevel',3)
  yield .2;self.ready_boxes();self.fire(enemies[0]);self.check('two targets do not bounce back and forth',self.close(self.hp(enemies[0]),90) and self.close(self.hp(enemies[1]),94),list(map(self.hp,enemies)))
  for level,fraction in [(0,0),(1,.25),(2,.4),(3,.55)]:
   tank,nearby=self.layout([(2,0,0),(0,200,0)]);shield=self.shield(tank);self.player.set_editor_property('PierceLevel',level)
   yield .2;self.ready_boxes();before=self.hp(tank);self.shield_fire(shield)
   shield_loss=150-shield.get_editor_property('ShieldHealth');body_loss=before-self.hp(tank)
   self.check(f'pierce level {level} conserves one damage budget',self.close(shield_loss,100*(1-fraction)) and self.close(body_loss,100*fraction) and self.close(shield_loss+body_loss,100),[shield_loss,body_loss])
   self.check(f'shield-first level {level} does not start a ricochet',self.hp(nearby)==100,self.hp(nearby))
  tank=self.layout([(2,0,0)])[0];shield=self.shield(tank);shield.set_editor_property('ShieldHealth',20.0);self.player.set_editor_property('PierceLevel',2)
  yield .2;self.ready_boxes();before=self.hp(tank);self.shield_fire(shield)
  self.check('shield overflow reaches body without adding a second budget',shield.get_editor_property('Broken') and shield.get_editor_property('ShieldHealth')==0 and self.close(before-self.hp(tank),80),[shield.get_editor_property('ShieldHealth'),before-self.hp(tank)])
  first,tank=self.layout([(0,0,0),(2,250,0)]);shield=self.shield(tank)
  self.player.set_editor_property('BounceLevel',1);self.player.set_editor_property('PierceLevel',2)
  yield .2;self.ready_boxes()
  start=first.get_editor_property('TorsoHit').get_world_location();end=tank.get_editor_property('TorsoHit').get_world_location()
  shield.set_actor_location((start+end)*.5,False,False)
  before=self.hp(tank);self.fire(first,100)
  self.check('secondary ricochet can strike a shield and apply penetration within the same chain',self.weapon.get_editor_property('NextTargetActor')==shield and self.close(shield.get_editor_property('ShieldHealth'),120) and self.close(before-self.hp(tank),20),dict(target=str(self.weapon.get_editor_property('NextTargetActor')),shield_health=shield.get_editor_property('ShieldHealth'),body_loss=before-self.hp(tank)))
  self.check('shield secondary hit does not start a second ricochet chain',len(self.weapon.get_editor_property('ChainVisitedEnemies'))==2,len(self.weapon.get_editor_property('ChainVisitedEnemies')))
  enemies=self.layout([(0,0,0),(0,150,0),(0,300,0),(0,450,0)]);self.player.set_editor_property('BounceLevel',3);self.player.set_editor_property('HealLevel',4)
  yield .2;self.ready_boxes()
  for e in enemies:e.set_editor_property('Health',1.0)
  unreal.GameplayStatics.apply_damage(self.player,100,self.controller,self.player,None)
  before_hp=self.player.get_editor_property('Current HP');before_money=self.wallet.get_editor_property('Balance')
  before_ammo=[w.get_editor_property('Reserve Ammo') for w in [self.weapon,self.rifle]]
  self.fire(enemies[0],100)
  after_ammo=[w.get_editor_property('Reserve Ammo') for w in [self.weapon,self.rifle]]
  self.check('one finite chain can kill four unique enemies',all(e.get_editor_property('Dead') for e in enemies),[e.get_editor_property('Dead') for e in enemies])
  self.check('ricochet multikill settles forty reserve for each carried gun',after_ammo==[n+40 for n in before_ammo],[before_ammo,after_ammo])
  self.check('ricochet multikill settles currency and capped healing once per enemy',self.wallet.get_editor_property('Balance')==before_money+120 and self.player.get_editor_property('Current HP')==min(500,before_hp+40),[self.wallet.get_editor_property('Balance')-before_money,self.player.get_editor_property('Current HP')-before_hp])
  self.fire(enemies[0],100)
  self.check('repeat hit on a dead initial target cannot continue or reward',after_ammo==[w.get_editor_property('Reserve Ammo') for w in [self.weapon,self.rifle]] and self.wallet.get_editor_property('Balance')==before_money+120)
  self.clear()
  self.finish('Frozen real enemy actors, actual visibility blockers and source damage/death callbacks above the team map. Direct damage-chain entry and explicit health/upgrade setup; not normal-input playthrough.')
 def step(self):
  if self.phase==0:
   self.director.set_editor_property('RunId',321);self.director.set_editor_property('RewardRunId',321);self.director.set_editor_property('AlphaWallet',self.wallet);self.director.set_editor_property('WaveIndex',1)
   for path in ['BP_SKM_Pistol','BP_KA47_X']:
    weapon_class=unreal.load_class(None,f'/Game/_Project/Props/Weapons/{path}.{path}_C');self.player.call_method('GrantComponentWeapon',(weapon_class,))
    if path=='BP_SKM_Pistol':self.weapon=self.player.get_editor_property('Active Weapon Component')
    else:self.rifle=self.player.get_editor_property('Active Weapon Component')
   self.actions=self.cases();self.phase=1
  try:self.due=unreal.GameplayStatics.get_time_seconds(self.world)+next(self.actions)
  except StopIteration:pass
damage_chain_check=DamageChainCheck()

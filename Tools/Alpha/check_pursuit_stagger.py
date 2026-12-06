"""Formal-map pursuit, hit-stagger, Tank speed and Sniper high-point regression.

Test-only health/positions and damage are never saved. This is a movement
fixture, not normal-economy combat or a human play-feel acceptance record.
"""
import json,time,traceback
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/pursuit-stagger-checks.json'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class PursuitStaggerCheck:
 def __init__(self):
  self.started=time.monotonic();self.due=1;self.actions=None;self.results=[];self.samples=[]
  OUT.unlink(missing_ok=True);self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
  assert self.levels.load_level('/Game/FirstPerson/Lvl_AlphaPrototype')
  u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def now(self):return u.GameplayStatics.get_time_seconds(self.world)
 def point(self,x,y):
  p=u.NavigationSystemV1.project_point_to_navigation(self.world,u.Vector(x,y,210),get(self.director,'StandardNav'),None,u.Vector(100,100,400))
  assert p is not None,(x,y)
  return p+u.Vector(0,0,self.player.capsule_component.get_scaled_capsule_half_height()+3)
 def move_player(self,x,y):
  self.player.character_movement.stop_movement_immediately();self.player.set_actor_location(self.point(x,y),False,True)
 def spawn(self,kind,where):
  enemy=self.director.call_method('SpawnKind',(kind,where));assert enemy,where
  return enemy
 def remove(self,enemy):
  enemy.call_method('StopEnemy');enemy.destroy_actor();put(self.director,'ActiveEnemies',[])
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield 1
  for e in list(get(self.director,'ActiveEnemies')):e.call_method('StopEnemy');e.destroy_actor()
  put(self.director,'ActiveEnemies',[]);put(self.director,'Phase',2)
  for level in range(1,7):self.player.call_method('ApplyAlphaUpgrade',(1,level))
  for kind in [0,1]:
   self.move_player(1200,1200);e=self.spawn(kind,self.point(-1200,-1200));start=e.get_actor_location();yield 1
   self.check(f'role {kind} pursues without selecting cover',e.get_actor_location().distance(start)>30 and not get(e,'AlphaSeekingHighPoint') and get(e,'ChosenCover') is None and get(e,'AlphaPursuitPolicy'))
   u.GameplayStatics.set_global_time_dilation(self.world,.25)
   u.GameplayStatics.apply_damage(e,1,self.pc,self.player,None);location=e.get_actor_location();deadline=get(e,'AlphaStaggerUntil')
   self.check(f'role {kind} applies exactly a quarter-second stun immediately',get(e,'AlphaStaggered') and e.character_movement.movement_mode==u.MovementMode.MOVE_NONE and abs(deadline-self.now()-.25)<.01,dict(stagger=get(e,'AlphaStaggered'),mode=str(e.character_movement.movement_mode),remaining=deadline-self.now()))
   yield .12
   self.check(f'role {kind} hit cancels attack and freezes movement',get(e,'AlphaStaggered') and get(e,'AttackState')==0 and e.character_movement.movement_mode==u.MovementMode.MOVE_NONE and e.get_actor_location().distance(location)<1,dict(stagger=get(e,'AlphaStaggered'),state=get(e,'AttackState'),mode=str(e.character_movement.movement_mode),moved=e.get_actor_location().distance(location),remaining=deadline-self.now()))
   u.GameplayStatics.apply_damage(e,1,self.pc,self.player,None);yield .18
   self.check(f'role {kind} repeated hits refresh stun from latest hit',get(e,'AlphaStaggerUntil')>deadline and get(e,'AlphaStaggered') and e.get_actor_location().distance(location)<1)
   u.GameplayStatics.set_global_time_dilation(self.world,1.)
   yield .65
   self.check(f'role {kind} resumes real pursuit after hits stop',not get(e,'AlphaStaggered') and e.get_actor_location().distance(location)>15,dict(distance=e.get_actor_location().distance(location),state=get(e,'DebugState')))
   u.GameplayStatics.apply_damage(e,999999,self.pc,self.player,None);yield .4
   self.check(f'role {kind} dead enemy never resumes after stagger deadline',not u.SystemLibrary.is_valid(e) or get(e,'Dead'))
   if u.SystemLibrary.is_valid(e):self.remove(e)
  self.move_player(1200,1200);tank=self.spawn(2,self.point(-1200,-1200));yield .3
  speed=get(tank,'BaseSpeed')*.9
  self.check('Tank has ten-percent slower base and shield speed',abs(get(tank,'MoveSpeed')-speed)<.01 and abs(get(tank,'ShieldSpeed')-126)<.01,[get(tank,'MoveSpeed'),get(tank,'ShieldSpeed')])
  start=tank.get_actor_location();u.GameplayStatics.apply_damage(tank,1,self.pc,self.player,None);yield .35
  self.check('Tank damage never triggers hit stagger or stops pursuit',not get(tank,'AlphaStaggered') and tank.get_actor_location().distance(start)>10)
  self.director.call_method('ApplyAlphaEnemyScaling',(tank,));self.director.call_method('ApplyAlphaEnemyScaling',(tank,))
  self.check('Tank speed reduction is idempotent on recalculation',abs(get(tank,'MoveSpeed')-speed)<.01 and abs(get(tank,'ShieldSpeed')-126)<.01)
  self.remove(tank)
  self.move_player(1200,1200);sniper=self.spawn(3,self.point(-1200,-1200))
  self.check('Sniper selects a reachable high point on spawn',get(sniper,'AlphaSeekingHighPoint') and u.SystemLibrary.is_valid(get(sniper,'AlphaSniperHighPoint')),str(get(sniper,'AlphaHighPointPosition')))
  result=sniper.call_method('TacticalPath',(get(sniper,'AlphaHighPointPosition'),))
  self.check('Sniper high point uses a complete navigation path',bool(result[0]),str(result))
  start=sniper.get_actor_location();yield .65
  self.check('Sniper begins ascent unless a valid attack interrupts',sniper.get_actor_location().distance(start)>15 or get(sniper,'AttackState')>0,dict(moved=sniper.get_actor_location().distance(start),state=get(sniper,'DebugState')))
  # Isolate LOS and ascent interruption above the map; keep the source attack graph.
  sniper.get_controller().brain_component.stop_logic('Controlled sniper ascent attack check');sniper.set_actor_tick_enabled(False)
  sniper.character_movement.disable_movement();sniper.set_actor_location(u.Vector(0,0,5000),False,True)
  self.player.character_movement.disable_movement();self.player.set_actor_location(u.Vector(800,0,5000),False,True)
  sniper.call_method('CancelAttack');put(sniper,'AlphaSeekingHighPoint',True);sniper.call_method('RefreshAlphaPursuit')
  self.check('visible target permits a shot while high-point travel is pending',get(sniper,'CanAttackNow') and not get(sniper,'TacticalMoving'))
  sniper.call_method('TryAttack')
  self.check('valid sniper attack stops movement during ascent',get(sniper,'AttackState')==2 and sniper.character_movement.movement_mode==u.MovementMode.MOVE_NONE)
  put(sniper,'StateEndsAt',-1.);sniper.call_method('TacticalUpdateAttack')
  self.check('sniper retains the warned locked phase',get(sniper,'AttackState')==3)
  direction=get(sniper,'ShotDirection');u.GameplayStatics.apply_damage(sniper,1,self.pc,self.player,None)
  self.check('sniper hit does not add melee stagger or cancel its locked ray',get(sniper,'AttackState')==3 and not get(sniper,'AlphaStaggered') and get(sniper,'ShotDirection')==direction)
  self.remove(sniper);self.player.character_movement.set_movement_mode(u.MovementMode.MOVE_WALKING)
  # Exercise actual mixed movement with no cover choices for any role.
  self.move_player(0,0);put(self.director,'WaveIndex',7);put(self.director,'Phase',2);self.director.call_method('StartNextWave');yield 1.5
  enemies=list(get(self.director,'ActiveEnemies'));self.check('new policy runs in a real mixed forty-enemy batch',len(enemies)==40,len(enemies))
  positions={e.get_name():e.get_actor_location() for e in enemies};distances={e.get_name():0. for e in enemies}
  for sample in range(16):
   if sample%4==0:self.move_player(*[(1200,1200),(-1200,1200),(-1200,-1200),(1200,-1200)][sample//4])
   yield .5
   for e in enemies:
    name=e.get_name();position=e.get_actor_location();distances[name]+=position.distance(positions[name]);positions[name]=position
    self.samples.append(dict(time=round(self.now(),2),enemy=name,kind=get(e,'Kind'),state=get(e,'DebugState'),attack=get(e,'AttackState'),seeking_high=get(e,'AlphaSeekingHighPoint'),stagger=get(e,'AlphaStaggered')))
  for e in enemies:
   self.check(e.get_name()+' stays on pursuit/ascent with no cover state',get(e,'ChosenCover') is None and get(e,'AlphaMovementMode')==0 and (get(e,'Kind')==3 or not get(e,'AlphaSeekingHighPoint')) and distances[e.get_name()]>100,dict(distance=round(distances[e.get_name()],1),kind=get(e,'Kind'),state=get(e,'DebugState')))
  self.finish(True)
 def finish(self,passed,error=None):
  u.GameplayStatics.set_global_time_dilation(self.world,1.)
  OUT.write_text(json.dumps(dict(passed=passed,fixture='Formal map, explicit positions/health upgrades and test damage; actual pursuit, stagger, sniper attack graph and forty-enemy navigation. Not normal economy or human play-feel acceptance.',results=self.results,samples=self.samples,error=error),indent=2))
  self.levels.editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>110:raise TimeoutError('Enemy pursuit fixture exceeded 110 seconds')
   world=u.EditorLevelLibrary.get_game_world()
   if not world or u.GameplayStatics.get_time_seconds(world)<self.due:return
   if self.actions is None:
    self.world=world;self.player=u.GameplayStatics.get_player_pawn(world,0);self.pc=u.GameplayStatics.get_player_controller(world,0)
    self.director=u.GameplayStatics.get_actor_of_class(world,u.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'));self.actions=self.cases()
   try:self.due=u.GameplayStatics.get_time_seconds(world)+next(self.actions)
   except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
pursuit_stagger_check=PursuitStaggerCheck()

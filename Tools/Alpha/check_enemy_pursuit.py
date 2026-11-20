"""Formal-map navigation regression with explicit placements and a 40-enemy soak.

Test-only health/positions/stall injection are never saved. This is a movement
fixture, not normal-economy combat or a human play-feel acceptance record.
"""
import json,time,traceback
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/enemy-pursuit-checks.json'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class EnemyPursuitCheck:
 def __init__(self):
  self.started=time.monotonic();self.due=1;self.actions=None;self.results=[];self.samples=[]
  OUT.unlink(missing_ok=True);self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
  assert self.levels.load_level('/Game/FirstPerson/Lvl_AlphaPrototype')
  self.levels.editor_request_begin_play();self.handle=u.register_slate_post_tick_callback(self.tick)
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
  self.move_player(1200,1200);yield .2
  e=self.spawn(0,self.point(900,1200));yield .2
  self.check('formal Alpha spawn opts into continuous movement',get(e,'AlphaContinuousMovement') and u.SystemLibrary.is_valid(get(e,'GoalActor')))
  # Reproduce the old actor-goal tolerance gap in the same formal map.
  put(e,'AlphaContinuousMovement',False);e.call_method('CancelAttack')
  ai=e.get_controller();ai.brain_component.stop_logic('Controlled source arrival tolerance reproduction');ai.stop_movement();e.character_movement.stop_movement_immediately()
  radii=e.capsule_component.get_scaled_capsule_radius()+self.player.capsule_component.get_scaled_capsule_radius()
  separation=radii+80
  e.set_actor_location(self.player.get_actor_location()+u.Vector(-separation,0,0),False,True)
  e.character_movement.set_movement_mode(u.MovementMode.MOVE_WALKING)
  e.call_method('RefreshIntent');request=ai.move_to_actor(self.player,85,True,True,True,None,False)
  serial=get(e,'AttackSerial');start=e.get_actor_location();yield 1.4
  self.check('reproduces old MoveTo arrival outside melee reach',get(e,'AttackSerial')==serial and e.get_actor_location().distance(start)<20,dict(distance=e.get_actor_location().distance(self.player.get_actor_location()),capsule_radii=radii,melee_reach=get(e,'MeleeReach')))
  ai.brain_component.restart_logic();put(e,'AlphaContinuousMovement',True);put(e,'AlphaNextDecisionAt',self.now()+10);put(e,'AlphaMovementMode',0);e.call_method('RefreshIntent');yield 1.5
  self.check('goal-actor pursuit closes the gap and attacks',get(e,'AttackSerial')>serial,dict(serial=get(e,'AttackSerial'),distance=e.get_actor_location().distance(self.player.get_actor_location())))
  # Moving the target away must release an attack and restore navigation.
  self.move_player(-1200,-1200);yield 2.2
  start=e.get_actor_location();yield 1
  self.check('melee recovery resumes movement toward a relocated player',e.get_actor_location().distance(start)>30 and get(e,'AttackState')==0,str(e.get_actor_location()))
  e.character_movement.disable_movement();yield .4
  self.check('idle live enemy repairs disabled movement',e.character_movement.movement_mode!=u.MovementMode.MOVE_NONE)
  # Inject a physical stall without stopping its brain/tick to exercise recovery.
  e.character_movement.stop_movement_immediately();e.character_movement.max_walk_speed=0
  put(e,'AlphaLastPosition',e.get_actor_location());put(e,'AlphaLastProgressAt',self.now())
  repaths=get(e,'AlphaRepathCount');yield 3.2
  self.check('two-second stall requests a fresh path',get(e,'AlphaRepathCount')>repaths,dict(before=repaths,after=get(e,'AlphaRepathCount'),speed=e.character_movement.max_walk_speed,elapsed=self.now()-get(e,'AlphaLastProgressAt'),state=get(e,'AttackState'),distance=e.get_actor_location().distance(get(e,'AlphaLastPosition'))))
  e.character_movement.max_walk_speed=get(e,'MoveSpeed');start=e.get_actor_location();yield 1.2
  self.check('repath resumes actual movement after obstruction clears',e.get_actor_location().distance(start)>25)
  self.remove(e)
  # Each role must relocate; snipers no longer camp at HomePosition without LOS.
  for kind in range(4):
   self.move_player(1200,1200);e=self.spawn(kind,self.point(-1200,-1200));yield .2
   put(e,'AlphaNextDecisionAt',self.now()+8);put(e,'AlphaMovementMode',0)
   start=e.get_actor_location();yield 2
   self.check(f'role {kind} pursues a remote player instead of holding home',e.get_actor_location().distance(start)>40,dict(distance=e.get_actor_location().distance(start),state=get(e,'DebugState'),attack=get(e,'AttackState')))
   e.call_method('SelectAlphaCover')
   cover=get(e,'ChosenCover')
   if u.SystemLibrary.is_valid(cover):
    result=e.call_method('TacticalPath',(get(e,'MoveGoal'),))
    self.check(f'role {kind} selects reachable cover on its own navigation',bool(result[0]),str(result))
    put(e,'AlphaMovementMode',1);put(e,'AlphaNextDecisionAt',self.now()+8);e.call_method('RefreshIntent');yield .5
   decisions=get(e,'AlphaDecisionCount');put(e,'AlphaMovementMode',1);put(e,'MoveGoal',e.get_actor_location());e.call_method('RefreshIntent')
   self.check(f'role {kind} immediately replans on cover arrival',get(e,'AlphaDecisionCount')>decisions)
   e.call_method('StopEnemy');start=e.get_actor_location();yield .6
   self.check(f'role {kind} stopped enemy cannot be revived by watchdog',get(e,'Stopped') and e.character_movement.movement_mode==u.MovementMode.MOVE_NONE and e.get_actor_location().distance(start)<1)
   self.remove(e)
  # Spawn the real stage-8 forty-enemy batch with both navigation agent sizes.
  self.move_player(0,0);put(self.director,'WaveIndex',7);put(self.director,'Phase',2)
  self.director.call_method('StartNextWave');yield 1.5
  enemies=list(get(self.director,'ActiveEnemies'))
  self.check('real mixed batch contains forty active enemies',len(enemies)==40,len(enemies))
  history={e.get_name():dict(position=e.get_actor_location(),idle=0,max_idle=0,distance=0,decisions=get(e,'AlphaDecisionCount'),modes=set()) for e in enemies}
  for sample in range(32):
   if sample%8==0:self.move_player(*[(1200,1200),(-1200,1200),(-1200,-1200),(1200,-1200)][sample//8])
   yield .5
   for e in enemies:
    h=history[e.get_name()];position=e.get_actor_location();moved=position.distance(h['position']);h['distance']+=moved;h['position']=position
    h['modes'].add(get(e,'AlphaMovementMode'))
    h['idle']=h['idle']+.5 if get(e,'AttackState')==0 and moved<5 else 0;h['max_idle']=max(h['max_idle'],h['idle'])
    self.samples.append(dict(time=round(self.now(),2),enemy=e.get_name(),kind=get(e,'Kind'),mode=get(e,'AlphaMovementMode'),attack=get(e,'AttackState'),movement=str(e.character_movement.movement_mode),moved=round(moved,2),repaths=get(e,'AlphaRepathCount')))
  for e in enemies:
   h=history[e.get_name()]
   self.check(e.get_name()+' keeps a valid moving policy with bounded idle',h['modes']<={0,1} and h['distance']>100 and h['max_idle']<4,dict(kind=get(e,'Kind'),distance=round(h['distance'],1),max_idle=h['max_idle'],modes=sorted(h['modes']),repaths=get(e,'AlphaRepathCount')))
  self.check('mixed batch samples both randomized movement intentions',set.union(*(h['modes'] for h in history.values()))=={0,1})
  self.finish(True)
 def finish(self,passed,error=None):
  OUT.write_text(json.dumps(dict(passed=passed,fixture='Formal map with explicit positions/health and one injected navigation stall; actual movement, BT and attack timers; not normal economy or human play-feel acceptance.',results=self.results,samples=self.samples,error=error),indent=2))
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
enemy_pursuit_check=EnemyPursuitCheck()

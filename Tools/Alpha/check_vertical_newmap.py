"""NewMap runtime acceptance: real routes, real ledges, inaccessible roof and HUD.
Fixture places actors explicitly; enemy motion remains the production behavior tree.
"""
import unreal as u,json,time,traceback,math
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Vertical'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
def v(p):return [round(p.x,1),round(p.y,1),round(p.z,1)]
class VerticalNewMapCheck:
 def __init__(self):
  self.results=[];self.samples=[];self.actions=None;self.due=1;self.started=time.monotonic();self.report=OUT/'newmap-runtime.json';self.report.unlink(missing_ok=True)
  self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
  assert self.levels.get_current_level().get_outermost().get_name()=='/Game/map/NewMap'
  u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def path(self,a,b):return u.NavigationSystemV1.find_path_to_location_synchronously(self.world,a,b,self.nav)
 def project(self,p,extent=None):return u.NavigationSystemV1.project_point_to_navigation(self.world,p,self.nav,None,extent or u.Vector(150,150,120))
 def player_at(self,feet):
  self.player.character_movement.stop_movement_immediately();self.player.character_movement.disable_movement()
  self.player.set_actor_location(feet+u.Vector(0,0,self.player.capsule_component.get_scaled_capsule_half_height()+3),False,True)
 def spawn(self,kind,feet):
  e=self.director.call_method('SpawnKind',(kind,feet+u.Vector(0,0,95)));assert e
  return e
 def clear(self):
  for e in list(get(self.director,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.director,'ActiveEnemies',[]);put(self.director,'Phase',2);put(self.director,'PendingSpawns',0)
 def sample(self,label,e):
  self.samples.append(dict(case=label,time=round(u.GameplayStatics.get_time_seconds(self.world),2),position=v(e.get_actor_location()),goal=v(get(e,'VerticalGoal')),mode=get(e,'VerticalMode'),state=get(e,'DebugState'),climbing=get(e,'VerticalClimbing'),climbs=get(e,'VerticalClimbCount'),threats=get(e,'VerticalThreatCount')))
 def screenshot(self,label):u.SystemLibrary.execute_console_command(self.world,f'HighResShot 1 filename={OUT/(label+".png")}',self.pc)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield 1
  self.clear()
  for level in range(1,7):self.player.call_method('ApplyAlphaUpgrade',(1,level))
  self.nav=get(self.director,'StandardNav');self.hud=self.pc.get_hud()
  self.check('NewMap uses the awareness HUD',self.hud.get_class().get_name()=='BP_TacticalAwarenessHUD_C',self.hud.get_class().get_name())
  self.check('Center ring diameter is three times the original',abs(get(self.hud,'RingRadius')/get(self.hud,'UIScale')-336)<.01,[get(self.hud,'RingRadius'),get(self.hud,'UIScale')])
  self.check('NewMap overview is enabled on the actual NewMap',get(self.hud,'MapSupported'))
  # Find a genuine connected stair route from authored map geometry.
  routes=[]
  for a in u.GameplayStatics.get_all_actors_of_class(self.world,u.StaticMeshActor):
   mesh=a.static_mesh_component.static_mesh
   if not mesh or 'Stair' not in mesh.get_name():continue
   o,e=a.get_actor_bounds(False);base=a.get_actor_location()
   low=self.project(base+u.Vector(0,0,25),u.Vector(350,350,160))
   if low is None:continue
   for dx in [-.6,0,.6]:
    for dy in [-.6,0,.6]:
     high=self.project(o+u.Vector(dx*e.x,dy*e.y,0),u.Vector(150,150,600))
     if high is None or abs(high.z-low.z)<160:continue
     bottom,top=(low,high) if low.z<high.z else (high,low)
     path=self.path(bottom,top)
     if path and path.is_valid() and not path.is_partial() and 450<path.get_path_length()<2500:routes.append((path.get_path_length(),bottom,top))
  self.check('NewMap has a connected elevated stair route',bool(routes),len(routes))
  _,low,high=min(routes,key=lambda r:r[0]);self.player_at(high);enemy=self.spawn(0,low);initial=enemy.get_actor_location()
  for i in range(20):
   yield .5;self.sample('stairs',enemy)
   if enemy.get_actor_location().z>initial.z+130:break
  self.check('Enemy actually ascends the existing stair route',enemy.get_actor_location().z>initial.z+130,dict(start=v(initial),end=v(enemy.get_actor_location()),target=v(high),state=get(enemy,'DebugState')))
  self.check('Reachable stairs do not use unreachable fallback',get(enemy,'VerticalMode')==0,get(enemy,'VerticalMode'))
  self.screenshot('newmap-stairs');self.clear();yield .3

  # Taxi roof is a real low obstacle with a geometry-tested climb approach.
  data=json.loads((OUT/'newmap-climb-links.json').read_text())['links']
  taxi=next(x for x in data if x['surface']=='AS_Vehicle_Taxi_A_001' and x['start'][1]>5000)
  start=u.Vector(*taxi['start']);end=u.Vector(*taxi['end']);direction=end-start;direction.z=0;direction=direction/max(direction.length(),.001)
  target=end+direction*125;target.z=end.z
  self.player_at(target);approach=self.project(start-direction*260,u.Vector(180,180,100));assert approach
  enemy=self.spawn(0,approach);initial=enemy.get_actor_location()
  for i in range(28):
   yield .4;self.sample('taxi-climb',enemy)
   if get(enemy,'VerticalClimbCount')>0:break
  self.check('Enemy completes a collision-checked taxi-roof mantle',get(enemy,'VerticalClimbCount')>0,dict(start=v(initial),end=v(enemy.get_actor_location()),state=get(enemy,'DebugState'),mode=get(enemy,'VerticalMode')))
  self.check('Mantle finishes near the actual ledge height',abs(enemy.get_actor_location().z-(end.z+enemy.capsule_component.get_scaled_capsule_half_height()))<45,v(enemy.get_actor_location()))
  hp=get(self.player,'Current HP');yield 2.5
  self.check('Enemy on the taxi roof resumes genuine melee',get(self.player,'Current HP')<hp,dict(before=hp,after=get(self.player,'Current HP'),position=v(enemy.get_actor_location()),attack=get(enemy,'AttackState')))
  self.screenshot('newmap-climb');self.clear();yield .3
  # Interrupt a real second climb; a hit must not be undone by traversal cleanup.
  enemy=self.spawn(0,approach)
  for i in range(100):
   yield .04
   if get(enemy,'VerticalClimbing'):break
  self.check('Second enemy starts a real mantle before interruption',get(enemy,'VerticalClimbing'))
  u.GameplayStatics.apply_damage(enemy,1,self.pc,self.player,None);position=enemy.get_actor_location();yield .12
  self.check('Hit stagger cancels a mantle without restoring movement early',not get(enemy,'VerticalClimbing') and get(enemy,'AlphaStaggered') and enemy.character_movement.movement_mode==u.MovementMode.MOVE_NONE and enemy.get_actor_location().distance(position)<1,dict(stagger=get(enemy,'AlphaStaggered'),movement=str(enemy.character_movement.movement_mode),moved=enemy.get_actor_location().distance(position)))
  yield .5
  self.check('Interrupted enemy returns to walking after stagger expires',not get(enemy,'AlphaStaggered') and enemy.character_movement.movement_mode!=u.MovementMode.MOVE_FLYING)
  self.clear();yield .3
  enemy=self.spawn(0,approach)
  for i in range(100):
   yield .04
   if get(enemy,'VerticalClimbing'):break
  self.check('Third enemy starts a real mantle before death',get(enemy,'VerticalClimbing'))
  u.GameplayStatics.apply_damage(enemy,999999,self.pc,self.player,None);yield 1.3
  self.check('Death during a mantle never revives the enemy',not u.SystemLibrary.is_valid(enemy) or get(enemy,'Dead') and not get(enemy,'VerticalClimbing'))
  self.clear();yield .3

  # Real building roof: beyond mantle height, no connected path from the street.
  roof=u.Vector(-4180,2820,1650)
  hit=u.SystemLibrary.line_trace_single(self.world,u.Vector(roof.x,roof.y,2500),u.Vector(roof.x,roof.y,400),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE)
  if hit:roof=u.get_default_object(u.GameplayStatics.static_class()).call_method('BreakHitResult',(hit,))[5]
  self.player_at(roof);street=self.project(u.Vector(-4180,2820,30),u.Vector(500,500,150));assert street
  enemies=[]
  for dx,dy in [(350,0),(-350,0),(0,350)]:
   point=self.project(street+u.Vector(dx,dy,0),u.Vector(250,250,150))
   if point is not None:enemies.append(self.spawn(0,point))
  self.check('Unreachable-roof fixture has multiple actual enemies',len(enemies)>=2,len(enemies))
  hp=get(self.player,'Current HP')
  for i in range(30):
   yield .4
   for e in enemies:self.sample('roof-surround',e)
   if all(get(e,'VerticalThreatCount')>=2 for e in enemies):break
  self.check('Unreachable enemies gather and repeatedly attempt attacks',all(get(e,'VerticalThreatCount')>=2 for e in enemies),[dict(pos=v(e.get_actor_location()),goal=v(get(e,'VerticalGoal')),mode=get(e,'VerticalMode'),swings=get(e,'VerticalThreatCount')) for e in enemies])
  self.check('Attack presentation does not damage through floors',abs(get(self.player,'Current HP')-hp)<.01,[hp,get(self.player,'Current HP')])
  self.check('HUD markers include every living registered enemy',get(self.hud,'MarkerCount')==len(enemies),[get(self.hud,'MarkerCount'),len(enemies)])
  self.check('Nearest distance includes floor height separation',get(self.hud,'NearestEnemyMeters')>3,get(self.hud,'NearestEnemyMeters'))
  self.pc.set_control_rotation(u.Rotator(pitch=-35,yaw=0,roll=0));yield .3;self.screenshot('newmap-radar-north');yield .2
  self.pc.set_control_rotation(u.Rotator(pitch=-35,yaw=90,roll=0));yield .3;self.screenshot('newmap-radar-east');yield .2
  # Returning to the street must restore pursuit and genuine melee.
  self.player_at(street+u.Vector(0,250,0));positions=[e.get_actor_location() for e in enemies]
  yield 2.5
  self.check('Landing restores reachable pursuit or real melee',all(get(e,'VerticalMode')==0 or e.get_actor_location().distance(p)>30 for e,p in zip(enemies,positions)),[get(e,'VerticalMode') for e in enemies])
  dead=enemies[0];u.GameplayStatics.apply_damage(dead,999999,self.pc,self.player,None);yield .4
  self.check('Dead enemy is removed from the radar',get(self.hud,'MarkerCount')==len(enemies)-1,get(self.hud,'MarkerCount'))
  self.finish(True)
 def finish(self,ok,error=None):
  self.report.write_text(json.dumps(dict(passed=ok,fixture='NewMap real geometry and production enemies with explicit test positions/health; not a normal-economy playthrough.',results=self.results,samples=self.samples,error=error),indent=2))
  self.levels.editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>150:raise TimeoutError('NewMap acceptance fixture timed out')
   world=u.EditorLevelLibrary.get_game_world()
   if not world or u.GameplayStatics.get_time_seconds(world)<self.due:return
   if self.actions is None:
    self.world=world;self.player=u.GameplayStatics.get_player_pawn(world,0);self.pc=u.GameplayStatics.get_player_controller(world,0)
    self.director=u.GameplayStatics.get_actor_of_class(world,u.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'));self.actions=self.cases()
   try:self.due=u.GameplayStatics.get_time_seconds(world)+next(self.actions)
   except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
vertical_check=VerticalNewMapCheck()

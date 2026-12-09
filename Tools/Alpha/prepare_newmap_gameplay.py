"""Place the existing Alpha gameplay actors in Yousif's final map (/Game/map/NewMap).

Mirrors prepare_team_alpha_map.py + bake_team_navigation.py for the new level:
World Settings game mode, one BP_AlphaWaveDirector bound to the baked Standard
and Tank navmeshes, BP_EnemySpawnPoint anchors and BP_TacticalCoverPoint goals.
No new classes or graphs. Map geometry and lights are untouched.

Anchors are sampled from the whole Tank navmesh (the stricter agent, so both sizes
fit) at street level (rooftop islands excluded), kept away from the PlayerStart and
spread by farthest-point selection. Raised walkable samples become sniper high points.
If navigation queries fail (stale or still-building tiles) navigation is rebuilt
once, as in bake_team_navigation.py. Re-running replaces only NewMap_ actors.

Run in an open editor (Output Log, Cmd): py "<project>/Tools/Alpha/prepare_newmap_gameplay.py"
or through the Tools/GroupB/editor_session.py queue. Result: Saved/Alpha/newmap-gameplay.json
"""
import json,math,random,time
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();MAP='/Game/map/NewMap'
OUT=ROOT/'Saved/Alpha/newmap-gameplay.json';OUT.parent.mkdir(parents=True,exist_ok=True);OUT.unlink(missing_ok=True)
SPAWN_COUNT=40;HIGH_COVERS=4;LOW_COVERS=4
MIN_PLAYER_DISTANCE=1500  # cm; the director also rejects candidates within 10 m of the live player
SPAWN_Z_OFFSET=20         # cm above the nav surface, as in the Alpha map
SAMPLES=4000
MAX_SPAWN_HEIGHT=300      # cm above the lowest nav surface; excludes rooftop islands
MAX_COVER_HEIGHT=700      # cm; sniper high points below rooftop level
editor=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def vec(v):return [round(v.x,1),round(v.y,1),round(v.z,1)]
def spread(points,count,seed):
 chosen=[];best=[(p-seed).length() for p in points]
 while len(chosen)<count and points:
  i=max(range(len(points)),key=lambda k:best[k])
  if best[i]<=0:break
  chosen.append(points[i]);best=[min(best[k],(points[k]-points[i]).length()) for k in range(len(points))]
 return chosen
def level_actors(cls):return [a for a in actors.get_all_level_actors() if isinstance(a,cls)]
def navs():
 n=level_actors(unreal.RecastNavMesh)
 return next((x for x in n if abs(x.get_editor_property('agent_radius')-34)<.1),None),next((x for x in n if abs(x.get_editor_property('agent_radius')-44)<.1),None)
def seed(world):
 start=level_actors(unreal.PlayerStart)[0].get_actor_location();_,tank=navs()
 return start,(unreal.NavigationSystemV1.project_point_to_navigation(world,start,tank,None,unreal.Vector(200,200,500)) if tank else None)
def place(world):
 for a in list(actors.get_all_level_actors()):
  if a.get_actor_label().startswith('NewMap_'):actors.destroy_actor(a)
 standard,tank=navs();start,seed_point=seed(world)
 bounds=level_actors(unreal.NavMeshBoundsVolume);assert bounds,'NewMap needs a NavMeshBoundsVolume.'
 origin,extent=bounds[0].get_actor_bounds(False);radius=math.hypot(extent.x,extent.y)*1.2
 random.seed(415);samples=[]
 for _ in range(SAMPLES):
  p=unreal.NavigationSystemV1.get_random_location_in_navigable_radius(world,origin,radius,tank)
  if p is not None and (p-start).length()>=MIN_PLAYER_DISTANCE:samples.append(p)
 assert len(samples)>=SPAWN_COUNT*4,f'Only {len(samples)} navigable samples; check navmesh coverage.'
 ground=min(s.z for s in samples)
 street=[p for p in samples if p.z-ground<=MAX_SPAWN_HEIGHT]
 spawns=spread(street,SPAWN_COUNT,seed_point)
 raised=[p for p in samples if 150<p.z-ground<=MAX_COVER_HEIGHT]
 highs=spread(raised,HIGH_COVERS,seed_point)
 lows=spread([p for p in street if p.z-ground<=150],LOW_COVERS,seed_point)
 director=actors.spawn_actor_from_class(unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'),start+unreal.Vector(0,0,-100))
 director.set_actor_label('NewMap_StageDirector')
 director.set_editor_property('AutoStart',False);director.set_editor_property('UseVariantSizes',True)
 director.set_editor_property('StandardNav',standard);director.set_editor_property('TankNav',tank)
 anchor_class=unreal.load_class(None,'/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C');placed=[]
 for i,p in enumerate(spawns):
  a=actors.spawn_actor_from_class(anchor_class,p+unreal.Vector(0,0,SPAWN_Z_OFFSET));a.set_actor_label(f'NewMap_Spawn_{i+1:02}');placed.append(vec(a.get_actor_location()))
 cover_class=unreal.load_class(None,'/Game/GroupB/AI/BP_TacticalCoverPoint.BP_TacticalCoverPoint_C');covers=[]
 for i,(p,high) in enumerate([(p,True) for p in highs]+[(p,False) for p in lows]):
  a=actors.spawn_actor_from_class(cover_class,p+unreal.Vector(0,0,SPAWN_Z_OFFSET));a.set_actor_label(f'NewMap_Cover_{i+1:02}');a.set_editor_property('HighPoint',high);covers.append(dict(location=vec(a.get_actor_location()),high=high))
 world.get_world_settings().set_editor_property('default_game_mode',unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode.BP_AlphaGameMode_C'))
 assert level.save_current_level(),'Saving NewMap failed (read-only file or LFS lock?).'
 return dict(map=MAP,player_start=vec(start),reachable_samples=len(samples),nav_ground_z=round(ground,1),spawn_points=placed,cover_points=covers,game_mode='BP_AlphaGameMode')
world=editor.get_editor_world()
assert unreal.EditorLevelLibrary.get_game_world() is None,'Stop PIE before authoring a level.'
assert world.get_outermost().get_name()==MAP,f'Open {MAP} first (current: {world.get_outermost().get_name()}).'
assert level_actors(unreal.PlayerStart),'NewMap needs a PlayerStart.'
assert all(navs()),'Need Standard (34) and Tank (44) RecastNavMesh actors; build navigation once.'
started=time.monotonic();rebuilt_at=None
def finish(result):
 OUT.write_text(json.dumps(result,indent=2));unreal.unregister_slate_post_tick_callback(newmap_handle)
def tick(dt):
 global rebuilt_at
 try:
  if time.monotonic()-started>600:raise TimeoutError('Navigation not queryable after 10 minutes')
  if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
  if rebuilt_at is not None and time.monotonic()-rebuilt_at<2:return
  if seed(world)[1] is None:
   if rebuilt_at is not None:raise RuntimeError('PlayerStart is not on the rebuilt Tank navmesh.')
   unreal.SystemLibrary.execute_console_command(world,'RebuildNavigation');rebuilt_at=time.monotonic();return
  finish(place(world))
 except Exception:
  import traceback;finish(dict(error=traceback.format_exc()))
newmap_handle=unreal.register_slate_post_tick_callback(tick)

"""Move legacy gated spawn candidates off isolated nav islands to nearby connected ground."""
from common import *
import math
es=u.get_editor_subsystem(u.EditorActorSubsystem);les=u.get_editor_subsystem(u.LevelEditorSubsystem);w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert not u.EditorLevelLibrary.get_game_world();assert w.get_name()=='NewMap'
actors=list(es.get_all_level_actors());navs=sorted([a for a in actors if isinstance(a,u.RecastNavMesh)],key=lambda n:n.get_editor_property('agent_radius'));start=next(a for a in actors if isinstance(a,u.PlayerStart)).get_actor_location()
origins=[u.NavigationSystemV1.project_point_to_navigation(w,start,n,None,u.Vector(200,200,400)) for n in navs]
def connected(v):
 for n,s in zip(navs,origins):
  p=u.NavigationSystemV1.project_point_to_navigation(w,v,n,None,u.Vector(70,70,350))
  if p is None:return False
  path=u.NavigationSystemV1.find_path_to_location_synchronously(w,s,p,n)
  if not path or not path.is_valid() or path.is_partial():return False
 return True
points=[a for a in actors if a.get_actor_label().startswith('Campaign_OpenZone_')];occupied=[a.get_actor_location().copy() for a in points if connected(a.get_actor_location())];changes=[]
for a in points:
 before=a.get_actor_location().copy()
 if connected(before):continue
 chosen=None
 for radius in range(100,4100,100):
  candidates=[]
  for step in range(24):
   angle=step*math.tau/24;v=before+u.Vector(math.cos(angle)*radius,math.sin(angle)*radius,0)
   p=u.NavigationSystemV1.project_point_to_navigation(w,v,navs[0],None,u.Vector(70,70,600))
   if p is None or any(p.distance(o)<130 for o in occupied):continue
   if connected(p):candidates.append(p.copy())
  if candidates:chosen=min(candidates,key=lambda p:p.distance(before));break
 assert chosen is not None,a.get_actor_label()
 chosen+=u.Vector(0,0,20);a.set_actor_location(chosen,False,True);occupied.append(chosen.copy());changes.append(dict(name=a.get_actor_label(),before=[before.x,before.y,before.z],after=[chosen.x,chosen.y,chosen.z],distance_cm=before.distance(chosen)))
assert all(connected(a.get_actor_location()) for a in points)
path=ROOT/'Content/map/NewMap.umap';path.chmod(path.stat().st_mode|0o200);assert les.save_current_level()
out=ROOT/'SourceArt/Maps/open_zone_spawn_repairs.json'
if changes or not out.exists():out.write_text(json.dumps(changes,indent=2))
(ROOT/'Saved/Campaign/open-zone-spawn-repairs.json').write_text(json.dumps(dict(passed=True,changes=changes),indent=2));print('OPEN_ZONE_SPAWN_REPAIR_DONE',len(changes))

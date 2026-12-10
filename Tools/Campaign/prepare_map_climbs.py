"""Add collision-checked short mantles to new maps without altering their geometry."""
from common import *
import time,traceback
levels=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=u.get_editor_subsystem(u.EditorActorSubsystem)
class ClimbPass:
 def __init__(self):self.busy=False;self.index=-1;self.results=[];self.due=0;self.loaded=False;self.handle=u.register_slate_post_tick_callback(self.tick)
 def bake(self,spec):
  world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();allactors=list(actors.get_all_level_actors());lib=u.get_default_object(u.GameplayStatics.static_class())
  def ray(x,y,top,bottom):
   h=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,top),u.Vector(x,y,bottom),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE)
   return lib.call_method('BreakHitResult',(h,)) if h else None
  def clear(a,b):return u.SystemLibrary.capsule_trace_single(world,a,b,44,96,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE) is None
  nav=next(a for a in allactors if isinstance(a,u.RecastNavMesh) and abs(a.get_editor_property('agent_radius')-44)<.1)
  prefix_=spec['name']+'_Climb_';linkcls=u.load_class(None,cls('/Game/GroupB/AI/BP_ClimbApproach'));links=[];used=set()
  for a in allactors:
   if a.get_actor_label().startswith(prefix_):actors.destroy_actor(a)
  perches=[a.get_actor_bounds(False) for a in allactors if a.actor_has_tag('JumpPerch')]
  for a in allactors:
   if not isinstance(a,u.StaticMeshActor) or a.actor_has_tag('JumpPerch'):continue
   o,e=a.get_actor_bounds(False);top=o.z+e.z
   if min(e.x,e.y)<45 or max(e.x,e.y)>800 or top>2000 or top<50:continue
   for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
    extent=e.x if dx else e.y;sx=o.x+dx*(extent+90);sy=o.y+dy*(extent+90);ex=o.x+dx*max(0,extent-75);ey=o.y+dy*max(0,extent-75)
    floor=ray(sx,sy,top+15,top-260);ledge=ray(ex,ey,top+25,top-35)
    if not floor or not ledge or floor[7].z<.7 or ledge[7].z<.7:continue
    start=floor[5];end=ledge[5];height=end.z-start.z
    if not 50<height<230:continue
    if any(abs(end.x-c.x)<=b.x+60 and abs(end.y-c.y)<=b.y+60 and abs(end.z-(c.z+b.z))<90 for c,b in perches):continue
    projected=u.NavigationSystemV1.project_point_to_navigation(world,start,nav,None,u.Vector(110,110,100))
    if projected is None or (projected-start).length()>110:continue
    key=(round(projected.x/60),round(projected.y/60),round(end.z/40))
    if key in used:continue
    lift=u.Vector(projected.x,projected.y,end.z+115);foot=projected+u.Vector(0,0,105);land=end+u.Vector(0,0,105)
    if not clear(foot,lift) or not clear(lift,land):continue
    link=actors.spawn_actor_from_class(linkcls,projected);link.set_actor_label(prefix_+f'{len(links)+1:03}');link.set_editor_property('Landing',end);used.add(key);links.append(dict(surface=a.get_actor_label(),rise=height))
  path=ROOT/'Content'/(spec['path'][6:]+'.umap');path.chmod(path.stat().st_mode|0o200);assert levels.save_current_level()
  self.results.append(dict(map=spec['name'],links=links,jump_perches_preserved=len(perches)))
 def tick(self,dt):
  if self.busy:return
  self.busy=True
  try:
   if time.monotonic()<self.due:return
   if self.loaded:self.bake(MAPS[self.index]);self.loaded=False
   self.index+=1
   if self.index==0:self.index=1
   if self.index>=len(MAPS):
    (ROOT/'Saved/Campaign/climb-markers.json').write_text(json.dumps(self.results,indent=2));u.unregister_slate_post_tick_callback(self.handle);levels.load_level(MAPS[0]['path']);return
   assert levels.load_level(MAPS[self.index]['path']);self.loaded=True;self.due=time.monotonic()+2
  except Exception:
   (ROOT/'Saved/Campaign/climb-error.txt').write_text(traceback.format_exc());u.unregister_slate_post_tick_callback(self.handle)
  finally:self.busy=False
climb_pass=ClimbPass()

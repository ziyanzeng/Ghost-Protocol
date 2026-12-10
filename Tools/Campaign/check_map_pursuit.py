"""Production enemies on generated maps: genuine navigation/mantle/fallback movement."""
from check_campaign_route import Route,get,put,ROOT,OUT
from campaign_data import MAPS
import unreal as u,json,time
class MapPursuit(Route):
 def clear(self):
  for e in list(get(self.d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.d,'ActiveEnemies',[]);put(self.d,'PendingSpawns',0);put(self.d,'Phase',1)
 def place(self,feet):
  self.p.character_movement.stop_movement_immediately();self.p.character_movement.disable_movement();self.p.set_actor_location(feet+u.Vector(0,0,self.p.capsule_component.get_scaled_capsule_half_height()+3),False,True)
 def project(self,v,nav,extent=None):return u.NavigationSystemV1.project_point_to_navigation(self.world,v,nav,None,extent or u.Vector(140,140,150))
 def spawn(self,kind,p):return self.d.call_method('SpawnKind',(kind,p+u.Vector(0,0,100)))
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2)
  for index,spec in enumerate(MAPS[1:],1):
   self.refs();put(self.s,'Stage',index*2+1);put(self.s,'TravelPending',True);u.GameplayStatics.open_level(self.world,spec['path']);yield .5;yield from self.waitmode(2,30);yield .2;self.refs()
   put(self.pc,'CampaignLastClear',99);put(self.p,'can_be_damaged',False);self.clear()
   covers=list(u.GameplayStatics.get_all_actors_of_class(self.world,u.load_class(None,'/Game/GroupB/AI/BP_TacticalCoverPoint.BP_TacticalCoverPoint_C')))
   # Discover the class via the runtime director's world if the authored folder differs.
   if not covers:covers=[a for a in u.GameplayStatics.get_all_actors_of_class(self.world,u.Actor) if a.get_class().get_name()=='BP_TacticalCoverPoint_C']
   spawns=[a.get_actor_location() for a in u.GameplayStatics.get_all_actors_of_class(self.world,u.Actor) if a.get_class().get_name()=='BP_EnemySpawnPoint_C']
   for kind,navname in [(0,'StandardNav'),(2,'TankNav')]:
    nav=get(self.d,navname);routes=[]
    for cover in covers:
     if not get(cover,'HighPoint') or cover.actor_has_tag('JumpPerch'):continue
     high=self.project(cover.get_actor_location(),nav,u.Vector(150,150,200))
     if high is None:continue
     for point in spawns:
      low=self.project(point,nav)
      if low is None or high.z-low.z<150:continue
      path=u.NavigationSystemV1.find_path_to_location_synchronously(self.world,low,high,nav)
      if path and path.is_valid() and not path.is_partial():
       floor=[x for x in path.path_points[:-1] if high.z-x.z>150]
       if floor:routes.append((path.get_path_length(),floor[-1].copy(),high.copy(),cover.get_actor_label()))
    self.check(spec['name']+' '+navname+' has a genuine connected elevated route',bool(routes),len(routes))
    _,low,high,label=min(routes,key=lambda x:x[0]);self.place(high);e=self.spawn(kind,low);self.check('Fixture spawns melee actor',bool(e));start=e.get_actor_location();startz=start.z
    for _ in range(80):
     yield .25
     feet=e.get_actor_location()-u.Vector(0,0,e.capsule_component.get_scaled_capsule_half_height())
     if abs(feet.z-high.z)<65 and (u.Vector(feet.x,feet.y,0)-u.Vector(high.x,high.y,0)).length()<180:break
    end=e.get_actor_location();self.check(spec['name']+' '+navname+' enemy reaches the elevated player',abs(end.z-e.capsule_component.get_scaled_capsule_half_height()-high.z)<65 and (u.Vector(end.x,end.y,0)-u.Vector(high.x,high.y,0)).length()<180,dict(target=label,start=str(start),end=str(end),goal=str(high),mode=get(e,'VerticalMode')))
    self.clear();yield .2
   # Preserve authored double-jump-only perches and exercise the attack-at-feet fallback.
   perches=[c for c in covers if c.actor_has_tag('JumpPerch')]
   if perches:
    nav=get(self.d,'StandardNav');target=perches[0].get_actor_location();high=self.project(target,nav,u.Vector(150,150,200)) or target;self.place(high)
    low=self.project(u.Vector(target.x,target.y,40),nav,u.Vector(1200,1200,150));self.check('Perch has a ground approach',low is not None)
    e=None
    for candidate in [low]+sorted(spawns,key=lambda p:(u.Vector(p.x,p.y,0)-u.Vector(target.x,target.y,0)).length()):
     e=self.spawn(0,candidate)
     if e:break
    self.check('Perch fixture uses a collision-clear spawn',e is not None)
    for _ in range(90):
     yield .25
     if get(e,'VerticalThreatCount')>=2:break
    self.check(spec['name']+' unreachable perch causes repeated attack attempts below player',get(e,'VerticalThreatCount')>=2,dict(swings=get(e,'VerticalThreatCount'),mode=get(e,'VerticalMode'),position=str(e.get_actor_location())))
    self.clear()
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'map-pursuit.json').write_text(json.dumps(dict(passed=ok,fixture='Real five-map PIE navigation with production Basic and Tank enemies; fixture positions/invulnerability only.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
map_pursuit=MapPursuit()

"""Retire buy-to-open areas: migrate their spawn locations, remove only gate-owned blockers.
Run once with NewMap open, outside PIE. Safe to rerun. Original barrier assets stay in source.
"""
from common import *
import time,traceback
B='/Game/GroupD/Progression/BP_ProgressionBarrier';SP='/Game/GroupB/Waves/BP_EnemySpawnPoint'
es=u.get_editor_subsystem(u.EditorActorSubsystem);les=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert not u.EditorLevelLibrary.get_game_world(),'Stop PIE before authoring'
assert world.get_path_name()=='/Game/map/NewMap.NewMap','Open NewMap first'
actors=list(es.get_all_level_actors());barriers=[a for a in actors if a.get_class().get_path_name()==cls(B)]
points=[a.get_actor_location().copy() for a in actors if a.get_class().get_path_name()==cls(SP)]
report=dict(barriers=[],removed_linked=[],added_spawns=[],previous_spawn_count=len(points))
linked={}
for b in barriers:
 origin,extent=b.get_actor_bounds(False)
 report['barriers'].append(dict(name=b.get_actor_label(),zone=b.get_editor_property('ZoneId'),location=[b.get_actor_location().x,b.get_actor_location().y,b.get_actor_location().z],bounds=[origin.x,origin.y,origin.z,extent.x,extent.y,extent.z]))
 for a in b.get_editor_property('LinkedActors'):
  if a:linked[a.get_path_name()]=a
 for i,pos in enumerate(b.get_editor_property('ZoneSpawnLocations')):
  if any(pos.distance(q)<1 for q in points):continue
  name=f"Campaign_OpenZone_{b.get_editor_property('ZoneId')}_{i+1:02}"
  a=es.spawn_actor_from_class(u.load_class(None,cls(SP)),pos);a.set_actor_label(name);a.set_folder_path('Gameplay/Spawns')
  report['added_spawns'].append(dict(name=name,at=[pos.x,pos.y,pos.z]));points.append(pos.copy())
for a in linked.values():
 report['removed_linked'].append(dict(name=a.get_actor_label(),at=[a.get_actor_location().x,a.get_actor_location().y,a.get_actor_location().z]));assert es.destroy_actor(a)
for b in barriers:assert es.destroy_actor(b)
# Stable compatibility entry points; no scanning, spending or re-locking remains.
Graph(C,'ResetProgression').build()
g=Graph(C,'TryAlphaBarrierPurchase');g.set('BarrierHandled',False);g.ret(Handled=g.pure(SYS,'MakeLiteralBool',Value=False));g.build()
g=Graph(GUI,'UpdatePrompt');g.set('PromptFound',False)
g.if_(g.valid(g.get('Hud')),lambda:g.call('SetPrompt',g.get('Hud'),cls('/Game/GroupD/UI/WBP_GameHUD'),Show=False,Label='',Cost=0,Affordable=False));g.build()
compile_save(C);compile_save(GUI)
u.SystemLibrary.execute_console_command(world,'RebuildNavigation')
started=time.monotonic()
def finish(dt):
 try:
  if time.monotonic()-started>120:raise TimeoutError('Navigation rebuild did not finish')
  if time.monotonic()-started<3 or u.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
  path=ROOT/'Content/map/NewMap.umap';path.chmod(path.stat().st_mode|0o200);assert les.save_current_level()
  report['spawn_count']=len([a for a in es.get_all_level_actors() if a.get_class().get_path_name()==cls(SP)])
  report['passed']=not any(a.get_class().get_path_name()==cls(B) for a in es.get_all_level_actors())
  out=ROOT/'SourceArt/Maps/retired_area_unlock.json'
  if barriers or not out.exists():out.write_text(json.dumps(report,indent=2))
  (ROOT/'Saved/Campaign/area-unlock-retirement.json').write_text(json.dumps(report,indent=2))
  print('AREA_UNLOCK_RETIREMENT_DONE',report['passed'],report['spawn_count']);u.unregister_slate_post_tick_callback(handle)
 except Exception:
  (ROOT/'Saved/Campaign/area-unlock-retirement.json').write_text(json.dumps(dict(passed=False,error=traceback.format_exc()),indent=2));u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(finish)

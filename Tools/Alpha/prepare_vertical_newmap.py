"""Bake geometry-validated mantle approaches and an orthographic NewMap image.
Only traversal markers are added; original map geometry/navigation remain intact.
"""
import unreal as u, json, math, time
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Vertical';OUT.mkdir(parents=True,exist_ok=True)
actors=u.get_editor_subsystem(u.EditorActorSubsystem);levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_outermost().get_name()=='/Game/map/NewMap'
assert not u.EditorLevelLibrary.get_game_world()
lib=u.get_default_object(u.GameplayStatics.static_class())
def ray(x,y,top,bottom):
 h=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,top),u.Vector(x,y,bottom),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE)
 return lib.call_method('BreakHitResult',(h,)) if h else None
def clear(a,b):
 return u.SystemLibrary.capsule_trace_single(world,a,b,34,86,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE) is None
allactors=list(actors.get_all_level_actors());standard=next(a for a in allactors if isinstance(a,u.RecastNavMesh) and abs(a.get_editor_property('agent_radius')-34)<.1)
linkcls=u.load_class(None,'/Game/GroupB/AI/BP_ClimbApproach.BP_ClimbApproach_C')
for a in allactors:
 if a.get_actor_label().startswith('NewMap_Climb_'):actors.destroy_actor(a)
links=[];used=set()
for a in allactors:
 if not isinstance(a,u.StaticMeshActor):continue
 label=a.get_actor_label()
 if not any(k in label for k in ['Prop_','Vehicle_','Arch_','Wall_']):continue
 o,e=a.get_actor_bounds(False);top=o.z+e.z
 if min(e.x,e.y)<35 or max(e.x,e.y)>800 or top>2000 or top<45:continue
 for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
  extent=e.x if dx else e.y
  sx=o.x+dx*(extent+75);sy=o.y+dy*(extent+75)
  ex=o.x+dx*max(0,extent-65);ey=o.y+dy*max(0,extent-65)
  floor=ray(sx,sy,top+15,top-260);ledge=ray(ex,ey,top+25,top-35)
  if not floor or not ledge or floor[7].z<.7 or ledge[7].z<.7:continue
  start=floor[5];end=ledge[5];height=end.z-start.z
  if not 50<height<230:continue
  nav=u.NavigationSystemV1.project_point_to_navigation(world,start,standard,None,u.Vector(110,110,100))
  if nav is None or (nav-start).length()>110:continue
  key=(round(nav.x/60),round(nav.y/60),round(end.z/40))
  if key in used:continue
  lift=u.Vector(nav.x,nav.y,end.z+105);foot=nav+u.Vector(0,0,93);land=end+u.Vector(0,0,93)
  if not clear(foot,lift) or not clear(lift,land):continue
  link=actors.spawn_actor_from_class(linkcls,nav)
  link.set_actor_label(f'NewMap_Climb_{len(links)+1:03}');link.set_editor_property('Landing',end)
  links.append(dict(label=link.get_actor_label(),surface=label,start=[nav.x,nav.y,nav.z],end=[end.x,end.y,end.z],rise=height));used.add(key)
assert links,'No collision-safe ledge entries found'
map_file=ROOT/'Content/map/NewMap.umap';map_file.chmod(map_file.stat().st_mode|0o200)
assert levels.save_current_level()
(OUT/'newmap-climb-links.json').write_text(json.dumps(dict(count=len(links),links=links),indent=2))

# Bake once: runtime draws a texture, not a second full scene every frame.
image_dir=ROOT/'SourceArt/UI';image_dir.mkdir(parents=True,exist_ok=True)
rt=u.RenderingLibrary.create_render_target2d(world,1024,1024,u.TextureRenderTargetFormat.RTF_RGBA8)
capture=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(0,400,10000),u.Rotator(pitch=-90,yaw=0,roll=0))
capture.set_actor_label('TEMP_NewMapOverviewCapture')
comp=capture.get_component_by_class(u.SceneCaptureComponent2D)
comp.set_editor_property('projection_type',u.CameraProjectionMode.ORTHOGRAPHIC)
comp.set_editor_property('ortho_width',14000)
comp.set_editor_property('auto_calculate_ortho_planes',False)
comp.set_editor_property('update_ortho_planes',False)
comp.set_editor_property('capture_source',u.SceneCaptureSource.SCS_BASE_COLOR)
comp.set_editor_property('texture_target',rt)
comp.set_editor_property('capture_every_frame',False)
comp.set_editor_property('capture_on_movement',False)
comp.capture_scene()
capture_started=time.monotonic()
def export_overview(dt):
 if time.monotonic()-capture_started<3:return
 try:
  u.RenderingLibrary.export_render_target(world,rt,str(image_dir),'NewMapOverview.png')
  task=u.AssetImportTask();task.filename=str(image_dir/'NewMapOverview.png');task.destination_path='/Game/Alpha/UI';task.destination_name='T_NewMapOverview';task.automated=True;task.replace_existing=True;task.save=True
  u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
  texture=u.load_asset('/Game/Alpha/UI/T_NewMapOverview');assert texture
  texture.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
  texture.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
  path=ROOT/'Content/Alpha/UI/T_NewMapOverview.uasset';path.chmod(path.stat().st_mode|0o200)
  assert u.EditorAssetLibrary.save_asset('/Game/Alpha/UI/T_NewMapOverview',False)
  (OUT/'overview.json').write_text(json.dumps(dict(passed=True,size=1024,center=[0,400],span=14000)))
 finally:
  actors.destroy_actor(capture);u.unregister_slate_post_tick_callback(overview_handle)
overview_handle=u.register_slate_post_tick_callback(export_overview)

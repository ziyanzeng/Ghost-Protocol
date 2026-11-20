"""Bake and bind both existing navigation agent sizes in the Alpha team map."""
import json,time,traceback
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();MAP='/Game/FirstPerson/Lvl_AlphaPrototype'
OUT=ROOT/'Saved/Alpha/team-navigation-bake.json';OUT.unlink(missing_ok=True)
level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);assert level.load_level(MAP)
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
started=time.monotonic();requested=False;requested_at=0
def bake_tick(dt):
 global requested,requested_at
 try:
  if time.monotonic()-started>90:raise TimeoutError('Alpha navigation bake timed out')
  if time.monotonic()-started<1:return
  if not requested:
   # World Partition holds AsyncLoadLock while loading external actors. Its
   # release explicitly requests NoRebuild, so a command issued too early is lost.
   if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
   unreal.SystemLibrary.execute_console_command(world,'RebuildNavigation');requested=True;requested_at=time.monotonic();return
  if time.monotonic()-requested_at<1:return
  if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
  navs=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.RecastNavMesh)
  standard=next(n for n in navs if abs(n.get_editor_property('agent_radius')-34)<.1)
  tank=next(n for n in navs if abs(n.get_editor_property('agent_radius')-44)<.1)
  director=unreal.GameplayStatics.get_actor_of_class(world,unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'))
  director.set_editor_property('StandardNav',standard);director.set_editor_property('TankNav',tank);director.set_editor_property('UseVariantSizes',True)
  for actor in [standard,tank,director]:actor.modify(True)
  packages=[actor.get_package() for actor in [standard,tank,director]]
  assert unreal.EditorLoadingAndSavingUtils.save_packages(packages,False)
  file=ROOT/'Content/FirstPerson/Lvl_AlphaPrototype.umap';file.chmod(file.stat().st_mode|0o200)
  assert level.save_current_level()
  OUT.write_text(json.dumps(dict(passed=True,map=MAP,navmeshes=[dict(name=n.get_name(),radius=n.get_editor_property('agent_radius'),height=n.get_editor_property('agent_height'),package=n.get_package().get_path_name()) for n in navs],elapsed_seconds=time.monotonic()-started,limitation='Bake completion only; runtime path and full-batch checks are separate.'),indent=2))
  unreal.unregister_slate_post_tick_callback(alpha_nav_handle)
 except Exception:
  OUT.write_text(json.dumps(dict(passed=False,error=traceback.format_exc()),indent=2));unreal.unregister_slate_post_tick_callback(alpha_nav_handle)
alpha_nav_handle=unreal.register_slate_post_tick_callback(bake_tick)

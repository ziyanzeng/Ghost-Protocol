"""Bake and bind the ring's Standard/Tank nav data after editor ticks."""
import unreal,time,json,pathlib
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();MAP=globals().get('ROBOT_NAV_MAP','/Game/GroupB/Testing/L_GroupB_CombatRing')
level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);assert level.load_level(MAP)
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
started=time.monotonic();state={'requested':False}
def finish_nav(dt):
    if time.monotonic()-started<1:return
    if not state['requested']:
        unreal.SystemLibrary.execute_console_command(world,'RebuildNavigation');state['requested']=True;return
    if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
    try:
        navs=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.RecastNavMesh)
        sizes=[(n.get_name(),n.get_editor_property('agent_radius'),n.get_editor_property('agent_height')) for n in navs]
        standard=next(n for n in navs if abs(n.get_editor_property('agent_radius')-34)<.1)
        tank=next(n for n in navs if abs(n.get_editor_property('agent_radius')-44)<.1)
        director=unreal.GameplayStatics.get_actor_of_class(world,unreal.load_class(None,'/Game/GroupB/Waves/BP_WaveDirector.BP_WaveDirector_C'))
        director.set_editor_property('StandardNav',standard);director.set_editor_property('TankNav',tank);director.set_editor_property('UseVariantSizes',True)
        path=ROOT/('Content/'+MAP.removeprefix('/Game/')+'.umap');path.chmod(path.stat().st_mode|0o200)
        result={'saved':level.save_current_level(),'navmeshes':sizes,'elapsed':time.monotonic()-started}
    except Exception as e:result={'error':str(e)}
    (ROOT/'Saved/GroupB/revision-nav.json').write_text(json.dumps(result,indent=2));unreal.unregister_slate_post_tick_callback(REVISION_NAV_HANDLE)
REVISION_NAV_HANDLE=unreal.register_slate_post_tick_callback(finish_nav)

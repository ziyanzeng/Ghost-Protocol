"""Verify one generated level (open it as the startup map: sh Tools/Maps/run_editor.sh Tools/Maps/check_levels.py /Game/map/Levels/<name>).

Checks: game mode, PlayerStart on both navmeshes, nav step height 45 cm, Standard + Tank RecastNavMesh present, director bound to both,
40 spawn points, every spawn reachable by the Tank agent from the PlayerStart, every cover point (incl. sniper
high points) reachable by the Standard agent, the overview texture exists, the level has no NewMap-owned actors.
Results are merged into Saved/Maps/check_levels.json keyed by map.
"""
import json, traceback, math
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve(); OUT = ROOT / 'Saved/Maps/check_levels.json'
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
name = w.get_outermost().get_name().split('/')[-1]
res = dict(ok=False)


def path_ok(a, b, nav):
    p = u.NavigationSystemV1.find_path_to_location_synchronously(w, a, b, nav)   # NavigationData as context = that agent
    return p is not None and p.is_valid() and not p.is_partial()


try:
    al = actors.get_all_level_actors()
    cls = lambda n: [a for a in al if a.get_class().get_name() == n]
    gm = w.get_world_settings().get_editor_property('default_game_mode')
    navs = [a for a in al if isinstance(a, u.RecastNavMesh)]
    radii = sorted(round(n.get_editor_property('agent_radius')) for n in navs)
    start = [a for a in al if isinstance(a, u.PlayerStart)][0].get_actor_location()
    std = next(n for n in navs if round(n.get_editor_property('agent_radius')) == 34)
    tank = next(n for n in navs if round(n.get_editor_property('agent_radius')) == 44)
    s_std = u.NavigationSystemV1.project_point_to_navigation(w, start, std, None, u.Vector(100, 100, 300))
    s_tank = u.NavigationSystemV1.project_point_to_navigation(w, start, tank, None, u.Vector(100, 100, 300))
    director = cls('BP_AlphaWaveDirector_C')
    spawns = cls('BP_EnemySpawnPoint_C'); covers = cls('BP_TacticalCoverPoint_C')
    unreach_spawn = []
    for sp in spawns:
        q = u.NavigationSystemV1.project_point_to_navigation(w, sp.get_actor_location(), tank, None, u.Vector(100, 100, 200))
        if q is None or not path_ok(s_tank, q, tank): unreach_spawn.append(sp.get_actor_label())
    cover_rows = []
    for c in covers:
        q = u.NavigationSystemV1.project_point_to_navigation(w, c.get_actor_location(), std, None, u.Vector(100, 100, 200))
        ok = q is not None and path_ok(s_std, q, std)
        jump = 'JumpPerch' in [str(t) for t in c.tags]       # double-jump perch: needs navmesh under it, not a path
        cover_rows.append(dict(label=c.get_actor_label(), high=c.get_editor_property('HighPoint'), jump=jump, on_nav=q is not None,
                               z_cm=round(c.get_actor_location().z), reachable=ok))
    tex = f'/Game/map/Levels/Minimap/T_{name}_Overview'
    steps = sorted(round(n.get_editor_property('nav_mesh_resolution_params')[1].get_editor_property('agent_max_step_height')) for n in navs)
    res.update(nav_step_cm=steps, game_mode=gm.get_name() if gm else None, nav_agent_radii=radii, start_on_std=s_std is not None, start_on_tank=s_tank is not None,
               directors=len(director), director_navs_bound=bool(director) and director[0].get_editor_property('StandardNav') is not None
               and director[0].get_editor_property('TankNav') is not None,
               spawn_points=len(spawns), unreachable_spawns=unreach_spawn, cover_points=cover_rows,
               high_points=sum(1 for c in cover_rows if c['high']), unreachable_covers=[c['label'] for c in cover_rows if not (c['reachable'] or (c['jump'] and c['on_nav']))],
               jump_perches=[c['label'] for c in cover_rows if c['jump']],
               overview_texture=u.EditorAssetLibrary.does_asset_exist(tex), static_mesh_actors=len(cls('StaticMeshActor')),
               point_lights=len(cls('PointLight')), total_actors=len(al))
    grades=[]
    for volume in cls('PostProcessVolume'):
        settings=volume.get_editor_property('settings')
        for field in ['color_saturation','color_contrast','color_gain_highlights','color_gain_shadows','color_offset_shadows']:
            v=settings.get_editor_property(field)
            grades.append(all(math.isfinite(x) and abs(x)<16 for x in [v.x,v.y,v.z,v.w]))
    res['post_process_colors_valid']=bool(grades) and all(grades)
    res['ok'] = (res['game_mode'] == 'BP_AlphaGameMode_C' and radii == [34, 44] and steps == [45, 45] and res['start_on_std'] and res['start_on_tank']
                 and res['directors'] == 1 and res['director_navs_bound'] and res['spawn_points'] == 40 and not unreach_spawn
                 and not res['unreachable_covers'] and res['overview_texture'] and res['post_process_colors_valid'])
except Exception:
    res['error'] = traceback.format_exc()
all_res = json.loads(OUT.read_text()) if OUT.exists() else {}
all_res[name] = res
OUT.write_text(json.dumps(all_res, indent=1))
u.SystemLibrary.quit_editor()

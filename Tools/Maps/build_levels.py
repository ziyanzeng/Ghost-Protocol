"""Build Ghost Protocol levels 2-6 from Tools/Maps/layouts.py (fresh editor session, see run_editor.sh).

For each level: (re)create /Game/map/Levels/<name> (non-World-Partition), place kit meshes with
per-role collision, copy NewMap's night lighting (per-theme tweaks), PlayerStart, nav bounds and
invisible boundary walls, build navigation for the Standard and Tank agents, then place the Alpha
gameplay actors exactly like Tools/Alpha/prepare_newmap_gameplay.py (director, 40 spawn points,
layout-authored cover points) and set BP_AlphaGameMode. Finally bakes the tactical-map overview.

Env: MAPS_ONLY=L2_Factory,L4_Shipyard (optional subset), MAPS_SKIP_BAKE=1.
Out: Saved/Maps/build_levels.json, SourceArt/Maps/levels.json, Saved/Maps/Overviews/* (raw captures),
     /Game/map/Levels/Minimap/T_<name>_Overview.
Re-running replaces every actor in the generated levels; it never saves NewMap.
"""
import json
import math
import os
import random
import sys
import time
import traceback
from pathlib import Path

import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0, str(ROOT / 'Tools' / 'Maps'))
import layouts  # noqa: E402

OUT = ROOT / 'Saved/Maps/build_levels.json'; OUT.parent.mkdir(parents=True, exist_ok=True)
LEVEL_DIR = '/Game/map/Levels'; MINIMAP_DIR = LEVEL_DIR + '/Minimap'
OVERVIEW_PNG = ROOT / 'Saved/Maps/Overviews'; OVERVIEW_PNG.mkdir(parents=True, exist_ok=True)   # raw captures
KIT = json.loads((ROOT / 'Saved/Maps/kit_ue.json').read_text())['kit']
ONLY = [s for s in os.environ.get('MAPS_ONLY', '').split(',') if s]
SKIP_BAKE = os.environ.get('MAPS_SKIP_BAKE') == '1'
SPAWN_COUNT = 40; SPAWN_Z = 20; MIN_PLAYER_DIST = 1500; SAMPLES = 5000; MAX_SPAWN_HEIGHT = 120
NAV_STEP_CM = 45.0
GAME_MODE = '/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode.BP_AlphaGameMode_C'
DIRECTOR = '/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'
SPAWN = '/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C'
COVER = '/Game/GroupB/AI/BP_TacticalCoverPoint.BP_TacticalCoverPoint_C'
OVERVIEW_RES = 1024

actors = u.get_editor_subsystem(u.EditorActorSubsystem)
les = u.get_editor_subsystem(u.LevelEditorSubsystem)
ues = u.get_editor_subsystem(u.UnrealEditorSubsystem)
report = dict(levels={}, warnings=[])
CR = u.CollisionResponseType; CC = u.CollisionChannel


def V(x, y, z): return u.Vector(x * 100.0, y * 100.0, z * 100.0)
def vec(v): return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def world(): return ues.get_editor_world()
def all_actors(cls=None): return [a for a in actors.get_all_level_actors() if cls is None or isinstance(a, cls)]


# ------------------------------------------------------------------------------ lighting template
LIGHT_PROPS = {
    'DirectionalLightComponent': ['intensity', 'light_color', 'temperature', 'use_temperature', 'atmosphere_sun_light',
                                  'atmosphere_sun_light_index', 'cast_shadows', 'light_source_angle', 'indirect_lighting_intensity',
                                  'volumetric_scattering_intensity'],
    'SkyLightComponent': ['intensity', 'real_time_capture', 'source_type', 'light_color', 'lower_hemisphere_is_black',
                          'lower_hemisphere_color', 'cast_shadows', 'indirect_lighting_intensity'],
    'ExponentialHeightFogComponent': ['fog_density', 'fog_height_falloff', 'fog_inscattering_luminance', 'fog_max_opacity',
                                      'start_distance', 'directional_inscattering_luminance', 'directional_inscattering_exponent',
                                      'enable_volumetric_fog', 'volumetric_fog_scattering_distribution', 'volumetric_fog_albedo',
                                      'volumetric_fog_extinction_scale', 'second_fog_data', 'fog_cutoff_distance'],
    'SkyAtmosphereComponent': ['transform_mode', 'bottom_radius', 'ground_albedo', 'atmosphere_height', 'multi_scattering_factor',
                               'rayleigh_scattering_scale', 'rayleigh_scattering', 'rayleigh_exponential_distribution',
                               'mie_scattering_scale', 'mie_scattering', 'mie_absorption_scale', 'mie_anisotropy',
                               'mie_exponential_distribution', 'sky_luminance_factor', 'aerial_perspective_view_distance_scale',
                               'height_fog_contribution'],
    'VolumetricCloudComponent': ['layer_bottom_altitude', 'layer_height', 'tracing_start_max_distance', 'tracing_max_distance',
                                 'planet_radius', 'ground_albedo', 'material', 'sky_light_cloud_bottom_occlusion'],
}


def snapshot_value(value):
    # Unreal struct wrappers can borrow storage from an actor/settings struct.
    # Own a copy before unloading the template level; otherwise saved colors corrupt.
    return value.copy() if hasattr(value, 'copy') else value


def comp_props(comp):
    names = LIGHT_PROPS.get(comp.get_class().get_name(), [])
    out = {}
    for n in names:
        try: out[n] = snapshot_value(comp.get_editor_property(n))
        except Exception: pass
    return out


def capture_newmap_lighting():
    les.load_level('/Game/map/NewMap')
    tpl = {}
    for a in all_actors():
        c = a.get_class().get_name()
        if c in ('DirectionalLight', 'SkyLight', 'ExponentialHeightFog', 'SkyAtmosphere', 'VolumetricCloud'):
            comp = a.get_component_by_class(u.SceneComponent)
            comps = [x for x in a.get_components_by_class(u.ActorComponent) if x.get_class().get_name() in LIGHT_PROPS]
            entry = dict(cls=c, label=a.get_actor_label(), loc=a.get_actor_location().copy(), rot=a.get_actor_rotation().copy(),
                         props=comp_props(comps[0]) if comps else {}, mobility=comp.get_editor_property('mobility'))
            tpl.setdefault(c, []).append(entry)
        elif c == 'PostProcessVolume':
            # copy only overridden plain values: the struct also holds object refs that dangle once NewMap unloads
            st = a.get_editor_property('settings'); vals = {}
            for n in dir(st):
                if not n.startswith('override_'):
                    continue
                try:
                    if not st.get_editor_property(n): continue
                    field = n[len('override_'):]
                    v = st.get_editor_property(field)
                    if isinstance(v, (bool, int, float, u.LinearColor, u.Vector4, u.Vector, u.Vector2D, u.EnumBase)): vals[field] = snapshot_value(v)
                except Exception:
                    pass
            tpl['PostProcessVolume'] = [dict(values=vals, priority=a.get_editor_property('priority'), blend_weight=a.get_editor_property('blend_weight'))]
            report['post_process_overrides'] = sorted(vals)
    report['newmap_lighting'] = {k: len(v) for k, v in tpl.items()}
    return tpl


THEME = {  # moon intensity scale, moon yaw, fog density scale, fog tint, sky light scale
    'factory': dict(moon=1.0, yaw=125, fog=1.15, tint=(0.05, 0.045, 0.06), sky=1.0),
    'city': dict(moon=0.9, yaw=150, fog=1.0, tint=(0.018, 0.05, 0.11), sky=1.0),
    'shipyard': dict(moon=1.0, yaw=60, fog=1.5, tint=(0.03, 0.06, 0.09), sky=1.0),
    'field': dict(moon=1.5, yaw=200, fog=0.7, tint=(0.03, 0.06, 0.12), sky=1.3),
    'military': dict(moon=1.2, yaw=95, fog=0.9, tint=(0.045, 0.05, 0.07), sky=1.1),
}


def place_lighting(tpl, theme):
    th = THEME[theme]
    for cls_name, entries in tpl.items():
        if cls_name == 'PostProcessVolume':
            e = entries[0]; a = actors.spawn_actor_from_class(u.PostProcessVolume, u.Vector(0, 0, 500))
            st = a.get_editor_property('settings')
            for field, v in e['values'].items():
                try: st.set_editor_property('override_' + field, True); st.set_editor_property(field, v)
                except Exception as ex: report['warnings'].append(f'post process {field}: {ex}')
            a.set_editor_property('settings', st); a.set_editor_property('unbound', True)
            a.set_editor_property('priority', e['priority']); a.set_editor_property('blend_weight', e['blend_weight'])
            a.set_actor_label('GD_PostProcess'); a.set_folder_path('Lighting'); continue
        for e in entries:
            cls = getattr(u, cls_name)
            rot = e['rot']
            if cls_name == 'DirectionalLight': rot = u.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=th['yaw'])
            a = actors.spawn_actor_from_class(cls, e['loc'], rot)
            a.set_actor_label(e['label']); a.set_folder_path('Lighting')
            comp = [x for x in a.get_components_by_class(u.ActorComponent) if x.get_class().get_name() in LIGHT_PROPS][0]
            for n, val in e['props'].items():
                try:
                    if n == 'intensity' and cls_name == 'DirectionalLight': val = val * th['moon']
                    if n == 'intensity' and cls_name == 'SkyLight': val = val * th['sky']
                    if n == 'fog_density': val = val * th['fog']
                    if n == 'fog_inscattering_luminance': val = u.LinearColor(*th['tint'], 1.0)
                    comp.set_editor_property(n, val)
                except Exception as ex:
                    report['warnings'].append(f'{cls_name}.{n}: {ex}')
            try: a.root_component.set_editor_property('mobility', e['mobility'])
            except Exception: pass


# ------------------------------------------------------------------------------ geometry
MESH_CACHE = {}


def mesh_asset(name):
    if name not in MESH_CACHE:
        path = KIT[name]['path'] if name in KIT else f'/Game/map/ghostprotocolmap/StaticMeshes/{name}.{name}'
        MESH_CACHE[name] = u.load_asset(path)
        if MESH_CACHE[name] is None: raise RuntimeError(f'missing mesh {name} ({path})')
    return MESH_CACHE[name]


def _channel(*names):
    for n in names:
        if hasattr(CC, n): return getattr(CC, n)
    report['warnings'].append(f'no collision channel among {names}: {[m for m in dir(CC) if m.isupper()]}')


# the Projectile object channel is GameTraceChannel1 (Config/DefaultEngine.ini)
IGNORE_CHANNELS = [c for c in (CC.ECC_VISIBILITY, CC.ECC_CAMERA, _channel('ECC_PROJECTILE', 'ECC_GAME_TRACE_CHANNEL1')) if c is not None]


def set_collision(comp, mode):
    if mode == 'none':
        comp.set_collision_profile_name('NoCollision'); comp.set_editor_property('can_ever_affect_navigation', False)
    elif mode == 'sight_only':      # bushes, grass, camo nets: block AI sight / hitscan traces, not movement or nav
        comp.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
        comp.set_collision_response_to_all_channels(CR.ECR_IGNORE)
        comp.set_collision_response_to_channel(CC.ECC_VISIBILITY, CR.ECR_BLOCK)
        comp.set_editor_property('can_ever_affect_navigation', False)
    elif mode in ('pawn_only', 'blocking'):   # fences / invisible walls: block movement, not sight or bullets
        comp.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
        comp.set_collision_response_to_all_channels(CR.ECR_BLOCK)
        for ch in IGNORE_CHANNELS:
            comp.set_collision_response_to_channel(ch, CR.ECR_IGNORE)


def spawn_mesh(it, idx):
    m = it['mesh']; sm = mesh_asset(m)
    a = actors.spawn_actor_from_object(sm, V(it['x'], it['y'], it['z']), u.Rotator(roll=0, pitch=0, yaw=it['yaw']))
    a.set_actor_scale3d(u.Vector(*it['s']))
    role = KIT[m]['role'] if m in KIT else 'prop'
    a.set_actor_label(f'{m[2:]}_{idx:04}')
    a.set_folder_path('Backdrop' if it.get('backdrop') else ('Ground' if it.get('ground') else f'Kit/{role}'))
    comp = a.static_mesh_component
    col = KIT[m]['collision'] if m in KIT else 'complex'
    if it.get('backdrop'): col = 'none'
    set_collision(comp, col)
    if it.get('backdrop'): comp.set_editor_property('cast_shadow', False)
    tags = []
    if it.get('roof') or (m in KIT and not KIT[m]['minimap']): tags.append('NoMinimap')
    if it.get('roof'): tags.append('Roof')
    if tags: a.set_editor_property('tags', tags)
    return a


def spawn_blocker(ax, ay, bx, by, z0, z1, idx):
    L = math.hypot(bx - ax, by - ay); yaw = math.degrees(math.atan2(by - ay, bx - ax))
    a = actors.spawn_actor_from_object(mesh_asset('K_BlockingWall_20'), V(ax, ay, z0 + 1.0), u.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(u.Vector(L / 20.0, 1.0, (z1 - z0) / 13.0))
    a.set_actor_label(f'Boundary_{idx:02}'); a.set_folder_path('Gameplay/Boundary')
    a.set_actor_hidden_in_game(True); a.set_editor_property('tags', ['NoMinimap'])
    set_collision(a.static_mesh_component, 'blocking')
    a.static_mesh_component.set_editor_property('cast_shadow', False)


def build_geometry(d, tpl):
    for a in all_actors():
        if not isinstance(a, (u.WorldSettings, u.Brush)) or isinstance(a, u.Volume): actors.destroy_actor(a)
    for i, it in enumerate(d['items']): spawn_mesh(it, i)
    for i, b in enumerate(d['blockers']): spawn_blocker(*b, i)
    place_lighting(tpl, d['theme'])
    for i, l in enumerate(d['lights']):
        a = actors.spawn_actor_from_class(u.PointLight, V(l['x'], l['y'], l['z']))
        c = a.point_light_component
        c.set_editor_property('mobility', u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity', l['intensity']); c.set_editor_property('attenuation_radius', l['radius'])
        c.set_editor_property('light_color', u.Color(r=int(l['color'][0] * 255), g=int(l['color'][1] * 255), b=int(l['color'][2] * 255), a=255))
        c.set_editor_property('cast_shadows', False)
        a.set_actor_label(f'GD_Light_{i:02}'); a.set_folder_path('Lighting/Points')
    sx, sy, syaw = d['start'][0], d['start'][1], d['start'][2] if len(d['start']) > 2 else 0
    ps = actors.spawn_actor_from_class(u.PlayerStart, V(sx, sy, 1.2), u.Rotator(roll=0, pitch=0, yaw=syaw))
    ps.set_actor_label('PlayerStart'); ps.set_folder_path('Gameplay')
    h = d['half'] + 4
    nb = actors.spawn_actor_from_class(u.NavMeshBoundsVolume, V(0, 0, 10))
    nb.set_actor_scale3d(u.Vector(h, h, 22))         # default brush is 200 cm: extent = scale * 100 cm
    nb.set_actor_label('NavBounds'); nb.set_folder_path('Gameplay')
    ws = world().get_world_settings()
    ws.set_editor_property('default_game_mode', u.load_class(None, GAME_MODE))
    ws.set_editor_property('kill_z', -1500.0)
    return ps


# ------------------------------------------------------------------------------ gameplay (after nav build)
def navs():
    n = all_actors(u.RecastNavMesh)
    std = next((x for x in n if abs(x.get_editor_property('agent_radius') - 34) < .1), None)
    tank = next((x for x in n if abs(x.get_editor_property('agent_radius') - 44) < .1), None)
    return std, tank


def inside(poly, x, y, inset=0.0):
    """Point-in-polygon (metres) and at least `inset` m from every edge."""
    n = len(poly); c = False
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
        if inset:
            dx, dy = bx - ax, by - ay; t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            if math.hypot(x - ax - t * dx, y - ay - t * dy) < inset: return False
    return c


def spread(points, count, seed):
    chosen = []; best = [(p - seed).length() for p in points]
    while len(chosen) < count and points:
        i = max(range(len(points)), key=lambda k: best[k])
        if best[i] <= 0: break
        chosen.append(points[i]); best = [min(best[k], (points[k] - points[i]).length()) for k in range(len(points))]
    return chosen


def place_gameplay(d):
    w = world(); std, tank = navs()
    start = all_actors(u.PlayerStart)[0].get_actor_location()
    seed = u.NavigationSystemV1.project_point_to_navigation(w, start, tank, None, u.Vector(200, 200, 500))
    if seed is None: raise RuntimeError('PlayerStart is not on the Tank navmesh')
    seed_std = u.NavigationSystemV1.project_point_to_navigation(w, start, std, None, u.Vector(200, 200, 500))
    if seed_std is None: raise RuntimeError('PlayerStart is not on the Standard navmesh')

    def reach(a, b, nav):               # full (not partial) path for that agent's navmesh
        pth = u.NavigationSystemV1.find_path_to_location_synchronously(w, a, b, nav)
        return pth is not None and pth.is_valid() and not pth.is_partial()
    random.seed(415 + d['level']); samples = []
    for _ in range(SAMPLES):
        p = u.NavigationSystemV1.get_random_location_in_navigable_radius(w, u.Vector(0, 0, 0), d['half'] * 141.0, tank)
        if p is None or (p - start).length() < MIN_PLAYER_DIST: continue
        if not inside(d['outline'], p.x / 100, p.y / 100, 2.0): continue
        if any(math.hypot(p.x / 100 - x, p.y / 100 - y) < r for x, y, r in d['no_spawn']): continue
        samples.append(p)
    unreached = 0
    if len(samples) < SPAWN_COUNT * 4: raise RuntimeError(f'only {len(samples)} navigable spawn samples')
    ground = sorted(s.z for s in samples)[len(samples) // 50]
    street = [p for p in samples if p.z - ground <= MAX_SPAWN_HEIGHT]
    random.shuffle(street); street = street[:1500]
    kept = [p for p in street if reach(seed, p, tank)]          # no spawns in pockets the Tank cannot leave
    unreached = len(street) - len(kept); street = kept
    if len(street) < SPAWN_COUNT * 3: raise RuntimeError(f'only {len(street)} reachable spawn samples')
    spawns = spread(street, SPAWN_COUNT, seed)
    director = actors.spawn_actor_from_class(u.load_class(None, DIRECTOR), start + u.Vector(0, 0, -100))
    director.set_actor_label(f"{d['name']}_StageDirector"); director.set_folder_path('Gameplay')
    director.set_editor_property('AutoStart', False); director.set_editor_property('UseVariantSizes', True)
    director.set_editor_property('StandardNav', std); director.set_editor_property('TankNav', tank)
    scls = u.load_class(None, SPAWN); placed = []
    for i, p in enumerate(spawns):
        a = actors.spawn_actor_from_class(scls, p + u.Vector(0, 0, SPAWN_Z))
        a.set_actor_label(f"{d['name']}_Spawn_{i + 1:02}"); a.set_folder_path('Gameplay/Spawns'); placed.append(vec(a.get_actor_location()))
    ccls = u.load_class(None, COVER); covers = []
    for i, c in enumerate(d['covers']):
        want = V(c['x'], c['y'], c['z'])
        p = None; ok = False; reachable = False
        # cover is authored on the obstacle: take the nearest nav beside it that the Standard agent can walk to
        # from the PlayerStart; jump-only perches (c['jump']) only need navmesh under them (snipers start there)
        for r_m in (0, 1.0, 1.5, 2.5, 3.5, 4.5):
            for k in range(8 if r_m else 1):
                off = u.Vector(math.cos(k * math.pi / 4) * r_m * 100, math.sin(k * math.pi / 4) * r_m * 100, 0)
                q = u.NavigationSystemV1.project_point_to_navigation(w, want + off, std, None, u.Vector(60, 60, 150))
                if q is None or abs(q.z - want.z) >= 120: continue
                if p is None: p, ok = q, True
                if reach(seed_std, q, std): p, reachable = q, True; break
                if c.get('jump'): break
            if reachable or (ok and c.get('jump')): break
        loc = (p if ok else want) + u.Vector(0, 0, SPAWN_Z)
        a = actors.spawn_actor_from_class(ccls, loc)
        a.set_actor_label(f"{d['name']}_Cover_{i + 1:02}"); a.set_folder_path('Gameplay/Cover'); a.set_editor_property('HighPoint', c['high'])
        if c.get('jump'): a.tags = [u.Name('JumpPerch')]          # player-only perch: AI starts there, never paths up
        covers.append(dict(location=vec(loc), high=c['high'], on_nav=ok, reachable=reachable, jump=bool(c.get('jump')), why=c['why']))
        if not ok: report['warnings'].append(f"{d['name']} cover {i + 1} ({c['why']}) not on Standard nav near {vec(want)}")
        elif not reachable and not c.get('jump'):
            report['warnings'].append(f"{d['name']} cover {i + 1} ({c['why']}) has nav but no walkable path from the PlayerStart")
    return dict(nav_samples=len(samples), street_samples=len(street), unreachable_spawn_samples=unreached, nav_ground_z=round(ground, 1), spawn_points=placed, cover_points=covers)


# ------------------------------------------------------------------------------ tactical map overview
def bake_overview(d):
    w = world(); span = d['span'] * 100.0
    hidden = [a for a in all_actors() if 'NoMinimap' in [str(t) for t in a.tags] or a.get_class().get_name() in ('ExponentialHeightFog', 'VolumetricCloud')]
    rt = u.RenderingLibrary.create_render_target2d(w, OVERVIEW_RES, OVERVIEW_RES, u.TextureRenderTargetFormat.RTF_RGBA8, u.LinearColor(0, 0, 0, 1), False)
    cap = actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector(0, 0, 20000), u.Rotator(roll=0, pitch=-90, yaw=0))
    c = cap.capture_component2d
    c.set_editor_property('projection_type', u.CameraProjectionMode.ORTHOGRAPHIC)
    c.set_editor_property('ortho_width', span)
    c.set_editor_property('capture_source', u.SceneCaptureSource.SCS_BASE_COLOR)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_every_frame', False); c.set_editor_property('capture_on_movement', False)
    for a in hidden: c.hide_actor_components(a, True)
    c.capture_scene()
    name = f"{d['name']}_Overview_base.png"
    u.RenderingLibrary.export_render_target(w, rt, str(OVERVIEW_PNG), name)
    # second capture: scene depth (height map) for the tactical shading done offline
    rt2 = u.RenderingLibrary.create_render_target2d(w, OVERVIEW_RES, OVERVIEW_RES, u.TextureRenderTargetFormat.RTF_RGBA16F, u.LinearColor(0, 0, 0, 1), False)
    c.set_editor_property('capture_source', u.SceneCaptureSource.SCS_SCENE_DEPTH); c.set_editor_property('texture_target', rt2)
    c.capture_scene()
    u.RenderingLibrary.export_render_target(w, rt2, str(OVERVIEW_PNG), f"{d['name']}_Overview_depth.exr")
    actors.destroy_actor(cap)
    return dict(capture_z_cm=20000, ortho_width_cm=span, hidden_actors=len(hidden))


# ------------------------------------------------------------------------------ driver (synchronous: the unattended
# -ExecutePythonScript launcher closes the editor as soon as the script returns, so no tick callbacks)
DATA = layouts.build()
QUEUE = [n for n in DATA if not ONLY or n in ONLY]


def write_levels_json():
    levels = {}
    old = ROOT / 'SourceArt/Maps/levels.json'
    if old.exists(): levels = json.loads(old.read_text())
    for n, r in report['levels'].items():
        if 'error' in r or r.get('stage') != 'gameplay': continue
        d = DATA[n]
        levels[n] = dict(level=d['level'], title=d['title'], map=f'{LEVEL_DIR}/{n}', overview_texture=f'{MINIMAP_DIR}/T_{n}_Overview',
                         map_world_center_cm=[0, 0, 0], map_world_span_cm=d['span'] * 100, north='+X', east='+Y',
                         player_start_cm=[d['start'][0] * 100, d['start'][1] * 100], play_half_size_cm=d['half'] * 100,
                         outline_cm=[[round(x * 100), round(y * 100)] for x, y in d['outline']],
                         spawn_points=len(r.get('spawn_points', [])), high_points=sum(1 for c in r.get('cover_points', []) if c['high']),
                         low_points=sum(1 for c in r.get('cover_points', []) if not c['high']), notes=d['notes'])
    old.write_text(json.dumps(dict(sorted(levels.items(), key=lambda kv: kv[1]['level'])), indent=1))


def build_geometry_stage(n, tpl):
    d = DATA[n]; path = f'{LEVEL_DIR}/{n}'
    if u.EditorAssetLibrary.does_asset_exist(path): les.load_level(path)
    else: les.new_level(path, False)
    build_geometry(d, tpl)
    if not les.save_current_level(): raise RuntimeError(f'save failed for {path}')
    return dict(stage='geometry', items=len(d['items']), actors=len(all_actors()))


def build_gameplay_stage(n):
    """Runs with the level opened as the editor's startup map (navigation is locked for levels loaded mid-frame)."""
    d = DATA[n]
    for a in all_actors():
        lab = a.get_actor_label()
        if lab.startswith(n + '_') or isinstance(a, (u.RecastNavMesh,)): actors.destroy_actor(a)
    t0 = time.monotonic()
    u.SystemLibrary.execute_console_command(world(), 'BUILDPATHS')      # blocking AI-path (navmesh) build
    r = dict(stage='gameplay', nav_build_s=round(time.monotonic() - t0, 1))
    if not all(navs()): raise RuntimeError('no Standard/Tank RecastNavMesh after BUILDPATHS')
    # Per-level nav tuning (these levels' own RecastNavMesh actors; DefaultEngine.ini is untouched): step height
    # 45 cm = the characters' MaxStepHeight. At the 35 cm default, Recast's ledge test on 30-33 deg stairs
    # (19 cm cells, 10 cm cell height) sits on the climb limit, and some placements came out as a ledge.
    for nv in navs():
        new = []                                  # fresh structs: edits to the returned copies don't stick
        for prm in nv.get_editor_property('nav_mesh_resolution_params'):
            q = u.NavMeshResolutionParam()
            q.set_editor_property('cell_size', prm.get_editor_property('cell_size'))
            q.set_editor_property('cell_height', prm.get_editor_property('cell_height'))
            q.set_editor_property('agent_max_step_height', NAV_STEP_CM)
            new.append(q)
        nv.set_editor_property('nav_mesh_resolution_params', new)
    u.SystemLibrary.execute_console_command(world(), 'BUILDPATHS')
    r['nav_step_cm'] = [round(nv.get_editor_property('nav_mesh_resolution_params')[1].get_editor_property('agent_max_step_height')) for nv in navs()]
    r.update(place_gameplay(d))
    if not SKIP_BAKE: r['overview'] = bake_overview(d)
    if not les.save_current_level(): raise RuntimeError('save after gameplay failed')
    r['actors'] = len(all_actors()); r['items'] = len(d['items'])
    return r


def main():
    stage = os.environ.get('MAPS_STAGE', 'geometry')
    if OUT.exists():
        try: report['levels'] = json.loads(OUT.read_text()).get('levels', {})
        except Exception: pass
    if stage == 'geometry':
        try:
            tpl = capture_newmap_lighting()
        except Exception:
            report['levels']['setup'] = dict(error=traceback.format_exc()); tpl = None
        for n in (QUEUE if tpl else []):
            try: report['levels'][n] = build_geometry_stage(n, tpl)
            except Exception: report['levels'][n] = dict(error=traceback.format_exc())
            OUT.write_text(json.dumps(report, indent=1, default=str))
    else:
        n = world().get_outermost().get_name().split('/')[-1]
        try: report['levels'][n] = build_gameplay_stage(n)
        except Exception: report['levels'][n] = dict(error=traceback.format_exc())
    OUT.write_text(json.dumps(report, indent=1, default=str))
    write_levels_json()
    u.SystemLibrary.quit_editor()


main()

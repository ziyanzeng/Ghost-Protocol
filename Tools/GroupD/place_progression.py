"""Place buy-to-open progression barriers in /Game/map/NewMap.

* Every open exterior doorway (DoorOpen / Storefront kit pieces) is boarded and joins the
  zone of the building interior behind it. Buying any door of a building opens all of them.
* Each fenced vacant lot gets one or two purchasable hoarding panels.
* The collapsed-El debris piles become individual "clear debris" gates.
* Navigation switches to Dynamic generation so opened hoardings/debris re-carve the navmesh.
* Spawn points inside a gated zone move into that zone (spawned only after it is bought);
  street spawns stay. Editor path checks are reported only (debug nav in playtest).

Re-running replaces only GP_Barrier_* actors and is idempotent for spawn points.
Run in the editor with NewMap open: py "<project>/Tools/GroupD/place_progression.py"
Result: Saved/GroupD/progression-placement.json
"""
if not globals().get('ENABLE_LEGACY_AREA_UNLOCK', False):
    raise RuntimeError('Area unlock is retired for the six-map campaign. Set ENABLE_LEGACY_AREA_UNLOCK explicitly only when restoring the legacy feature.')

import json, math, random, time
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
OUT = ROOT / 'Saved/GroupD/progression-placement.json'
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.unlink(missing_ok=True)
BARRIER = '/Game/GroupD/Progression/BP_ProgressionBarrier.BP_ProgressionBarrier_C'
SPAWN = '/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C'
MAP = '/Game/map/NewMap'

# zone id: (label, cost, floor actors whose bounds define the interior)
BUILDINGS = {
    'pawn': ('PAWN SHOP', 500, ['GR_Pawn_Floor', 'GR_Pawn_Floor2']),
    'diner': ('DINER', 500, ['GR_Diner_Floor']),
    'hotel': ('HOTEL', 750, ['GR_Hotel_Lobby']),
    'apothecary': ('APOTHECARY', 750, ['GR_Apothecary_Floor']),
    'precinct': ('PRECINCT', 750, ['GR_Precinct_Floor']),
    'flatiron': ('FLATIRON', 750, ['GR_Flatiron_Floor']),
    'gun': ('GUN SHOP', 1000, ['GR_Gun_Floor']),
    'exchange': ('EXCHANGE', 1250, ['GR_Exchange_Hall']),
    'lodge': ('LODGE', 1250, ['GR_Lodge_Floor']),
}
LOTS = {
    'lot_w': ('VACANT LOT', 300, ['GR_Lot_W'], ['AS_Street_Hoarding_4m_A_009']),
    'lot_e': ('VACANT LOT', 400, ['GR_Lot_E'], ['AS_Street_Hoarding_4m_A_005', 'AS_Street_Hoarding_4m_A_002']),
    'lot_e2': ('VACANT LOT', 400, ['GR_Lot_E2'], ['AS_Street_Hoarding_4m_A_012']),
    'lot_e3': ('VACANT LOT', 400, ['GR_Lot_E3'], ['AS_Street_Hoarding_4m_A_015']),
}
DEBRIS_COST = 600
DOOR_KINDS = ('DoorOpen', 'Storefront_Entry', 'Storefront_Door')
ZONE_SPAWNS = 3

actors_ss = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_ss = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_ss = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
NAV = unreal.NavigationSystemV1


def rect_of(names, by_label):
    xs, ys, zs = [], [], []
    for n in names:
        o, e = by_label[n].get_actor_bounds(False)
        xs += [o.x - e.x, o.x + e.x]; ys += [o.y - e.y, o.y + e.y]; zs += [o.z - e.z]
    return (min(xs), max(xs), min(ys), max(ys), min(zs))


def inside(rect, p, pad=0.0):
    return rect[0] - pad <= p.x <= rect[1] + pad and rect[2] - pad <= p.y <= rect[3] + pad


def rect_distance(rect, p):
    dx = max(rect[0] - p.x, 0, p.x - rect[1]); dy = max(rect[2] - p.y, 0, p.y - rect[3])
    return math.hypot(dx, dy)


def spawn_barrier(label, location, yaw, **props):
    a = actors_ss.spawn_actor_from_class(unreal.load_class(None, BARRIER), location, unreal.Rotator(yaw=yaw))
    a.set_actor_label(label)
    a.set_folder_path('Gameplay/Progression')
    for k, v in props.items():
        a.set_editor_property(k, v)
    return a


def text_height(a, z):
    for c in a.get_components_by_class(unreal.TextRenderComponent):
        loc = c.get_editor_property('relative_location'); loc.z = z
        c.set_editor_property('relative_location', loc)


def place():
    world = editor_ss.get_editor_world()
    for a in list(actors_ss.get_all_level_actors()):
        if a.get_actor_label().startswith('GP_Barrier_'):
            actors_ss.destroy_actor(a)
    all_actors = actors_ss.get_all_level_actors()
    by_label = {a.get_actor_label(): a for a in all_actors}
    report = dict(doors=[], skipped_doors=[], lots=[], debris=[], zones={})
    zone_rects = {}
    for zid, (label, cost, floors) in BUILDINGS.items():
        zone_rects[zid] = rect_of(floors, by_label)
    for zid, (label, cost, floors, panels) in LOTS.items():
        zone_rects[zid] = rect_of(floors, by_label)

    # --- building doors
    count = 0
    for a in all_actors:
        if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.static_mesh:
            continue
        mesh = a.static_mesh_component.static_mesh.get_name()
        if not any(k in mesh for k in DOOR_KINDS):
            continue
        o, e = a.get_actor_bounds(False)
        base = a.get_actor_location()
        yaw = a.get_actor_rotation().yaw
        best = min(BUILDINGS, key=lambda z: rect_distance(zone_rects[z], o))
        if rect_distance(zone_rects[best], o) > 300:
            report['skipped_doors'].append(dict(actor=a.get_actor_label(), at=[round(o.x), round(o.y), round(base.z)]))
            continue
        label, cost, _ = BUILDINGS[best]
        count += 1
        b = spawn_barrier(f'GP_Barrier_{best}_{count:02}', unreal.Vector(o.x, o.y, base.z), yaw,
                          Cost=cost, ZoneId=best, ZoneLabel=label, UseBlocker=True, InteractRadius=260.0)
        if 'Storefront' in mesh:
            for c in b.get_components_by_class(unreal.StaticMeshComponent):
                if c.get_name().startswith('Boards'):
                    c.set_editor_property('relative_scale3d', unreal.Vector(1.35, 1.0, 1.0))
        report['doors'].append(dict(barrier=b.get_actor_label(), door=a.get_actor_label(), mesh=mesh, zone=best, at=[round(o.x), round(o.y), round(base.z)]))

    # --- hoarding gates on fenced lots
    for zid, (label, cost, floors, panels) in LOTS.items():
        for i, name in enumerate(panels):
            panel = by_label[name]
            o, e = panel.get_actor_bounds(False)
            b = spawn_barrier(f'GP_Barrier_{zid}_{i + 1:02}', unreal.Vector(o.x, o.y, panel.get_actor_location().z),
                              panel.get_actor_rotation().yaw, Cost=cost, ZoneId=zid, ZoneLabel=label,
                              UseBlocker=False, InteractRadius=300.0, LinkedActors=[panel])
            text_height(b, 300)
            report['lots'].append(dict(barrier=b.get_actor_label(), panel=name, zone=zid))

    # --- debris piles across the collapsed El track (each its own gate)
    debris = sorted([a for a in all_actors if a.get_actor_label().startswith('AS_Prop_DebrisBlocker_A')], key=lambda a: a.get_actor_label())
    for i, d in enumerate(debris):
        o, e = d.get_actor_bounds(False)
        b = spawn_barrier(f'GP_Barrier_debris_{i + 1:02}', unreal.Vector(o.x, o.y, d.get_actor_location().z),
                          d.get_actor_rotation().yaw, Cost=DEBRIS_COST, ZoneId='', ZoneLabel='CLEAR DEBRIS',
                          UseBlocker=False, InteractRadius=max(e.x, e.y) + 200.0, LinkedActors=[d])
        text_height(b, 330)
        report['debris'].append(dict(barrier=b.get_actor_label(), debris=d.get_actor_label()))

    for a in actors_ss.get_all_level_actors():
        if isinstance(a, unreal.RecastNavMesh):
            a.set_editor_property('runtime_generation', unreal.RuntimeGenerationType.DYNAMIC)
    return report, zone_rects


def assign_spawns(report, zone_rects):
    """Spawn points inside a gated zone move into that zone; street spawns stay."""
    world = editor_ss.get_editor_world()
    all_actors = actors_ss.get_all_level_actors()
    navs = [a for a in all_actors if isinstance(a, unreal.RecastNavMesh)]
    standard = next(n for n in navs if abs(n.get_editor_property('agent_radius') - 34) < .1)
    start = next(a for a in all_actors if isinstance(a, unreal.PlayerStart)).get_actor_location()
    origin = NAV.project_point_to_navigation(world, start, standard, None, unreal.Vector(200, 200, 500))
    assert origin is not None, 'PlayerStart is not on the navmesh'

    def reachable(p):
        path = NAV.find_path_to_location_synchronously(world, origin, p, None)
        return path is not None and len(path.path_points) > 1 and not path.is_partial()

    barriers = [a for a in all_actors if a.get_actor_label().startswith('GP_Barrier_')]
    first_of_zone = {}
    for b in barriers:
        z = b.get_editor_property('ZoneId')
        if z and z not in first_of_zone:
            first_of_zone[z] = b
    zone_points = {z: [] for z in first_of_zone}
    kept, moved, removed = 0, [], []
    for sp in [a for a in all_actors if a.get_actor_label().startswith('NewMap_Spawn_')]:
        p = sp.get_actor_location()
        zone = next((z for z, r in zone_rects.items() if inside(r, p, 50) and z in zone_points), None)
        if not zone:
            kept += 1
            if not reachable(p):
                removed.append([sp.get_actor_label(), [round(p.x), round(p.y), round(p.z)]])
            continue
        zone_points[zone].append(p); moved.append([sp.get_actor_label(), zone])
        actors_ss.destroy_actor(sp)

    # Top up each zone to ZONE_SPAWNS points sampled from the navmesh inside it.
    random.seed(415)
    for z, rect in zone_rects.items():
        if z not in zone_points:
            continue
        c = unreal.Vector((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2, rect[4] + 50)
        radius = math.hypot(rect[1] - rect[0], rect[3] - rect[2]) / 2
        tries = 0
        while len(zone_points[z]) < ZONE_SPAWNS and tries < 400:
            tries += 1
            p = NAV.get_random_location_in_navigable_radius(world, c, radius, standard)
            if p is None or not inside(rect, p, -60) or abs(p.z - rect[4]) > 150:
                continue
            if all((p - q).length() > 300 for q in zone_points[z]):
                zone_points[z].append(p + unreal.Vector(0, 0, 20))
        first_of_zone[z].set_editor_property('ZoneSpawnLocations', zone_points[z])
        report['zones'][z] = dict(label=first_of_zone[z].get_editor_property('ZoneLabel'), spawn_points=len(zone_points[z]),
                                 barriers=sum(1 for b in barriers if b.get_editor_property('ZoneId') == z))
    report.update(street_spawns_kept=kept, spawns_moved_to_zones=moved, street_spawns_unreachable_in_editor=removed)
    return report


world = editor_ss.get_editor_world()
assert world.get_outermost().get_name() == MAP, 'Open NewMap first'
state = dict(stage='place', t=time.monotonic())
REPORT = {}


def tick(dt):
    try:
        if state['stage'] == 'place':
            REPORT['r'], REPORT['rects'] = place()
            unreal.SystemLibrary.execute_console_command(world, 'RebuildNavigation')
            state.update(stage='wait', t=time.monotonic())
            return
        if state['stage'] == 'wait':
            if time.monotonic() - state['t'] < 3 or NAV.is_navigation_being_built_or_locked(world):
                return
            report = assign_spawns(REPORT['r'], REPORT['rects'])
            assert level_ss.save_current_level()
            OUT.write_text(json.dumps(report, indent=1))
            unreal.unregister_slate_post_tick_callback(handle)
    except Exception:
        import traceback
        OUT.write_text(json.dumps(dict(error=traceback.format_exc()), indent=1))
        unreal.unregister_slate_post_tick_callback(handle)


handle = unreal.register_slate_post_tick_callback(tick)

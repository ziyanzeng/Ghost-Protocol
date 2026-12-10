"""Read-only survey of NewMap and the player/kit metrics used to design new maps. Writes Saved/Maps/survey.json."""
import json, traceback
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve(); OUT = ROOT / 'Saved/Maps/survey.json'; OUT.parent.mkdir(parents=True, exist_ok=True)
def v(x): return [round(x.x, 1), round(x.y, 1), round(x.z, 1)]
def props(obj, names):
    r = {}
    for n in names:
        try:
            val = obj.get_editor_property(n)
            r[n] = v(val) if isinstance(val, u.Vector) else (str(val) if not isinstance(val, (int, float, bool, str)) else val)
        except Exception as e:
            r[n] = f'ERR {e}'
    return r
res = {}
try:
    for path in ['/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter']:
        cdo = u.get_default_object(u.load_class(None, path + '.' + path.split('/')[-1] + '_C'))
        mv = cdo.get_editor_property('character_movement'); cap = cdo.get_editor_property('capsule_component')
        res['player'] = props(mv, ['jump_z_velocity', 'gravity_scale', 'max_walk_speed', 'max_walk_speed_crouched', 'max_step_height', 'walkable_floor_angle', 'air_control', 'max_acceleration', 'braking_deceleration_walking'])
        res['player'].update(capsule_radius=cap.get_unscaled_capsule_radius(), capsule_half_height=cap.get_unscaled_capsule_half_height())
        res['player']['jump_max_count'] = cdo.get_editor_property('jump_max_count')
        for n in ['DashSpeed', 'SprintSpeed', 'SprintMultiplier', 'WalkSpeed']:
            try: res['player'][n] = cdo.get_editor_property(n)
            except Exception: pass
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    acts = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    meshes = {}; lo = [1e9] * 3; hi = [-1e9] * 3; classes = {}
    for a in acts:
        c = a.get_class().get_name(); classes[c] = classes.get(c, 0) + 1
        if isinstance(a, u.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            if sm:
                n = sm.get_name(); meshes[n] = meshes.get(n, 0) + 1
                if n.startswith('GR_') or n.startswith('SM_'):
                    o, e = a.get_actor_bounds(False)
                    for i, (oc, ec) in enumerate(zip(v(o), v(e))):
                        lo[i] = min(lo[i], oc - ec); hi[i] = max(hi[i], oc + ec)
    res['newmap'] = dict(actor_classes=classes, mesh_usage=meshes, bounds_lo=lo, bounds_hi=hi,
                         player_start=[v(a.get_actor_location()) for a in acts if isinstance(a, u.PlayerStart)])
    light = {}
    for a in acts:
        c = a.get_class().get_name()
        if c in ('DirectionalLight', 'SkyLight', 'ExponentialHeightFog', 'SkyAtmosphere', 'VolumetricCloud', 'PostProcessVolume', 'Note') or 'Light' in c:
            entry = dict(cls=c, label=a.get_actor_label(), loc=v(a.get_actor_location()), rot=[round(x, 1) for x in (a.get_actor_rotation().pitch, a.get_actor_rotation().yaw, a.get_actor_rotation().roll)])
            comp = a.get_component_by_class(u.LightComponentBase) if 'Light' in c else None
            if comp: entry.update(props(comp, ['intensity', 'light_color', 'temperature', 'use_temperature', 'atmosphere_sun_light', 'cast_shadows']))
            if c == 'ExponentialHeightFog': entry.update(props(a.get_component_by_class(u.ExponentialHeightFogComponent), ['fog_density', 'fog_height_falloff', 'fog_inscattering_luminance', 'volumetric_fog']))
            if c == 'SkyLight': entry.update(props(a.get_component_by_class(u.SkyLightComponent), ['real_time_capture', 'source_type', 'intensity']))
            light.setdefault(c, []).append(entry)
    res['lighting'] = light
    kit = {}
    for ad in u.EditorAssetLibrary.list_assets('/Game/map/ghostprotocolmap/StaticMeshes', recursive=False):
        sm = u.load_asset(ad)
        if isinstance(sm, u.StaticMesh):
            b = sm.get_bounding_box(); mats = [m.get_path_name() if m else None for m in [s.material_interface for s in sm.static_materials]]
            kit[sm.get_name()] = dict(size=[round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z)], min=v(b.min), mats=mats[:2])
    res['kit'] = kit
    m = u.load_asset('/Game/map/ghostprotocolmap/Materials/M_Ground_Asphalt')
    res['sample_material'] = dict(cls=m.get_class().get_name(), path=m.get_path_name())
    if isinstance(m, u.MaterialInstance): res['sample_material']['parent'] = m.get_editor_property('parent').get_path_name()
    try:
        exprs = u.MaterialEditingLibrary.get_num_material_expressions(m)
        res['sample_material']['expressions'] = exprs
        res['sample_material']['textures'] = [t.get_path_name() for t in u.MaterialEditingLibrary.get_used_textures(m)]
    except Exception as e: res['sample_material']['err'] = str(e)
except Exception:
    res['error'] = traceback.format_exc()
OUT.write_text(json.dumps(res, indent=1))
u.SystemLibrary.quit_editor()

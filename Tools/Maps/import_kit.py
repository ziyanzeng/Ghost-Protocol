"""Import SourceArt/Maps/Kit/GP_LevelKit.glb into /Game/map/LevelKit and set collision per kit_manifest.json.
Writes Saved/Maps/kit_ue.json (UE-space bounds of every mesh, used by build_levels.py)."""
import json, traceback
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve()
SRC = ROOT / 'SourceArt/Maps/Kit/GP_LevelKit.glb'
MAN = json.loads((ROOT / 'SourceArt/Maps/Kit/kit_manifest.json').read_text())['meshes']
DEST = '/Game/map/LevelKit'
OUT = ROOT / 'Saved/Maps/kit_ue.json'
res = {}
try:
    t = u.AssetImportTask()
    t.filename = str(SRC); t.destination_path = DEST; t.automated = True; t.save = False; t.replace_existing = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    res['imported'] = len(t.get_editor_property('imported_object_paths'))
    meshes = {}; other = []
    for ad in u.EditorAssetLibrary.list_assets(DEST, recursive=True):
        a = u.load_asset(ad)
        if isinstance(a, u.StaticMesh): meshes[a.get_name()] = a
        else: other.append(a.get_class().get_name())
    res['other_assets'] = {c: other.count(c) for c in set(other)}
    kit = {}
    for name, info in MAN.items():
        sm = meshes.get(name) or meshes.get('SM_' + name)
        if sm is None: kit[name] = None; continue
        body = sm.get_editor_property('body_setup')
        col = info['collision']
        if body:
            body.set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        nan = sm.get_editor_property('nanite_settings'); nan.enabled = False; sm.set_editor_property('nanite_settings', nan)
        b = sm.get_bounding_box()
        kit[name] = dict(path=sm.get_path_name(), min=[round(b.min.x, 1), round(b.min.y, 1), round(b.min.z, 1)],
                         max=[round(b.max.x, 1), round(b.max.y, 1), round(b.max.z, 1)], collision=col, role=info['role'], minimap=info['minimap'])
        u.EditorAssetLibrary.save_loaded_asset(sm, only_if_is_dirty=False)
    u.EditorAssetLibrary.save_directory(DEST, only_if_is_dirty=True, recursive=True)
    res['kit'] = kit
    res['missing'] = [k for k, v in kit.items() if v is None]
    res['manifest_vs_ue'] = {k: dict(blender_min=MAN[k]['min'], blender_max=MAN[k]['max'], ue=kit[k] and [kit[k]['min'], kit[k]['max']]) for k in ('K_Forklift', 'K_StairSteel_4', 'K_ShipHull')}
except Exception:
    res['error'] = traceback.format_exc()
OUT.write_text(json.dumps(res, indent=1))
u.SystemLibrary.quit_editor()

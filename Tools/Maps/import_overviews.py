"""Import SourceArt/Maps/Overviews/T_<map>_Overview.png as UI textures in /Game/map/Levels/Minimap
(same settings as a HUD canvas texture: UserInterface2D group, no mips, sRGB, clamp). Writes Saved/Maps/import_overviews.json."""
import json, traceback
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve(); DEST = '/Game/map/Levels/Minimap'
res = {}
try:
    tasks = []
    for png in sorted((ROOT / 'SourceArt/Maps/Overviews').glob('T_*_Overview.png')):
        t = u.AssetImportTask(); t.filename = str(png); t.destination_path = DEST; t.automated = True; t.replace_existing = True; t.save = False
        tasks.append(t)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        for p in t.get_editor_property('imported_object_paths'):
            tex = u.load_asset(p)
            if not isinstance(tex, u.Texture2D): continue
            tex.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property('srgb', True); tex.set_editor_property('never_stream', True)
            tex.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); tex.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
            u.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
            res[tex.get_name()] = dict(path=tex.get_path_name(), size=[tex.blueprint_get_size_x(), tex.blueprint_get_size_y()])
except Exception:
    res['error'] = traceback.format_exc()
(ROOT / 'Saved/Maps/import_overviews.json').write_text(json.dumps(res, indent=1))
u.SystemLibrary.quit_editor()

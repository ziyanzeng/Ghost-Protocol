from common import *
AT=u.AssetToolsHelpers.get_asset_tools();base='/Game/Alpha/Campaign/UI/Thumbnails';tasks=[]
for f in sorted((ROOT/'SourceArt/Weather/EnvironmentThumbnails').glob('*.png')):
 t=u.AssetImportTask();t.filename=str(f);t.destination_path=base;t.destination_name=f.stem;t.automated=True;t.save=True;t.replace_existing=True;tasks.append(t)
AT.import_asset_tasks(tasks)
for task in tasks:
 a=u.load_asset(base+'/'+task.destination_name)
 for name,value in [('lod_group',u.TextureGroup.TEXTUREGROUP_UI),('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS),('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON),('srgb',True),('never_stream',True)]:a.set_editor_property(name,value)
 u.EditorAssetLibrary.save_loaded_asset(a,False)
print('ENVIRONMENT_THUMBNAILS_IMPORTED',len(tasks))

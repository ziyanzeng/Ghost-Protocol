"""Import only Claude's approved runtime PNGs and copy table, never preview mockups."""
from common import *
import csv,hashlib
SRC=ROOT/'SourceArt/CampaignUI_v2';BASE='/Game/Alpha/Campaign/UI';AT=u.AssetToolsHelpers.get_asset_tools()
manifest=json.loads((SRC/'data/GP_UI_Manifest.json').read_text());records=[];tasks=[]
for row in manifest['assets']:
 file=SRC/row['file'];assert file.exists(),file
 name=row['name'].replace('@2x','_2x');dest=BASE+'/Art/'+str(Path(row['file']).parent.relative_to('runtime'));path=dest+'/'+name
 if not u.EditorAssetLibrary.does_asset_exist(path):
  t=u.AssetImportTask();t.filename=str(file);t.destination_path=dest;t.destination_name=name;t.automated=True;t.save=True;t.replace_existing=False;tasks.append(t)
 records.append(dict(name=name,package=path,source=row['file'],sha256=hashlib.sha256(file.read_bytes()).hexdigest(),mask='sRGB off' in row.get('color_space','') or any(x in name for x in ['HoldRing_AngleMask','Mask_Scanlines','Thumbnail_Mask'])))
if tasks:AT.import_asset_tasks(tasks)
for r in records:
 a=u.load_asset(r['package']);assert isinstance(a,u.Texture2D),r
 for n,vv in [('lod_group',u.TextureGroup.TEXTUREGROUP_UI),('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS),('compression_settings',u.TextureCompressionSettings.TC_MASKS if r['mask'] else u.TextureCompressionSettings.TC_EDITOR_ICON),('srgb',not r['mask']),('never_stream',True)]:a.set_editor_property(n,vv)
 u.EditorAssetLibrary.save_loaded_asset(a,False)
entries=[dict(key=e['Key'],text=e['SourceString']) for e in csv.DictReader((SRC/'data/GP_UI_Text_en.csv').open(encoding='utf-8-sig'))]
# User decisions after design handoff; all revised strings retain their unique IDs.
for e in entries:
 if e['key']=='Start.Controls.Row7.Action':e['text']='NEXT ROUND (SUPPLY)'
 if e['key']=='Start.Controls.Row7.Key':e['text']='HOLD F'
run('string_table',BASE+'/ST_CampaignEnglish',entries=entries,namespace='GhostProtocol.Campaign');u.EditorAssetLibrary.save_asset(BASE+'/ST_CampaignEnglish',False)
(SRC/'import-manifest.json').write_text(json.dumps(dict(assets=records,text_entries=len(entries),excluded=['design/screens','design/prototype','reference_only']),indent=2));(ROOT/'Saved/Campaign/ui-v2-import.json').write_text(json.dumps(dict(passed=True,textures=len(records),text_entries=len(entries)),indent=2));print('CAMPAIGN_UI_IMPORT_DONE',len(records))

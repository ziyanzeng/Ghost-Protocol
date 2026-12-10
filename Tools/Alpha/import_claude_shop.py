"""Import only approved runtime UI/audio and English String Table; keep provenance."""
import unreal as u,sys,csv,json,hashlib,shutil
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import run
SRC=Path('/private/tmp/ghost-claude-shop/GhostProtocol_ShopAudio_v1');BASE='/Game/Alpha/ShopV2';AT=u.AssetToolsHelpers.get_asset_tools();records=[]
for folder,ext,assetfolder in [('02_UI','png','UI'),('03_Audio','wav','Audio')]:
 tasks=[]
 for f in sorted((SRC/folder).rglob('*.'+ext)):
  dest=BASE+'/'+assetfolder+'/'+str(f.parent.relative_to(SRC/folder));path=dest+'/'+f.stem
  if not u.EditorAssetLibrary.does_asset_exist(path):
   t=u.AssetImportTask();t.filename=str(f);t.destination_path=dest;t.destination_name=f.stem;t.automated=True;t.save=True;t.replace_existing=False;tasks.append(t)
  records.append(dict(package=path,source=str(f.relative_to(SRC)),sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 if tasks:AT.import_asset_tasks(tasks)
for r in records:
 a=u.load_asset(r['package']);assert a,r
 if isinstance(a,u.Texture2D):
  a.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI);a.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS);a.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON);a.set_editor_property('srgb',True);a.set_editor_property('never_stream',True)
 elif isinstance(a,u.SoundWave):
  a.set_editor_property('sound_group',u.SoundGroup.SOUNDGROUP_EFFECTS)
 u.EditorAssetLibrary.save_loaded_asset(a,False)
entries=list(csv.DictReader((SRC/'03_Specs/ui_copy_en.csv').open(encoding='utf-8-sig')))
for e in entries:
 if e['key']=='Weapon.Shotgun.Desc':e['text']='Semi-auto shotgun. Close-range pellet spread.'
run('string_table',BASE+'/ST_ShopEnglish',entries=entries,namespace='GhostProtocol.Shop')
u.EditorAssetLibrary.save_asset(BASE+'/ST_ShopEnglish',False)
for name in ['UI','EnemyFootsteps','EnemyCombat']:
 a=u.load_asset(BASE+'/Audio/SC_'+name) or AT.create_asset('SC_'+name,BASE+'/Audio',u.SoundClass,u.SoundClassFactory())
 props=a.get_editor_property('properties');props.set_editor_property('volume',.6 if name=='UI' else 1.0 if name=='EnemyFootsteps' else .65);props.set_editor_property('is_ui_sound',name=='UI');a.set_editor_property('properties',props);u.EditorAssetLibrary.save_loaded_asset(a,False)
for name,radius in [('Footsteps',2500),('EnemyCombat',4000)]:
 a=u.load_asset(BASE+'/Audio/ATT_'+name) or AT.create_asset('ATT_'+name,BASE+'/Audio',u.SoundAttenuation,u.SoundAttenuationFactory())
 props=a.get_editor_property('attenuation');props.set_editor_property('attenuate',True);props.set_editor_property('spatialize',True);props.set_editor_property('attenuation_shape_extents',u.Vector(200 if name=='Footsteps' else 100,0,0));props.set_editor_property('falloff_distance',radius-(200 if name=='Footsteps' else 100));props.set_editor_property('enable_occlusion',True);props.set_editor_property('occlusion_volume_attenuation',.65 if name=='Footsteps' else .45);props.set_editor_property('occlusion_low_pass_filter_frequency',3000.);a.set_editor_property('attenuation',props);u.EditorAssetLibrary.save_loaded_asset(a,False)
for name,count in [('FootLight',6),('FootHeavy',4),('Combat',12),('UI',3)]:
 a=u.load_asset(BASE+'/Audio/CON_'+name) or AT.create_asset('CON_'+name,BASE+'/Audio',u.SoundConcurrency,u.SoundConcurrencyFactory())
 props=a.get_editor_property('concurrency');props.set_editor_property('max_count',count);props.set_editor_property('resolution_rule',u.MaxConcurrentResolutionRule.STOP_QUIETEST);a.set_editor_property('concurrency',props);u.EditorAssetLibrary.save_loaded_asset(a,False)
for r in records:
 a=u.load_asset(r['package'])
 if isinstance(a,u.SoundWave):
  name='UI' if '/UI/' in r['package'] else 'EnemyFootsteps' if 'Footstep' in r['package'] else 'EnemyCombat'
  a.set_editor_property('sound_class_object',u.load_asset(BASE+'/Audio/SC_'+name));u.EditorAssetLibrary.save_loaded_asset(a,False)
archive=ROOT/'SourceArt/ShopAudio';archive.mkdir(parents=True,exist_ok=True)
for rel in ['03_Specs/ui_copy_en.csv','03_Specs/asset_manifest.csv','03_Specs/audio_event_map.csv','03_Specs/README_Integration_zh.md','04_Source/third_party/KayLousberg_2DGuns_CC0/LICENSE.txt']:
 shutil.copy2(SRC/rel,archive/Path(rel).name)
(archive/'runtime-import-manifest.json').write_text(json.dumps(dict(assets=records,string_table_keys=len(entries),excluded='Preview images and preview_bg_placeholder.svg are reference only.'),indent=2))
(ROOT/'Saved/Presentation/claude-import.json').write_text(json.dumps(dict(textures=sum('/UI/' in r['package'] for r in records),sounds=sum('/Audio/' in r['package'] for r in records),string_table_keys=len(entries)),indent=2))

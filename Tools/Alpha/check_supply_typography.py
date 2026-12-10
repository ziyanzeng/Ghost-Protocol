"""Verify every concrete text style instance and a local-only font-size edit."""
import unreal as u,json
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation';OUT.mkdir(parents=True,exist_ok=True)
manifest=json.loads((ROOT/'Tools/Alpha/supply_typography.json').read_text());world=u.EditorLevelLibrary.get_game_world();pc=u.GameplayStatics.get_player_controller(world,0);ui=pc.get_editor_property('AlphaShop').get_editor_property('SupplyV2');results=[]
def check(n,b,actual=None):results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
def widget(path):
 if '.' in path:
  owner,name=path.split('.');return ui.get_editor_property(owner).get_editor_property(name)
 return ui.get_editor_property(path)
styles={p:s for p,s in manifest['styles'].items() if not p.startswith('Drag.')}
check('All text positions refer to separate editable style assets',len({s['asset'] for s in styles.values()})==len(styles),len(styles))
before={}
for path,spec in styles.items():
 w=widget(path);font=w.get_editor_property('font');before[path]=font.size
 check(path+' uses its own configured font size',abs(font.size-spec['size'])<.01,dict(size=font.size,asset=spec['asset']))
 check(path+' uses regular type and no heavy outline',str(font.typeface_font_name)=='Regular' and font.outline_settings.outline_size==0)
root_style=ui.get_editor_property('TextStyle_Title');saved=root_style.get_editor_property('Font');saved_size=saved.size;changed=root_style.get_editor_property('Font');changed.set_editor_property('size',saved_size+3)
try:
 root_style.set_editor_property('Font',changed,u.PropertyAccessChangeNotifyMode.NEVER);ui.call_method('ApplySupplyTypography')
 changed_paths=[p for p,v in before.items() if widget(p).get_editor_property('font').size!=v]
 check('Changing Title instance affects only Title',changed_paths==['Title'],changed_paths)
finally:
 saved.set_editor_property('size',saved_size);root_style.set_editor_property('Font',saved,u.PropertyAccessChangeNotifyMode.NEVER);ui.call_method('ApplySupplyTypography')
check('Style isolation fixture restores every original size',all(widget(p).get_editor_property('font').size==v for p,v in before.items()))
for source,names in [('Vitals',['Health','Walk','Sprint','Regen','KillHeal','DoubleJump']),('Combat',['Damage','FireRate','Reload','Recoil','Ricochet','Pierce'])]:
 lines=str(widget(source).get_text()).splitlines()
 check(source+' telemetry has six independent rows with actual current values',all(str(widget('Stat'+n).get_text())==lines[i] for i,n in enumerate(names)))
 check(source+' old paragraph is collapsed',widget(source).get_visibility()==u.SlateVisibility.COLLAPSED)
(OUT/'supply-typography-runtime.json').write_text(json.dumps(dict(passed=all(r['passed'] for r in results),fixture='Live native UMG instances; one style edited in memory then restored, with all other text sizes checked for isolation.',results=results),indent=2))

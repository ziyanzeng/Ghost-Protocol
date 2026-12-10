"""A distinct editable DataAsset style instance for every supply-terminal text."""
from shop_common import *
from blueprint_patches import append,save
STYLE=F+'/Typography/BP_SupplyTextStyle';FONT='/Script/SlateCore.SlateFontInfo';SCOLOR='/Script/SlateCore.SlateColor'
run('create',STYLE,parent='/Script/Engine.PrimaryDataAsset')
font_literal="(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size=14,LetterSpacing=0)"
for n,t,v,sub in [('Font','struct',font_literal,FONT),('LineHeight','float',1.08,''),('Color','struct','(SpecifiedColor='+WHITE+',ColorUseRule=UseColor_Specified)',SCOLOR),('ShadowOffset','struct','(X=0,Y=0)','/Script/CoreUObject.Vector2D')]:var(STYLE,n,t,v,sub)
safe_save(STYLE)
# Split telemetry rows so adjusting one statistic cannot resize its neighbours.
rows=['Health','Walk','Sprint','Regen','KillHeal','DoubleJump','Damage','FireRate','Reload','Recoil','Ricochet','Pierce']
widgets=[]
for i,name in enumerate(rows):widgets.append(label('Stat'+name,1000+(i//6)*274,611+(i%6)*26,270,25,'',13,WHITE))
widgets += [label('Vitals',0,0,1,1,'',13),label('Combat',0,0,1,1,'',13)]
for w in widgets[-2:]:w['props']['Visibility']='Collapsed'
run('widget',SHOP,widgets=widgets)
signature(SHOP,'RefreshTelemetryRows');g=Graph(SHOP,'RefreshTelemetryRows')
for source,group in [('Vitals',rows[:6]),('Combat',rows[6:])]:
 lines=g.pure(STR,'ParseIntoArray',SourceString=g.pure(TXT,'Conv_TextToString',InText=g.pure(TB,'GetText',self=g.get(source))),Delimiter='\n',CullEmptyStrings=False)
 for i,name in enumerate(group):text(g,'Stat'+name,at(g,lines,i))
g.build()
if not any(n.get('function')=='RefreshTelemetryRows' for n in inspect_graph(SHOP,'RefreshTerminal')['nodes']):append(SHOP,'RefreshTerminal',lambda g:g.call('RefreshTelemetryRows'))
# Each full path receives its OWN DataAsset, including repeated card/slot instances.
specs={}
def add(path,size,color=WHITE,line=1.08):specs[path]=dict(size=size,typeface='Regular',letter_spacing=0,line_height=line,color=color)
for name,size,c in [('Title',24,BLUE),('Stage',14,MUTED),('Balance',21,ORANGE),('EquipmentTitle',17,BLUE),('StatsTitle',16,BLUE),('Message',16,BLUE),('Hint',13,MUTED),('CloseText',15,BLUE),('WeaponsTabText',16,BLUE),('UpgradesTabText',16,BLUE),('Vitals',13,WHITE),('Combat',13,WHITE)]:add(name,size,c)
for name in rows:add('Stat'+name,13)
for i in range(4):
 for name,size,c in [('Name',18,BLUE),('Badge',12,MUTED),('Description',13,MUTED),('Cost',16,ORANGE),('BuyText',15,BLUE),('Equip1Text',14,BLUE),('Equip2Text',14,BLUE)]:add(f'WeaponCard{i}.{name}',size,c,1.1)
for i in range(10):
 for name,size,c in [('Name',15,BLUE),('Level',12,MUTED),('Description',12.5,MUTED),('Cost',14,ORANGE),('BuyText',14,BLUE)]:add(f'UpgradeCard{i}.{name}',size,c,1.08)
for i in [1,2]:
 for name,size,c in [('SlotLabel',14,BLUE),('Name',18,WHITE),('Ammo',15,WHITE),('Damage',13,BLUE),('Detail',12,MUTED),('DropHint',12,BLUE)]:add(f'Slot{i}.{name}',size,c,1.08)
add('Drag.Name',14,BLUE)
factory=u.DataAssetFactory();factory.set_editor_property('data_asset_class',u.load_class(None,cls(STYLE)))
assets={}
for path,spec in specs.items():
 name='TS_'+path.replace('.','_');asset_path=F+'/Typography/Instances/'+name
 asset=u.load_asset(asset_path);created=asset is None
 if created:asset=u.AssetToolsHelpers.get_asset_tools().create_asset(name,F+'/Typography/Instances',u.DataAsset,factory)
 assert asset,asset_path
 if created:
  info=u.SlateFontInfo();info.set_editor_property('font_object',u.load_asset('/Engine/EngineFonts/Roboto'));info.set_editor_property('typeface_font_name',spec['typeface']);info.set_editor_property('size',spec['size']);info.set_editor_property('letter_spacing',spec['letter_spacing'])
  asset.set_editor_property('Font',info);asset.set_editor_property('LineHeight',spec['line_height'])
  # Parse color with native property import through the Blueprint style default.
  rgba={k:float(v) for k,v in (q.split('=') for q in spec['color'].strip('()').split(','))}
  asset.set_editor_property('Color',u.SlateColor(specified_color=u.LinearColor(rgba['R'],rgba['G'],rgba['B'],rgba['A'])))
  asset.set_editor_property('ShadowOffset',u.Vector2D(0,0));u.EditorAssetLibrary.save_loaded_asset(asset,False)
 assets[path]=asset_path
 actual=asset.get_editor_property('Font');spec.update(size=actual.size,typeface=str(actual.typeface_font_name),letter_spacing=actual.letter_spacing,line_height=asset.get_editor_property('LineHeight'))

def apply(g,widget,style):
 g.do(TB,'SetFont',self=widget,InFontInfo=g.get('Font',style,cls(STYLE)))
 g.do(TB,'SetColorAndOpacity',self=widget,InColorAndOpacity=g.get('Color',style,cls(STYLE)))
 g.set('LineHeightPercentage',g.get('LineHeight',style,cls(STYLE)),widget,'/Script/UMG.TextLayoutWidget')
 g.do(TB,'SetShadowOffset',self=widget,InShadowOffset=g.get('ShadowOffset',style,cls(STYLE)))
signature(SHOP,'ApplySupplyTypography');g=Graph(SHOP,'ApplySupplyTypography')
for path,asset in assets.items():
 if path.startswith('Drag.'):continue
 param_name='TextStyle_'+path.replace('.','_');var(SHOP,param_name,'object',asset,cls(STYLE));run('defaults',SHOP,props={param_name:asset})
 if '.' in path:
  owner,name=path.split('.');owner_cls=CARD if owner.startswith('WeaponCard') else UP if owner.startswith('UpgradeCard') else SLOT
  widget=g.get(name,g.get(owner),cls(owner_cls))
 else:widget=g.get(path)
 apply(g,widget,g.get(param_name))
g.build()
if not any(n.get('function')=='ApplySupplyTypography' for n in inspect_graph(SHOP,'InitializeTerminal')['nodes']):append(SHOP,'InitializeTerminal',lambda g:g.call('ApplySupplyTypography'))
var(GHOST,'TextStyle_Name','object',assets['Drag.Name'],cls(STYLE));run('defaults',GHOST,props={'TextStyle_Name':assets['Drag.Name']});signature(GHOST,'ApplyDragTypography');g=Graph(GHOST,'ApplyDragTypography');apply(g,g.get('Name'),g.get('TextStyle_Name'));g.build()
if not any(n.get('function')=='ApplyDragTypography' for n in inspect_graph(GHOST,'Configure')['nodes']):append(GHOST,'Configure',lambda g:g.call('ApplyDragTypography'))
for a in [SHOP,GHOST,STYLE]:safe_save(a)
manifest=dict(style_class=STYLE,independent_instances=len(assets),styles={p:dict(asset=assets[p],**v) for p,v in specs.items()})
(ROOT/'Tools/Alpha/supply_typography.json').write_text(json.dumps(manifest,indent=2))
(ROOT/'Saved/Presentation/supply-typography-authoring.json').write_text(json.dumps(dict(**manifest,compilation={a:run('compile',a) for a in [SHOP,GHOST,STYLE]}),indent=2))

from common import *
from shop_common import body,label,box,button
MATERIAL='/Game/Alpha/Campaign/M_CenterTileDissolve'
m=u.load_asset(MATERIAL) or u.AssetToolsHelpers.get_asset_tools().create_asset('M_CenterTileDissolve','/Game/Alpha/Campaign',u.Material,u.MaterialFactoryNew())
lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m);m.set_editor_property('material_domain',u.MaterialDomain.MD_UI);m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
uv=lib.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-600,0);custom=lib.create_material_expression(m,u.MaterialExpressionCustom,-150,0);custom.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
inputs=[]
for name in ['UV','Progress','Aspect']:
 item=u.CustomInput();item.set_editor_property('input_name',name);inputs.append(item)
custom.set_editor_property('inputs',inputs);custom.set_editor_property('code','''
float2 grid=float2(44,max(18,round(44/max(Aspect,0.5))));
float2 tile=floor(UV*grid);
float2 center=(tile+0.5)/grid-0.5;
float distance=length(center*float2(Aspect,1))/length(float2(Aspect,1)*0.5);
float noise=frac(sin(dot(tile,float2(127.1,311.7)))*43758.5453);
float threshold=saturate(distance*0.78+noise*0.20+0.01);
return Progress>=0.999?1:(Progress<=0?0:step(threshold,Progress));
''');lib.connect_material_expressions(uv,'',custom,'UV')
for i,(name,value) in enumerate([('Progress',0),('Aspect',1.777778)]):
 e=lib.create_material_expression(m,u.MaterialExpressionScalarParameter,-600,180+i*150);e.set_editor_property('parameter_name',name);e.set_editor_property('default_value',value);lib.connect_material_expressions(e,'',custom,name)
black=lib.create_material_expression(m,u.MaterialExpressionConstant3Vector,-150,330);black.set_editor_property('constant',u.LinearColor(.0002,.0005,.001,1));lib.connect_material_property(black,'',u.MaterialProperty.MP_EMISSIVE_COLOR);lib.connect_material_property(custom,'',u.MaterialProperty.MP_OPACITY);lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
run('create',SCREEN,parent=USER)
v(SCREEN,'TileMaterial','object','None','/Script/Engine.MaterialInstanceDynamic')
widgets=[dict(name='Tiles',**{'class':'/Script/UMG.Image'},x=0,y=0,w=0,h=0,props={'Visibility':'HitTestInvisible'},slot_props={'LayoutData':'(Offsets=(Left=0,Top=0,Right=0,Bottom=0),Anchors=(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1)))'})]+body(1600,900,True)
widgets += [box('Accent',190,260,3,330,'(R=.12,G=.55,B=1,A=.85)'),label('Kicker',225,260,1100,28,'// GHOST PROTOCOL : SECURE ENVIRONMENT LINK',16),label('Title',225,305,1180,55,'ENVIRONMENT TRANSFER',34),label('Terminal',225,390,1180,160,'',18),box('ProgressTrack',225,580,1120,2,'(R=.02,G=.12,B=.2,A=1)'),box('ProgressFill',225,580,1120,2,'(R=.12,G=.60,B=1,A=1)'),label('ProgressLabel',225,600,1120,30,'',14),label('Footer',225,750,1180,38,'',16)]+button('Deploy',225,650,280,58,'RE-ENTER SIMULATION')
for w in widgets:
 if w.get('class')==TB:
  size={'Kicker':14,'Title':34,'Terminal':18,'ProgressLabel':13,'Footer':15,'DeployText':16}[w['name']]
  font=f'(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size={size},LetterSpacing=0)';w['props']['Font']=font;w['props']['ShadowOffset']='(X=0,Y=0)';v(SCREEN,'Font'+w['name'],'struct',font,'/Script/SlateCore.SlateFontInfo')
run('widget',SCREEN,widgets=widgets)
signature(SCREEN,'InitializeScreen');g=Graph(SCREEN,'InitializeScreen');g.do('/Script/UMG.Image','SetBrushFromMaterial',self=g.get('Tiles'),Material=MATERIAL);g.set('TileMaterial',g.do('/Script/UMG.Image','GetDynamicMaterial',self=g.get('Tiles')))
for name in ['Kicker','Title','Terminal','ProgressLabel','Footer','DeployText']:g.do(TB,'SetFont',self=g.get(name),InFontInfo=g.get('Font'+name))
g.build()
signature(SCREEN,'DisplayScreen',[param('Mode','int'),param('TileProgress','float'),param('LoadingProgress','float'),param('Heading','string'),param('Commands','string'),param('Detail','string')])
g=Graph(SCREEN,'DisplayScreen');mid=g.get('TileMaterial')
g.do('/Script/Engine.MaterialInstanceDynamic','SetScalarParameterValue',self=mid,ParameterName='Progress',Value=g.inp('TileProgress'))
size=g.pure('/Script/UMG.WidgetLayoutLibrary','GetViewportSize');xy=g.pure(MATH,'BreakVector2D',InVec=size)
g.do('/Script/Engine.MaterialInstanceDynamic','SetScalarParameterValue',self=mid,ParameterName='Aspect',Value=div(g,xy.out('X'),g.pure(MATH,'FMax',A=1,B=xy.out('Y'))))
for name,inp in [('Title','Heading'),('Terminal','Commands'),('Footer','Detail')]:g.do(TB,'SetText',self=g.get(name),InText=g.pure(TXT,'Conv_StringToText',InString=g.inp(inp)))
show= either(g,eq(g,g.inp('Mode'),1),either(g,eq(g,g.inp('Mode'),5),eq(g,g.inp('Mode'),6)))
g.if_(show,lambda:g.do(WT,'SetVisibility',self=g.get('Fit'),InVisibility='SelfHitTestInvisible'),lambda:g.do(WT,'SetVisibility',self=g.get('Fit'),InVisibility='Collapsed'))
g.if_(eq(g,g.inp('Mode'),6),lambda:g.do(WT,'SetVisibility',self=g.get('Deploy'),InVisibility='Visible'),lambda:g.do(WT,'SetVisibility',self=g.get('Deploy'),InVisibility='Collapsed'))
g.do(WT,'SetRenderScale',self=g.get('ProgressFill'),Scale=g.pure(MATH,'MakeVector2D',X=g.inp('LoadingProgress'),Y=1))
status=cat(g,'ENVIRONMENT LINK  /  ',cat(g,num(g,g.pure(MATH,'FTrunc',A=mul(g,g.inp('LoadingProgress'),100))),'%'))
g.do(TB,'SetText',self=g.get('ProgressLabel'),InText=g.pure(TXT,'Conv_StringToText',InString=status));g.build()
g=Graph(SCREEN);g.event('Construct',USER);g.call('InitializeScreen');n=g.node('bound',component='Deploy',delegate='OnClicked');g.tail=[n.out('then')];pc=g.cast(g.pure(WT,'GetOwningPlayer'),cls(C));g.call('HandleAlphaEnter',pc,cls(C));g.build();compile_save(SCREEN)

from ui_v2_common import *
# Centre-out square tiles grow individually, settle to black, and cover the whole viewport.
path='/Game/Alpha/Campaign/M_CenterTileDissolve';m=u.load_asset(path);lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m)
uv=lib.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-600,0);out=lib.create_material_expression(m,u.MaterialExpressionCustom,-200,0);out.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT4)
inputs=[]
for name in ['UV','Progress','Aspect']:
 a=u.CustomInput();a.set_editor_property('input_name',name);inputs.append(a)
out.set_editor_property('inputs',inputs);out.set_editor_property('code','''
float2 grid=float2(max(1,Aspect)*36,36);
float2 tile=floor(UV*grid);float2 local=frac(UV*grid)-.5;
float2 center=(tile+.5)/grid-.5;
float d=length(center*float2(Aspect,1))/length(float2(Aspect,1)*.5);
float hash=frac(sin(dot(tile,float2(127.1,311.7)))*43758.5453);
float delay=.78*saturate(d)+(hash-.5)*.12;
float p=saturate((Progress-delay)/.16);float grow=1-pow(1-p,3);
float alpha=(abs(local.x)<=grow*.5 && abs(local.y)<=grow*.5)?1:0;
float3 glow=float3(.026,.275,.807)*pow(1-p,3)*.32;
if(Progress>=.999)return float4(0,0,0,1);
if(Progress<=0)return float4(0,0,0,0);
return float4(glow,alpha);
''');lib.connect_material_expressions(uv,'',out,'UV')
for i,(n,value) in enumerate([('Progress',0),('Aspect',1.777778)]):
 a=lib.create_material_expression(m,u.MaterialExpressionScalarParameter,-600,160+i*150);a.set_editor_property('parameter_name',n);a.set_editor_property('default_value',value);lib.connect_material_expressions(a,'',out,n)
for prop,rgba in [(u.MaterialProperty.MP_EMISSIVE_COLOR,(True,True,True,False)),(u.MaterialProperty.MP_OPACITY,(False,False,False,True))]:
 mask=lib.create_material_expression(m,u.MaterialExpressionComponentMask,50,0)
 for n,value in zip(['r','g','b','a'],rgba):mask.set_editor_property(n,value)
 lib.connect_material_expressions(out,'',mask,'Input');lib.connect_material_property(mask,'',prop)
lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
# A distinct material instance for the hold-F indicator; visual release never restores gameplay progress.
path=BASE+'/M_HoldReady';m=u.load_asset(path) or u.AssetToolsHelpers.get_asset_tools().create_asset('M_HoldReady',BASE,u.Material,u.MaterialFactoryNew());lib.delete_all_material_expressions(m);m.set_editor_property('material_domain',u.MaterialDomain.MD_UI);m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
uv=lib.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-600,0);code=lib.create_material_expression(m,u.MaterialExpressionCustom,-150,0);code.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT4);inputs=[]
for n in ['UV','Progress']:
 a=u.CustomInput();a.set_editor_property('input_name',n);inputs.append(a)
code.set_editor_property('inputs',inputs);code.set_editor_property('code','float2 p=UV-.5;float r=length(p);float ang=frac(atan2(p.x,-p.y)/6.2831853+1);float ring=smoothstep(.38,.40,r)*(1-smoothstep(.46,.48,r));float f=step(ang,Progress);return float4(lerp(float3(.018,.09,.15),float3(.15,.68,1),f),ring*lerp(.35,1,f));');lib.connect_material_expressions(uv,'',code,'UV')
a=lib.create_material_expression(m,u.MaterialExpressionScalarParameter,-600,180);a.set_editor_property('parameter_name','Progress');lib.connect_material_expressions(a,'',code,'Progress')
for prop,rgba in [(u.MaterialProperty.MP_EMISSIVE_COLOR,(True,True,True,False)),(u.MaterialProperty.MP_OPACITY,(False,False,False,True))]:
 mask=lib.create_material_expression(m,u.MaterialExpressionComponentMask,100,0)
 for n,value in zip(['r','g','b','a'],rgba):mask.set_editor_property(n,value)
 lib.connect_material_expressions(code,'',mask,'Input');lib.connect_material_property(mask,'',prop)
lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
run('widget',SHOP,widgets=[dict(name='V2HoldRing',**{'class':IMG},parent='Body',x=1460,y=780,w=74,h=74,props={'Visibility':'HitTestInvisible'})])
v(SHOP,'V2HoldMaterial','object','None','/Script/Engine.MaterialInstanceDynamic');v(SHOP,'V2HoldVisual','float',0);v(SHOP,'V2OpenedAt','float',0)
for fn in ['InitializeReadyV2','AnimateReadyV2']:signature(SHOP,fn)
g=Graph(SHOP,'InitializeReadyV2');g.set('V2OpenedAt',g.now());g.do(IMG,'SetBrushFromMaterial',self=g.get('V2HoldRing'),Material=path);g.set('V2HoldMaterial',g.do(IMG,'GetDynamicMaterial',self=g.get('V2HoldRing')));g.build();hook(SHOP,'InitializeTerminal','InitializeReadyV2')
g=Graph(SHOP,'AnimateReadyV2');target=g.get('CampaignFProgress',pc(g),cls(C));dt=g.pure(GAME,'GetWorldDeltaSeconds');g.set('V2HoldVisual',g.pure(MATH,'FInterpTo_Constant',Current=g.get('V2HoldVisual'),Target=target,DeltaTime=dt,InterpSpeed=4));g.do('/Script/Engine.MaterialInstanceDynamic','SetScalarParameterValue',self=g.get('V2HoldMaterial'),ParameterName='Progress',Value=g.get('V2HoldVisual'));g.do(WT,'SetRenderOpacity',InOpacity=g.pure(MATH,'FClamp',Value=div(g,sub(g,g.now(),g.get('V2OpenedAt')),.2),Min=0,Max=1));g.build()
old=inspect_graph(SHOP,'EventGraph')
if not any(n.get('function')=='AnimateReadyV2' for n in old['nodes']):
 event=next(n for n in old['nodes'] if n['title']=='Event Tick');from blueprint_patches import after_node;after_node(SHOP,'EventGraph',event,lambda g:g.call('AnimateReadyV2'))
compile_save(SHOP);print('CAMPAIGN_UI_MOTION_V2_DONE')

# Reserve the right-hand readiness indicator's column for long feedback strings.
tree=u.find_object(u.load_asset(SHOP),'WidgetTree')
for name in ['Message','Hint']:
 w=u.find_object(tree,name);size=w.slot.get_size();w.slot.set_size(u.Vector2D(1370,size.y))
compile_save(SHOP)

"""Author a translucent antialiased arc for Canvas HUD drawing."""
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve()
NAME='M_TacticalArcGlow';PATH='/Game/Alpha/UI/'+NAME
m=u.load_asset(PATH)
if m is None:m=u.AssetToolsHelpers.get_asset_tools().create_asset(NAME,'/Game/Alpha/UI',u.Material,u.MaterialFactoryNew())
lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided',True)
m.set_editor_property('disable_depth_test',True)
uv=lib.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-800,0)
custom=lib.create_material_expression(m,u.MaterialExpressionCustom,-250,0)
custom.set_editor_property('description','Soft tactical HUD arc: pixel-space SDF with bounded halo')
custom.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
parameters={'RadiusPx':336,'QuadSize':704,'ArcStart':0,'ArcEnd':360,'Fraction':1,'StrokePx':1,'Opacity':.4}
inputs=[]
for name in ['UV',*parameters]:
 item=u.CustomInput();item.set_editor_property('input_name',name);inputs.append(item)
custom.set_editor_property('inputs',inputs)
custom.set_editor_property('code','''
float2 p=(UV-float2(0.5,0.5))*QuadSize;
float radial=abs(length(p)-RadiusPx);
float core=1-smoothstep(max(0,StrokePx*0.5-0.5),StrokePx*0.5+0.75,radial);
float halo=exp(-radial*radial/18.0)*0.12;
float angle=degrees(atan2(p.x,-p.y));
float span=ArcEnd-ArcStart;
float direction=span<0?-1:1;
float progress=fmod((angle-ArcStart)*direction+720,360);
float extent=min(abs(span),360)*saturate(Fraction);
float edge=min(progress,extent-progress)*RadiusPx*0.01745329252;
float angular=smoothstep(-0.5,1.0,edge);
if(extent>=359.9)angular=1;
if(Fraction<=0.0001)angular=0;
return saturate((core+halo)*Opacity*angular);
''')
assert lib.connect_material_expressions(uv,'',custom,'UV')
for i,(name,value) in enumerate(parameters.items()):
 e=lib.create_material_expression(m,u.MaterialExpressionScalarParameter,-800,180+i*130)
 e.set_editor_property('parameter_name',name);e.set_editor_property('default_value',float(value))
 assert lib.connect_material_expressions(e,'',custom,name)
tint=lib.create_material_expression(m,u.MaterialExpressionVectorParameter,-250,350)
tint.set_editor_property('parameter_name','Tint');tint.set_editor_property('default_value',u.LinearColor(.2,.62,1,1))
assert lib.connect_material_property(tint,'RGB',u.MaterialProperty.MP_EMISSIVE_COLOR)
assert lib.connect_material_property(custom,'',u.MaterialProperty.MP_OPACITY)
lib.recompile_material(m)
p=ROOT/'Content/Alpha/UI'/f'{NAME}.uasset'
if p.exists():p.chmod(p.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_loaded_asset(m,False)
assert u.load_asset('/Engine/EngineResources/WhiteSquareTexture')

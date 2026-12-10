"""Saltline-derived photographic lighting and wet-film response, preserving map textures.
Authoring only: runtime uses native materials, an MPC, and Blueprint components.
"""
from common import *
import hashlib
ED=u.MaterialEditingLibrary;LIB=u.EditorAssetLibrary;F='/Game/Alpha/Campaign/Weather';P=u.MaterialProperty

def asset(name,typ,factory):return u.load_asset(F+'/'+name) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,F,typ,factory())
def save(a):assert LIB.save_loaded_asset(a,False),a.get_path_name()
def expr(m,typ,**props):
 n=ED.create_material_expression(m,typ,0,0)
 for k,v in props.items():n.set_editor_property(k,v)
 return n
def wire(a,o,b,p):assert ED.connect_material_expressions(a,o,b,p),(a,b,p)
def terminal(a,o,p):assert ED.connect_material_property(a,o,p)
def custom(m,name,code,inputs,size=3):
 ports=[]
 for key in inputs:
  port=u.CustomInput();port.set_editor_property('input_name',key);ports.append(port)
 n=expr(m,u.MaterialExpressionCustom,description=name,code=code,inputs=ports,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(size)))
 for key,(a,o) in inputs.items():wire(a,o,n,key)
 return n
def scalar(m,name,value):return expr(m,u.MaterialExpressionScalarParameter,parameter_name=name,default_value=value)
def vector(m,name,value):return expr(m,u.MaterialExpressionVectorParameter,parameter_name=name,default_value=u.LinearColor(*value))
def sample(m,name,texture,sampler):return expr(m,u.MaterialExpressionTextureSampleParameter2D,parameter_name=name,texture=texture,sampler_type=sampler)
# Preserve original source package paths so reused cube textures require no redirects.
u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game/RelayNine/Skylight'],True)
sky=asset('M_PhotographicWeatherSky',u.Material,u.MaterialFactoryNew);ED.delete_all_material_expressions(sky)
for k,v in dict(shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True,is_sky=True).items():sky.set_editor_property(k,v)
view=expr(sky,u.MaterialExpressionCameraVectorWS)
tex=expr(sky,u.MaterialExpressionTextureSampleParameterCube,parameter_name='SkyPhoto',texture=u.load_asset('/Game/RelayNine/Skylight/T_City_Sky'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
invert=expr(sky,u.MaterialExpressionMultiply,const_b=-1.);wire(view,'',invert,'A');wire(invert,'',tex,'UVs')
exposure=scalar(sky,'SkyExposure',1.);tint=vector(sky,'SkyTint',(1,1,1,1))
color=custom(sky,'Matched visible HDR radiance','return Photo * Exposure * Tint.rgb;',{'Photo':(tex,'RGB'),'Exposure':(exposure,''),'Tint':(tint,'')})
terminal(color,'',P.MP_EMISSIVE_COLOR);ED.recompile_material(sky);save(sky)
collection=asset('MPC_SurfaceWeather',u.MaterialParameterCollection,u.MaterialParameterCollectionFactoryNew)
entry=u.CollectionScalarParameter();entry.set_editor_property('parameter_name','Wetness');entry.set_editor_property('default_value',0.);collection.set_editor_property('scalar_parameters',[entry]);save(collection)
# Existing glTF textures and UVs remain intact. Soft wet film extends to props;
# world-space depressions pool only on upward faces, never vertical walls.
master=asset('M_WeatherSurface',u.Material,u.MaterialFactoryNew);ED.delete_all_material_expressions(master)
master.set_editor_property('used_with_instanced_static_meshes',True);master.set_editor_property('used_with_nanite',True)
white=u.load_asset('/Engine/EngineResources/WhiteSquareTexture');flat=u.load_asset('/Engine/EngineMaterials/DefaultNormal')
assert white and flat
base=sample(master,'BaseColorTexture',white,u.MaterialSamplerType.SAMPLERTYPE_COLOR)
orm=sample(master,'MetallicRoughnessTexture',u.load_asset('/Game/map/LevelKit/GP_LevelKit/Textures/T_Asphalt_ORM'),u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
normal=sample(master,'NormalTexture',flat,u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
emissive=sample(master,'EmissiveTexture',white,u.MaterialSamplerType.SAMPLERTYPE_COLOR)
wet=expr(master,u.MaterialExpressionCollectionParameter,collection=collection,parameter_name='Wetness')
pos=expr(master,u.MaterialExpressionWorldPosition);clock=expr(master,u.MaterialExpressionTime)
porous=scalar(master,'SurfaceAbsorption',0.);factor=vector(master,'BaseColorFactor',(1,1,1,1));ef=vector(master,'EmissiveFactor',(0,0,0,1))
rf=scalar(master,'RoughnessFactor',1.);mf=scalar(master,'MetallicFactor',0.);spec=scalar(master,'SpecularFactor',.5)
w=custom(master,'World drainage and wet film', '''
float2 p=Position.xy/440.;
float broad=sin(p.x*.61+sin(p.y*.77))*sin(p.y*.83+sin(p.x*.41));
float detail=sin(p.x*3.7+p.y*1.9)*sin(p.y*2.9-p.x*2.3);
float top=smoothstep(.65,.95,normalize(Parameters.TangentToWorld[2]).z);
float pool=smoothstep(.02,.40,broad+detail*.12)*top*(1.-Absorption);
return float3(pool*Wet, Wet*(1.-Absorption*.65),top);
''',{'Position':(pos,''),'Wet':(wet,''),'Absorption':(porous,'')})
c=custom(master,'Preserved albedo with wet darkening','return Base * Factor.rgb * (1.-.14*W.y-.12*W.x);',{'Base':(base,'RGB'),'Factor':(factor,''),'W':(w,'')})
r=custom(master,'Dry roughness to film and pooled reflection','float dry=clamp(ORM.g*Factor,.07,.96); return lerp(lerp(dry,min(dry,.34),W.y),.085,W.x);',{'ORM':(orm,'RGB'),'Factor':(rf,''),'W':(w,'')},1)
n=custom(master,'Preserved normals and rain ripples', '''
float2 p=Position.xy*.018;
float2 ripple=.018*float2(sin(p.x*1.3+p.y*.8+T*1.8),sin(p.y*1.7-p.x*.7-T*1.4));
return normalize(float3(Detail.xy*(1.-W.x*.8)+ripple*W.x, max(.1,Detail.z)));
''',{'Position':(pos,''),'T':(clock,''),'W':(w,''),'Detail':(normal,'RGB')})
metal=custom(master,'Preserved metallic','return ORM.b * Factor;',{'ORM':(orm,'RGB'),'Factor':(mf,'')},1)
e=custom(master,'Preserved emissive signage','return Tex * Factor.rgb;',{'Tex':(emissive,'RGB'),'Factor':(ef,'')})
for node,prop in [(c,P.MP_BASE_COLOR),(r,P.MP_ROUGHNESS),(n,P.MP_NORMAL),(metal,P.MP_METALLIC),(e,P.MP_EMISSIVE_COLOR),(spec,P.MP_SPECULAR)]:terminal(node,'',prop)
# Existing imported textures pack AO in red when present. Do not overdarken unlit recesses.
ao=custom(master,'Ambient texture detail','return lerp(1.,ORM.r,.65);',{'ORM':(orm,'RGB')},1);terminal(ao,'',P.MP_AMBIENT_OCCLUSION)
ED.recompile_material(master);save(master)
records=[];skipped=[]
for folder in ([] if globals().get('MATERIALS_ONLY') else ['/Game/map/ghostprotocolmap/Materials','/Game/map/LevelKit/GP_LevelKit/Materials']):
 for path in LIB.list_assets(folder,True,False):
  original=u.load_asset(path)
  if not isinstance(original,u.MaterialInstanceConstant):continue
  name=original.get_name();parent=original.parent.get_path_name()
  if 'M_GLTF.' not in parent or any(k in name.lower() for k in ['foliage','tallgrass','chainlink','water']):skipped.append(path);continue
  textures={str(x.parameter_info.name):x.parameter_value for x in original.texture_parameter_values}
  if not textures.get('BaseColorTexture') or not textures.get('MetallicRoughnessTexture'):skipped.append(path);continue
  # Only simple glTF surfaces are substituted; unsupported material features remain untouched.
  if any(k not in ['BaseColorTexture','MetallicRoughnessTexture','NormalTexture','EmissiveTexture','OcclusionTexture'] for k in textures):skipped.append(path);continue
  dest='MI_Weather_'+name.removeprefix('M_')+'_'+hashlib.sha1(path.encode()).hexdigest()[:7]
  instance=asset(dest,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew);ED.set_material_instance_parent(instance,master)
  for k,texture in textures.items():
   if k!='OcclusionTexture':ED.set_material_instance_texture_parameter_value(instance,k,texture)
  for k,default in [('RoughnessFactor',1.),('MetallicFactor',1.),('SpecularFactor',.5)]:
   value=ED.get_material_instance_scalar_parameter_value(original,k)
   ED.set_material_instance_scalar_parameter_value(instance,k,float(value if value is not None else default))
  for k,default in [('BaseColorFactor',u.LinearColor(1,1,1,1)),('EmissiveFactor',u.LinearColor(0,0,0,1))]:
   value=ED.get_material_instance_vector_parameter_value(original,k);ED.set_material_instance_vector_parameter_value(instance,k,value if value is not None else default)
  absorption=.85 if any(k in name.lower() for k in ['grass','wood','bark','sand','fabric','canvas','hay','dirt']) else .25 if any(k in name.lower() for k in ['brick','rock','stone']) else 0.
  ED.set_material_instance_scalar_parameter_value(instance,'SurfaceAbsorption',absorption);ED.update_material_instance(instance);save(instance)
  records.append(dict(original=original.get_path_name(),replacement=instance.get_path_name(),absorption=absorption))
if not globals().get('MATERIALS_ONLY'):
 (ROOT/'SourceArt/Weather/material_replacements.json').write_text(json.dumps(records,indent=2))
 (ROOT/'Saved/Campaign/weather-surface-build.json').write_text(json.dumps(dict(materials=len(records),skipped=skipped,sky_sources='SourceArt/Weather/Saltline/skies.json'),indent=2))
 u.log('CAMPAIGN WEATHER SURFACES '+str(len(records)))

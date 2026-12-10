from common import *
from weather_profiles import WEATHER, RAIN_VOLUME
ENV='/Game/Alpha/Campaign/Weather/BP_SimulationEnvironment';F='/Game/Alpha/Campaign/Weather';SC='/Script/Engine.SceneComponent';PRIM='/Script/Engine.PrimitiveComponent';SKY='/Script/Engine.SkyLightComponent';LIGHT='/Script/Engine.LightComponent';DIR='/Script/Engine.DirectionalLightComponent';FOG='/Script/Engine.ExponentialHeightFogComponent';ISM='/Script/Engine.InstancedStaticMeshComponent';AUDIO='/Script/Engine.AudioComponent';MID='/Script/Engine.MaterialInstanceDynamic'
run('create',ENV,parent=ACT)
def weather_component(name,kind,parent='',**props):
 component(ENV,name,kind,parent,**props)
 editable={k:v for k,v in props.items() if k!='StaticMesh'}
 if editable:defaults(ENV,component=name,**editable)

weather_component('EnvironmentRoot',SC)
weather_component('SkyDome','/Script/Engine.StaticMeshComponent','EnvironmentRoot',StaticMesh='/Engine/EngineSky/SM_SkySphere.SM_SkySphere',RelativeScale3D='(X=500,Y=500,Z=500)',CastShadow=False,bAffectDistanceFieldLighting=False,bVisibleInRayTracing=False)
weather_component('Sun',DIR,'EnvironmentRoot',Mobility='Movable',Intensity=1,ForwardShadingPriority=10,bAtmosphereSunLight=True,ContactShadowLengthInWS=True,ContactShadowLength=26,VolumetricScatteringIntensity=.6)
weather_component('Ambient',SKY,'EnvironmentRoot',Mobility='Movable',SourceType='SLS_SpecifiedCubemap',Cubemap='/Engine/MapTemplates/Sky/DaylightAmbientCubemap.DaylightAmbientCubemap',Intensity=1,bRealTimeCapture=False,bLowerHemisphereIsBlack=True,LowerHemisphereColor='(R=.08,G=.10,B=.14,A=1)')
weather_component('WeatherFog',FOG,'EnvironmentRoot',FogDensity=.01,bEnableVolumetricFog=True,VolumetricFogExtinctionScale=.3,StartDistance=300,VolumetricFogStartDistance=100,RelativeLocation='(X=0,Y=0,Z=1000)')
weather_component('Rain',ISM,'EnvironmentRoot',StaticMesh='/Engine/BasicShapes/Cube.Cube',CastShadow=False,bAffectDistanceFieldLighting=False,bVisibleInRayTracing=False)
weather_component('RainAudio',AUDIO,'EnvironmentRoot',Sound=F+'/SW_SimulationRainLoop.SW_SimulationRainLoop',bAutoActivate=False,VolumeMultiplier=RAIN_VOLUME)
# Enforce the requested Lumen modes even when an authored volume overrides the project defaults.
weather_component('EnvironmentPostProcess','/Script/Engine.PostProcessComponent','EnvironmentRoot',bUnbound=True,Priority=100,BlendWeight=1,Settings='(bOverride_DynamicGlobalIlluminationMethod=True,DynamicGlobalIlluminationMethod=Lumen,bOverride_ReflectionMethod=True,ReflectionMethod=Lumen,bOverride_LumenReflectionQuality=True,LumenReflectionQuality=1.5,bOverride_LumenFinalGatherQuality=True,LumenFinalGatherQuality=1.25,bOverride_LumenSkylightLeaking=True,LumenSkylightLeaking=.025,bOverride_ColorGammaShadows=True,ColorGammaShadows=(X=1.12,Y=1.12,Z=1.10,W=1))')
for n,t,x,subtype,container in [('Profile','int',0,'',''),('WeatherLabel','string','','',''),('RainActive','bool','false','',''),('SkyMaterial','object','None',MID,''),('NextWeatherTick','float',0,'',''),('RainPoint','struct','(X=0,Y=0,Z=0)','/Script/CoreUObject.Vector',''),('RainHit','struct','','/Script/Engine.HitResult',''),('RainHeight','float',0,'',''),('RainFloor','float',-100000,'',''),('RainIgnore','object','',ACT,'array')]:v(ENV,n,t,x,subtype,container)
import random
rng=random.Random(415);points=[(rng.uniform(-1050,1050),rng.uniform(-1050,1050),rng.uniform(0,1900)) for _ in range(96)]
v(ENV,'RainSeeds','struct','('+','.join(f'(X={x},Y={y},Z={z})' for x,y,z in points)+')','/Script/CoreUObject.Vector','array')
for fn in ['InitializeEnvironment','PulseWeather']:signature(ENV,fn)
signature(ENV,'ApplyWeatherProfile',[param('Index','int')]);v(C,'CampaignEnvironment','object','None',cls(ENV));v(C,'CampaignWeatherLabel','string','');signature(C,'ApplyCampaignWeather');signature(C,'ResolveWeatherLabel');signature(C,'ShowWeatherOnLoading')
def color(v,a=1):return f'(R={v[0]},G={v[1]},B={v[2]},A={a})'
def scalar(g,n,x):g.do(MID,'SetScalarParameterValue',self=g.get('SkyMaterial'),ParameterName=n,Value=x)
def vector(g,n,x):g.do(MID,'SetVectorParameterValue',self=g.get('SkyMaterial'),ParameterName=n,Value=color(x))
# Replacements affect only authored level meshes, never weapons or characters.
weather_materials=json.loads((ROOT/'SourceArt/Weather/material_replacements.json').read_text())
v(ENV,'SurfaceOriginals','string','('+','.join('"'+r['original']+'"' for r in weather_materials)+')','','array')
v(ENV,'SurfaceReplacements','object','('+','.join(r['replacement'] for r in weather_materials)+')','/Script/Engine.MaterialInterface','array')
v(ENV,'AppliedSurfaceCount','int',0)
g=Graph(ENV,'InitializeEnvironment')
g.set('AppliedSurfaceCount',0)
actors=g.do(GAME,'GetAllActorsOfClass',ActorClass='/Script/Engine.StaticMeshActor').out('OutActors')
def prepare_surface(actor,i):
 mesh=g.pure(ACT,'GetComponentByClass',self=actor,ComponentClass='/Script/Engine.StaticMeshComponent')
 mats=g.pure('/Script/Engine.MeshComponent','GetMaterials',self=g.cast(mesh,'/Script/Engine.MeshComponent'))
 def swap_material(mat,slot):
  index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('SurfaceOriginals'),ItemToFind=g.pure(SYS,'GetPathName',Object=mat))
  def swap():
   g.do(PRIM,'SetMaterial',self=g.cast(mesh,PRIM),ElementIndex=slot,Material=at(g,g.get('SurfaceReplacements'),index));g.set('AppliedSurfaceCount',g.op('Add_IntInt',g.get('AppliedSurfaceCount'),1))
  g.if_(g.op('GreaterEqual_IntInt',index,0),swap)
 g.each(mats,swap_material)
g.each(actors,prepare_surface)
# These level lights previously relied on NewMap's missing sky backdrop. The environment actor owns the main lights now.
for bp in ['/Script/Engine.DirectionalLight','/Script/Engine.SkyLight','/Script/Engine.ExponentialHeightFog','/Script/Engine.SkyAtmosphere','/Script/Engine.VolumetricCloud']:
 arr=g.do(GAME,'GetAllActorsOfClass',ActorClass=bp).out('OutActors')
 def hide(actor,i):
  comps=g.pure(ACT,'K2_GetComponentsByClass',self=actor,ComponentClass=SC)
  g.each(comps,lambda comp,j:g.do(SC,'SetVisibility',self=g.cast(comp,SC),bNewVisibility=False,bPropagateToChildren=True))
 g.each(arr,hide)
for n in ['SkyDome','Rain']:g.do(PRIM,'SetCollisionEnabled',self=g.get(n),NewType='NoCollision')
g.do(PRIM,'SetMaterial',self=g.get('SkyDome'),ElementIndex=0,Material='/Game/Alpha/Campaign/Weather/M_PhotographicWeatherSky.M_PhotographicWeatherSky')
g.set('SkyMaterial',g.do(PRIM,'CreateDynamicMaterialInstance',self=g.get('SkyDome'),ElementIndex=0,SourceMaterial='/Game/Alpha/Campaign/Weather/M_PhotographicWeatherSky.M_PhotographicWeatherSky'))
g.do(PRIM,'SetMaterial',self=g.get('Rain'),ElementIndex=0,Material=F+'/M_SimulationRain.M_SimulationRain');g.do(ISM,'ClearInstances',self=g.get('Rain'))
g.each(g.get('RainSeeds'),lambda seed,i:g.do(ISM,'AddInstance',self=g.get('Rain'),InstanceTransform=g.pure(MATH,'MakeTransform',Location=seed,Rotation=g.pure(MATH,'MakeRotator',Pitch=-8,Yaw=0,Roll=0),Scale='(X=.004,Y=.004,Z=.45)'),bWorldSpace=False));g.build()
g=Graph(ENV,'ApplyWeatherProfile');g.do(AUDIO,'SetVolumeMultiplier',self=g.get('RainAudio'),NewVolumeMultiplier=RAIN_VOLUME);g.set('Profile',g.pure(MATH,'Clamp',Value=g.inp('Index'),Min=0,Max=5));g.set('RainActive',False)
for i,p in enumerate(WEATHER):
 def apply(i=i,p=p):
  g.set('WeatherLabel',p['label']);g.set('RainActive',i in [2,5]);g.do(LIGHT,'SetIntensity',self=g.get('Sun'),NewIntensity=p['sun']);g.do(LIGHT,'SetLightColor',self=g.get('Sun'),NewLightColor=color(p['light']),bSRGB=False)
  g.do(SC,'K2_SetRelativeRotation',self=g.get('Sun'),NewRotation=g.pure(MATH,'MakeRotator',Pitch=p['pitch'],Yaw=p['yaw'],Roll=0),bSweep=False,bTeleport=True)
  g.do(DIR,'SetLightSourceAngle',self=g.get('Sun'),NewValue=p['source_angle']);g.do(SKY,'SetCubemap',self=g.get('Ambient'),NewCubemap='/Game/RelayNine/Skylight/T_'+p['site']+'_IBL.T_'+p['site']+'_IBL');g.do(SKY,'SetIntensity',self=g.get('Ambient'),NewIntensity=p['sky']);g.do(SKY,'SetLightColor',self=g.get('Ambient'),NewLightColor=color((1,1,1) if i<3 else(.68,.80,1)))
  g.do(FOG,'SetFogDensity',self=g.get('WeatherFog'),Value=p['fog']);g.do(FOG,'SetFogInscatteringColor',self=g.get('WeatherFog'),Value=color(p['horizon']))
  scalar(g,'SkyExposure',p['sky_exposure']);vector(g,'SkyTint',p['sky_tint'])
  g.do(MID,'SetTextureParameterValue',self=g.get('SkyMaterial'),ParameterName='SkyPhoto',Value='/Game/RelayNine/Skylight/T_'+p['site']+'_Sky.T_'+p['site']+'_Sky')
  g.do('/Script/Engine.KismetMaterialLibrary','SetScalarParameterValue',Collection=F+'/MPC_SurfaceWeather.MPC_SurfaceWeather',ParameterName='Wetness',ParameterValue=p['wetness'])

 g.if_(eq(g,g.get('Profile'),i),apply)
g.do(SC,'SetVisibility',self=g.get('Rain'),bNewVisibility=g.get('RainActive'),bPropagateToChildren=True)
g.if_(g.get('RainActive'),lambda:g.do(AUDIO,'Play',self=g.get('RainAudio'),StartTime=0),lambda:g.do(AUDIO,'Stop',self=g.get('RainAudio')));g.build()
# Rain moves in a small local volume. Each column tests world surfaces, so streaks stop above roofs/ground.
g=Graph(ENV,'PulseWeather')
def rain():
 p=g.pure(GAME,'GetPlayerPawn',PlayerIndex=0)
 def update():
  origin=g.loc(p);g.do(SC,'K2_SetWorldLocation',self=g.get('Rain'),NewLocation=origin,bSweep=False,bTeleport=True);g.do(ARRAY,'Array_Clear',TargetArray=g.get('RainIgnore'));g.do(ARRAY,'Array_Add',TargetArray=g.get('RainIgnore'),NewItem=p)
  def drop(seed,i):
   xy=g.pure(MATH,'BreakVector',InVec=seed);height=sub(g,g.op('Percent_FloatFloat',add(g,xy.out('Z'),sub(g,10000000,mul(g,g.now(),1500))),1900),350);g.set('RainHeight',height)
   top=g.op('Add_VectorVector',origin,g.pure(MATH,'MakeVector',X=xy.out('X'),Y=xy.out('Y'),Z=1550));bottom=g.op('Add_VectorVector',origin,g.pure(MATH,'MakeVector',X=xy.out('X'),Y=xy.out('Y'),Z=-350))
   trace=g.do(SYS,'LineTraceSingle',Start=top,End=bottom,TraceChannel='TraceTypeQuery1',bTraceComplex=False,ActorsToIgnore=g.get('RainIgnore'),DrawDebugType='None',bIgnoreSelf=True);hit=g.pure(GAME,'BreakHitResult',Hit=trace.out('OutHit'));z=g.pure(MATH,'BreakVector',InVec=hit.out('ImpactPoint')).out('Z');oz=g.pure(MATH,'BreakVector',InVec=origin).out('Z')
   visible=either(g,no(g,trace),g.op('Greater_DoubleDouble',add(g,oz,g.get('RainHeight')),add(g,z,30)));scale=g.pure(MATH,'SelectFloat',A=1,B=0,bPickA=visible)
   trans=g.pure(MATH,'MakeTransform',Location=g.pure(MATH,'MakeVector',X=xy.out('X'),Y=xy.out('Y'),Z=g.get('RainHeight')),Rotation=g.pure(MATH,'MakeRotator',Pitch=-8,Yaw=0,Roll=0),Scale=g.pure(MATH,'MakeVector',X=mul(g,scale,.006),Y=mul(g,scale,.006),Z=mul(g,scale,.55)))
   g.do(ISM,'UpdateInstanceTransform',self=g.get('Rain'),InstanceIndex=i,NewInstanceTransform=trans,bWorldSpace=False,bMarkRenderStateDirty=eq(g,i,95),bTeleport=True)
  g.each(g.get('RainSeeds'),drop)
 g.if_(g.valid(p),update)
g.if_(both(g,g.get('RainActive'),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextWeatherTick'))),lambda:(g.set('NextWeatherTick',add(g,g.now(),.05)),rain()));g.build()
g=Graph(ENV);g.event('ReceiveBeginPlay');g.call('InitializeEnvironment');g.event('ReceiveTick');g.call('PulseWeather');g.build();compile_save(ENV)
g=Graph(C,'ApplyCampaignWeather');g.if_(no(g,g.valid(g.get('CampaignEnvironment'))),lambda:g.set('CampaignEnvironment',spawn(g,ENV)))
for n in range(1,13):g.if_(eq(g,g.get('Stage',g.get('CampaignState'),cls(G)),n),lambda n=n:g.call('ApplyWeatherProfile',g.get('CampaignEnvironment'),cls(ENV),Index=g.get('WeatherRound'+str(n),g.get('CampaignState'),cls(G))))
g.build()
for fn in ['PrepareCampaignPawn','LaunchCampaignRound']:hook(C,fn,'ApplyCampaignWeather')
compile_save(C)

g=Graph(C,'ResolveWeatherLabel')
for n in range(1,13):
 def choose(n=n):
  for i,p in enumerate(WEATHER):g.if_(eq(g,g.get('WeatherRound'+str(n),g.get('CampaignState'),cls(G)),i),lambda p=p:g.set('CampaignWeatherLabel',p['label']))
 g.if_(eq(g,g.get('Stage',g.get('CampaignState'),cls(G)),n),choose)
g.build();hook(C,'ResolveCampaignTarget','ResolveWeatherLabel')
g=Graph(C,'ShowWeatherOnLoading');g.call('ResolveWeatherLabel');g.do(TB,'SetText',self=g.get('Kicker',g.get('CampaignScreen'),cls(SCREEN)),InText=g.pure(TXT,'Conv_StringToText',InString=cat(g,'// GHOST PROTOCOL : SECURE ENVIRONMENT LINK  /  ',g.get('CampaignWeatherLabel'))));g.build();hook(C,'ShowCampaignLoading','ShowWeatherOnLoading');compile_save(C)

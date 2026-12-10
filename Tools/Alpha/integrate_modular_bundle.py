"""A15 rifle and V80 magazine-fed shotgun from the owned AuraGame bundle.

The vendor supplies rigged meshes, not animations. New mechanical clips adapt
the existing paired rifle-hands presentation; combat/economy remain unchanged.
"""
import sys,json,math
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import inspect_graph,append,save,preserve
W='/Game/_Project/Props/Weapons/BP_WeaponMaster';P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
SC='/Script/Engine.SceneComponent';SK='/Script/Engine.SkeletalMeshComponent';SM='/Script/Engine.StaticMeshComponent';PR='/Script/Engine.PrimitiveComponent';COMP='/Script/Engine.ActorComponent'
FOLDER='/Game/Alpha/Weapons/ModularBundle';V='/Script/CoreUObject.Vector';AN='/Script/Engine.AnimSequence'
before={W:run('inspect',W)};first=not any(n.get('function')=='ConfigureBundleParts' for g in before[W]['graphs'] if g['name']=='ConfigureAlphaPresentation' for n in g['nodes'])
AR='/Game/ModularGunBundle/Modular_AR_Pack';SG='/Game/ModularGunBundle/ModularShotgunPack'
specs=[dict(bp='/Game/_Project/Props/Weapons/BP_KA47_X',name='SCAL',mesh=AR+'/Mesh/SCAL/SKM_SCAL_Receiver',mag='Tag_Mag_attach',bolt='Bolt_ChargingHandle',muzzle=(0,51.42,4.18),aim=(0,-4.6,12.55),parts=[
 (AR+'/Mesh/SCAL/SKM_SCAL_Barrel_Short','Tag_Barrel_attachSocket',True),(AR+'/Mesh/SCAL/SM_SCAL_Mag','Tag_Mag_attachSocket',False),(AR+'/Mesh/Stocks/SM_Stock_SCAL','Tag_Stock_Connector_attachSocket',False),
 (AR+'/Mesh/Mags_Sights/SKM_SCAL_Sight_Rear','Tag_IronSight_RearSocket',True)]),
 dict(bp='/Game/_Project/Props/Weapons/BP_Shotgun',name='V80',mesh=SG+'/Mesh/V80/SKM_V80',mag='Tag_Mag',muzzle=(0,62.5,3.5),aim=(0,-1,7.5),parts=[(SG+'/Mesh/V80/SM_V80_Mag','Tag_Mag',False)])]
specs.append(dict(bp='/Game/_Project/Props/Weapons/BP_MachineGun',name='A15Drum',mesh=AR+'/Mesh/A15/SKM_A15_Receiver',mag='Tag_Mag_attach',muzzle=(0,54.53,4.17),aim=(0,.3,11.08),parts=[(AR+'/Mesh/A15/SM_A15_Barrel_3','Tag_Barrel_attachSocket',False),(AR+'/Mesh/Mags_Sights/SM_Drum_Mag_A15','Tag_Mag_attachSocket',False),(AR+'/Mesh/Stocks/SM_Stock_2','Tag_Stock_attachSocket',False),(AR+'/Mesh/Mags_Sights/SKM_Sight_Rear','Tag_IronSight_RearSocket',True),(AR+'/Mesh/Mags_Sights/SKM_Sight_Front','Tag_IronSight_FrontSocket',True)]))
def vec(v):return '(X=%s,Y=%s,Z=%s)'%v
def clip(spec,fire=False):
 mesh=u.load_asset(spec['mesh']);name='A_'+spec['name']+('_Cycle' if fire else '_Reload');path=FOLDER+'/'+name
 factory=u.AnimSequenceFactory();factory.target_skeleton=mesh.get_editor_property('skeleton')
 anim=u.load_asset(path) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,FOLDER,u.AnimSequence,factory)
 controller=anim.controller;controller.set_frame_rate(u.FrameRate(30,1));frames=9 if fire else 90;controller.set_number_of_frames(u.FrameNumber(frames));controller.remove_all_bone_tracks()
 es=u.get_editor_subsystem(u.EditorActorSubsystem);actor=es.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector());c=actor.skeletal_mesh_component;c.set_skeletal_mesh_asset(mesh)
 def ramp(t,a,b):return max(0,min(1,(t-a)/(b-a)))
 for bone in [spec.get('bolt','Bolt')] if fire else [spec['mag'],spec.get('bolt','Bolt')]:
  rest=c.get_socket_transform(bone,u.RelativeTransformSpace.RTS_COMPONENT);parent=c.get_parent_bone(bone);pt=c.get_socket_transform(parent,u.RelativeTransformSpace.RTS_COMPONENT)
  local=c.get_socket_transform(bone,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
  positions=[];rotations=[]
  for frame in range(frames+1):
   t=frame/frames
   if bone==spec['mag']:amount=ramp(t,.17,.31)*(1-ramp(t,.56,.71));delta=u.Vector(0,0,-28*amount)
   else:amount=math.sin(math.pi*t) if fire else ramp(t,.76,.81)*(1-ramp(t,.84,.91));delta=u.Vector(0,-4*amount,0)
   positions.append(u.MathLibrary.inverse_transform_location(pt,rest.translation+delta));rotations.append(local.rotation)
  assert controller.add_bone_curve(bone);assert controller.set_bone_track_keys(bone,positions,rotations,[local.scale3d]*(frames+1))
 es.destroy_actor(actor);u.EditorAssetLibrary.save_loaded_asset(anim,False);return path

for bp,n,t,v,sub,container in [(W,'AlphaBundleWeapon','bool','false','',''),(W,'AlphaBundleIndex','int',0,'',''),(W,'AlphaBundleParts','object','',SC,'array'),(W,'AlphaBundleReloadClip','object','None',AN,''),(W,'AlphaBundleFireClip','object','None',AN,'')]:
 run('var',bp,name=n,type=t,default=str(v),subtype=sub,container=container,category='Alpha | Modular Bundle')
for fn in ['ConfigureBundleParts','HideBundleParts','PlayBundleFire']:
 if fn not in [q['name'] for q in before[W]['graphs']]:signature(W,fn)
if 'AddBundlePart' not in [q['name'] for q in before[W]['graphs']]:signature(W,'AddBundlePart',[param('MeshAsset','object','/Script/CoreUObject.Object'),param('Socket','name'),param('Skeletal','bool')])
g=Graph(W,'AddBundlePart');owner=g.pure(COMP,'GetOwner')
def make(skeletal):
 typ=SK if skeletal else SM
 obj=g.do(ACT,'AddComponentByClass',self=owner,Class=typ,bManualAttachment=True,RelativeTransform=g.pure(MATH,'MakeTransform',Scale='(X=1,Y=1,Z=1)'),bDeferredFinish=False)
 part=g.cast(obj,typ);mesh=g.cast(g.inp('MeshAsset'),'/Script/Engine.SkeletalMesh' if skeletal else '/Script/Engine.StaticMesh')
 g.do(typ,'SetSkeletalMeshAsset' if skeletal else 'SetStaticMesh',self=part,NewMesh=mesh)
 g.do(PR,'SetCollisionEnabled',self=part,NewType='NoCollision');g.do(PR,'SetOnlyOwnerSee',self=part,bNewOnlyOwnerSee=True);g.do(PR,'SetCastShadow',self=part,NewCastShadow=False)
 g.do(PR,'SetFirstPersonPrimitiveType',self=part,Value='FirstPerson')
 g.do(SC,'K2_AttachToComponent',self=part,Parent=g.self,SocketName=g.inp('Socket'),LocationRule='SnapToTarget',RotationRule='SnapToTarget',ScaleRule='SnapToTarget',bWeldSimulatedBodies=False)
 g.do(ARRAY,'Array_Add',TargetArray=g.get('AlphaBundleParts'),NewItem=part)
g.if_(g.inp('Skeletal'),lambda:make(True),lambda:make(False));g.build()
g=Graph(W,'ConfigureBundleParts')
def configure():
 def create():
  for index,spec in enumerate(specs):
   def parts(spec=spec):
    for asset,socket,sk in spec['parts']:g.call('AddBundlePart',MeshAsset=asset,Socket=socket,Skeletal=sk)
   g.if_(g.op('EqualEqual_IntInt',g.get('AlphaBundleIndex'),index),parts)
 g.if_(g.op('EqualEqual_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=g.get('AlphaBundleParts')),0),create)
 def show(c,i):
  g.do(SC,'SetVisibility',self=c,bNewVisibility=True,bPropagateToChildren=True);g.do(SC,'SetHiddenInGame',self=c,NewHidden=False,bPropagateToChildren=True)
 g.each(g.get('AlphaBundleParts'),show)
 for index,spec in enumerate(specs):
  def materials(spec=spec):
   for i,m in enumerate(u.load_asset(spec['mesh']).materials):g.do(PR,'SetMaterial',self=g.self,ElementIndex=i,Material=m.material_interface.get_path_name())
  g.if_(g.op('EqualEqual_IntInt',g.get('AlphaBundleIndex'),index),materials)
g.if_(g.get('AlphaBundleWeapon'),configure);g.build()
g=Graph(W,'HideBundleParts');g.each(g.get('AlphaBundleParts'),lambda c,i:(g.do(SC,'SetVisibility',self=c,bNewVisibility=False,bPropagateToChildren=True),g.do(SC,'SetHiddenInGame',self=c,NewHidden=True,bPropagateToChildren=True)));g.build()
g=Graph(W,'PlayBundleFire')
g.if_(g.get('AlphaBundleWeapon'),lambda:(g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=g.get('AlphaBundleFireClip'),bLooping=False),g.do(SK,'SetPlayRate',self=g.self,Rate=1.)));g.build()
if first:
 append(W,'ConfigureAlphaPresentation',lambda g:g.call('ConfigureBundleParts'))
 append(W,'StopAlphaPresentation',lambda g:g.call('HideBundleParts'))
 append(W,'PlayAlphaFirePresentation',lambda g:g.call('PlayBundleFire'))
 # Override the mechanics selection immediately before the existing paired playback.
 node=next(n for n in inspect_graph(W,'StartAlphaReloadPresentation')['nodes'] if n.get('function')=='PlayAlphaReloadPresentation')
 g=Graph(W,'StartAlphaReloadPresentation');g.tail=[Pin(e['node'],e['other_pin']) for e in node['edges'] if e['direction']=='in' and e['pin']=='execute']
 g.if_(g.get('AlphaBundleWeapon'),lambda:g.set('AlphaMechanicsClip',g.get('AlphaBundleReloadClip')))
 g.links += [[p.node,p.name,node['id'],'execute'] for p in g.tail];g.build(clear=False)
rotation=u.MathLibrary.compose_rotators(u.Rotator(yaw=-90),u.Quat(-.1005,-.0861,.9863,.0983).rotator())
roots=[]
for index,spec in enumerate(specs):
 reload=clip(spec);fire=clip(spec,True);mesh=u.load_asset(spec['mesh']);root=mesh.get_name()
 run('robot_sockets',spec['mesh'],sockets=[dict(name='Muzzle',bone=root,props={'RelativeLocation':vec(spec['muzzle']),'RelativeRotation':'(Pitch=0,Yaw=90,Roll=0)'})])
 defaults(spec['bp'],AlphaBundleWeapon='true',AlphaBundleIndex=index,AlphaImportedLongGun='true',AlphaRiflePresentation='true',AlphaLongGunMesh=spec['mesh'],AlphaLongGunCycle=fire,AlphaBundleFireClip=fire,AlphaBundleReloadClip=reload,AlphaLongGunLocation='(X=-8.6637,Y=2.8387,Z=.8274)',AlphaLongGunRotation=f'(Pitch={rotation.pitch},Yaw={rotation.yaw},Roll={rotation.roll})',AlphaAimPoint=vec(spec['aim']))
 run('compile',spec['bp']);save(spec['bp']);save(spec['mesh']);roots.extend([spec['mesh'],*[x[0] for x in spec['parts']]])
before[W]['graphs']=[g for g in before[W]['graphs'] if g['name'] not in ['AddBundlePart','ConfigureBundleParts','HideBundleParts','PlayBundleFire']]
report=preserve(before) if first else {W:run('compile',W)};save(W)
ar=u.AssetRegistryHelpers.get_asset_registry();visited=set();pending=list(roots)
while pending:
 p=pending.pop().split('.')[0]
 if p in visited or not p.startswith('/Game/ModularGunBundle/'):continue
 visited.add(p);pending.extend(str(n) for n in ar.get_dependencies(p,u.AssetRegistryDependencyOptions(True,True,False,False,False)))
(ROOT/'Saved/Presentation/bundle-integration.json').write_text(json.dumps(dict(compilation=report,models=['SCAL short-barrel assault rifle','V80 magazine-fed shotgun','A15 drum support configuration in the machine gun slot'],vendor_animation_count=0,mechanical_clips='Project-authored adapters using vendor bones; paired with existing owned rifle-hands reload.',dependencies=sorted(visited)),indent=2))

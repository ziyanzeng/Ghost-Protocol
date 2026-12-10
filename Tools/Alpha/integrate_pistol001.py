"""Bind the selected Pistol_001 to the retained pistol gameplay component."""
import sys,json,math
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import inspect_graph,append,preserve,save
W='/Game/_Project/Props/Weapons/BP_WeaponMaster';P='/Game/_Project/Props/Weapons/BP_SKM_Pistol';F='/Game/Alpha/Weapons/Pistol001';M=F+'/SK_Pistol001';SK='/Script/Engine.SkeletalMeshComponent'
before={W:run('inspect',W)};first=not any(n.get('function')=='PlayPistol001Fire' for g in before[W]['graphs'] if g['name']=='PlayAlphaFirePresentation' for n in g['nodes'])
es=u.get_editor_subsystem(u.EditorActorSubsystem);actor=es.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector());c=actor.skeletal_mesh_component;mesh=u.load_asset(M);c.set_skeletal_mesh_asset(mesh)
for fire in [False,True]:
 name='A_Pistol001_Fire' if fire else 'A_Pistol001_Reload';factory=u.AnimSequenceFactory();factory.target_skeleton=mesh.get_editor_property('skeleton');anim=u.load_asset(F+'/'+name) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,F,u.AnimSequence,factory)
 con=anim.controller;con.set_frame_rate(u.FrameRate(30,1));frames=9 if fire else 90;con.set_number_of_frames(u.FrameNumber(frames));con.remove_all_bone_tracks()
 def ramp(t,a,b):return max(0,min(1,(t-a)/(b-a)))
 for bone in ['Slide'] if fire else ['Slide','Magazine']:
  rest=c.get_socket_transform(bone,u.RelativeTransformSpace.RTS_COMPONENT);pt=c.get_socket_transform(c.get_parent_bone(bone),u.RelativeTransformSpace.RTS_COMPONENT);local=c.get_socket_transform(bone,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE);pos=[]
  for frame in range(frames+1):
   t=frame/frames
   if bone=='Magazine':amount=ramp(t,.17,.32)*(1-ramp(t,.57,.74));delta=u.Vector(0,1*amount,-16*amount)
   else:amount=math.sin(math.pi*t) if fire else ramp(t,.78,.83)*(1-ramp(t,.86,.93));delta=u.Vector(0,2.8*amount,0)
   pos.append(u.MathLibrary.inverse_transform_location(pt,rest.translation+delta))
  assert con.add_bone_curve(bone);assert con.set_bone_track_keys(bone,pos,[local.rotation]*(frames+1),[local.scale3d]*(frames+1))
 u.EditorAssetLibrary.save_loaded_asset(anim,False)
es.destroy_actor(actor)
run('robot_sockets',M,sockets=[dict(name='Muzzle',bone='Root',props={'RelativeLocation':'(X=0,Y=-.201,Z=.0675)','RelativeRotation':'(Pitch=0,Yaw=-90,Roll=0)'})]);save(M)
for name,typ,val,sub in [('AlphaPistolMesh','object',M,'/Script/Engine.SkeletalMesh'),('AlphaPistolMechanics','object',F+'/A_Pistol001_Reload','/Script/Engine.AnimSequence'),('AlphaPistolMaterial','object',F+'/M_Pistol001Metal','/Script/Engine.MaterialInterface'),('AlphaPistolGripRotation','struct','(Pitch=0,Yaw=-90,Roll=0)','/Script/CoreUObject.Rotator')]:run('var',W,name=name,type=typ,default=val,subtype=sub,category='Alpha | Pistol Presentation')
if first:
 g=Graph(W,'ConfigureAlphaPresentation');g.tail=[]
 for n in inspect_graph(W,'ConfigureAlphaPresentation')['nodes']:
  name=pin=None
  if n.get('function')=='SetSkeletalMeshAsset' and '/SK_FP_Pistol.' in n.get('object_NewMesh',''):name='AlphaPistolMesh';pin='NewMesh'
  if n.get('function')=='PlayAnimation' and '/A_FP_Pistol_Magazine.' in n.get('object_NewAnimToPlay',''):name='AlphaPistolMechanics';pin='NewAnimToPlay'
  if n.get('function')=='SetMaterial' and 'UE_StarterWeapons/Pistol/Materials' in n.get('object_Material',''):name='AlphaPistolMaterial';pin='Material'
  if n.get('function')=='K2_SetRelativeLocationAndRotation' and any(p['name']=='NewLocation' and '-7.012' in p['default'] for p in n['pins']):name='AlphaPistolGripRotation';pin='NewRotation'
  if name:
   value=g.get(name);g.links.append([value.node,value.name,n['id'],pin])
 assert len(g.links)==2,len(g.links);g.build(clear=False)
 g=Graph(W,'StartAlphaReloadPresentation');g.tail=[]
 n=next(n for n in inspect_graph(W,'StartAlphaReloadPresentation')['nodes'] if n['title'].replace(' ','')=='SetAlphaMechanicsClip' and '/A_FP_Pistol_Magazine.' in n.get('object_AlphaMechanicsClip',''))
 value=g.get('AlphaPistolMechanics');g.links.append([value.node,value.name,n['id'],'AlphaMechanicsClip']);g.build(clear=False)
 signature(W,'PlayPistol001Fire')
g=Graph(W,'PlayPistol001Fire');g.if_(g.op('BooleanAND',g.get('AlphaViewShown'),g.pure(MATH,'Not_PreBool',A=g.get('AlphaRiflePresentation'))),lambda:(g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=F+'/A_Pistol001_Fire',bLooping=False),g.do(SK,'SetPlayRate',self=g.self,Rate=1.)));g.build()
if first:append(W,'PlayAlphaFirePresentation',lambda g:g.call('PlayPistol001Fire'))
defaults(P,AlphaAimPoint='(X=0,Y=2,Z=8.4)',AlphaPistolStyleMesh=M)
defaults(W,AlphaPistolStyleMesh=M)
before[W]['graphs']=[g for g in before[W]['graphs'] if g['name']!='PlayPistol001Fire']
report=preserve(before) if first else {W:run('compile',W)}
run('compile',P);save(P);save(W)
(ROOT/'Saved/Presentation/pistol001-integration.json').write_text(json.dumps(report,indent=2))

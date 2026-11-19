"""Incremental robot presentation and bone-query layer; AI owns combat decisions.
No animation notify applies damage. Existing death/currency signatures are unchanged.
"""
import pathlib,unreal,json
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();__name__='groupb_robots'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
ROBOTS=BASE+'/Robots';SKEL='/Script/Engine.SkeletalMeshComponent';ANIM='/Script/Engine.AnimInstance';BOX='/Script/Engine.BoxComponent'
MODELS=[('Basic','Cap',34),('Fast','Crimson',30),('Tank','Titan',44),('Shooter','Vision',32)]
# (component, start bone, end bone, radius, hit group). Head/torso retain legacy names.
ZONES=[('HeadHit','neck_02','head',12,'Head'),('TorsoHit','spine_01','neck_01',18,'Torso'),('PelvisHit','pelvis','spine_02',17,'Torso'),('LegsHit','thigh_l','calf_l',10,'Legs'),('LegRHit','thigh_r','calf_r',10,'Legs'),('CalfLHit','calf_l','foot_l',9,'Legs'),('CalfRHit','calf_r','foot_r',9,'Legs'),('UpperArmLHit','upperarm_l','lowerarm_l',9,'Torso'),('UpperArmRHit','upperarm_r','lowerarm_r',9,'Torso'),('ForearmLHit','lowerarm_l','hand_l',8,'Torso'),('ForearmRHit','lowerarm_r','hand_r',8,'Torso')]
for folder in ['Content/GroupB/Enemies','Content/GroupB/Robots','Content/GroupB/Waves','Content/GroupB/AI','Content/GroupC/UI']:
 for file in (ROOT/folder).rglob('*.uasset'):file.chmod(file.stat().st_mode|0o200)

def robot_declarations():
 for name in ['RobotInitialize','RobotTick','RobotUpdateHitZones','RobotAttackFeedback','RobotHurtFeedback','RobotDeathFeedback']:signature(E,name)
 for name in ['RobotCrouched','RobotShielding','RobotPresentationReady']:var(E,name,'bool','false')
 var(E,'RobotAimPitch',default=0);var(E,'RobotPreviousAttack','int',0)
 var(E,'RobotMaterial','object','None','/Script/Engine.MaterialInterface')
 var(E,'RobotMesh','object','None','/Script/Engine.SkeletalMesh');var(E,'RobotAnimClass','class','None',ANIM)
 for name in ['RobotFireClip','RobotHurtClip','RobotDeathClip','RobotKnifeClip']:var(E,name,'object','None','/Script/Engine.AnimSequence')
 for name,a,b,r,group in ZONES:
  component(E,name,BOX,parent='Mesh',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=QueryOnly)',bCanEverAffectNavigation='false',ComponentTags=f'("{group}")')
  defaults(E,name,ComponentTags=f'("{group}")')
 defaults(E,'Mesh',RelativeLocation='(X=0,Y=0,Z=-90)',RelativeRotation='(Pitch=0,Yaw=-90,Roll=0)',RelativeScale3D='(X=1,Y=1,Z=1)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false',bHiddenInGame='false',VisibilityBasedAnimTickOption='AlwaysTickPoseAndRefreshBones',bEnableUpdateRateOptimizations='false')
 defaults(E,'CharacterMovement',CrouchedHalfHeight=70,NavAgentProps='(AgentRadius=34,AgentHeight=180,bCanCrouch=True)')
 defaults(E,CorpseSeconds=3,VisualWidthScale=1,VisualHeightScale=1)


def animation_blueprints():
 at=unreal.AssetToolsHelpers.get_asset_tools()
 for role,title,radius in MODELS:
  path=ROBOTS+'/'+title;skel=unreal.load_asset(path+'/SK_'+title+'_Skeleton');mesh=unreal.load_asset(path+'/SK_'+title)
  if not mesh:continue
  weapon='Pistol' if role in ['Fast','Tank'] else 'Rifle';folder=path+'/Anims';abp=path+'/ABP_'+title
  if not unreal.load_asset(abp):
   f=unreal.AnimBlueprintFactory();f.set_editor_property('target_skeleton',skel);f.set_editor_property('preview_skeletal_mesh',mesh);f.set_editor_property('parent_class',unreal.AnimInstance);assert at.create_asset('ABP_'+title,path,unreal.AnimBlueprint,f)
  for name,val in [('GroundSpeed',0),('ShieldWeight',0),('AimPitch',0)]:var(abp,name,default=val)
  var(abp,'Crouching','bool','false')
  bs=path+'/BS_'+title+'_Move'
  run('blendspace',bs,skeleton=skel.get_path_name(),samples=[dict(animation=folder+'/'+title+'_'+a,speed=s) for a,s in [(f'MF_{weapon}_Idle_ADS',0),(f'MF_{weapon}_Walk_Fwd',150),(f'MF_{weapon}_Jog_Fwd',450)]])
  g=Graph(abp);ev=g.event('BlueprintUpdateAnimation',ANIM);pawn=g.pure(ANIM,'TryGetPawnOwner')
  def update():
   e=g.cast(pawn,cls(E));g.set('GroundSpeed',g.pure(MATH,'VSizeXY',A=g.pure(ACT,'GetVelocity',self=e)))
   g.set('Crouching',g.get('RobotCrouched',e,cls(E)));g.set('ShieldWeight',g.pure(MATH,'SelectFloat',A=1,B=0,bPickA=g.get('RobotShielding',e,cls(E))));g.set('AimPitch',g.get('RobotAimPitch',e,cls(E)))
  g.if_(g.valid(pawn),update)
  g.event('BlueprintPostEvaluateAnimation',ANIM);pawn=g.pure(ANIM,'TryGetPawnOwner');g.if_(g.valid(pawn),lambda:g.call('RobotUpdateHitZones',g.cast(pawn,cls(E)),cls(E)));g.build()
  g=Graph(abp,'AnimGraph');g.tail=[]
  def node(kind,asset='',props=None,expose=()):
   return g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_'+kind},**({'asset':asset}if asset else {}),**({'props':props}if props else {}),expose=list(expose))
  move=node('BlendSpacePlayer',bs,expose=['X']);g.bind(move,{'X':g.get('GroundSpeed')})
  crouch=node('SequencePlayer',folder+'/'+title+'_CoverRifle')
  blend=node('BlendListByBool',props={'Node':'(BlendPose=((),()),BlendTime=(0.18,0.18))'})
  g.bind(blend,{'bActiveValue':g.get('Crouching'),'BlendPose_0':crouch.out('Pose'),'BlendPose_1':move.out('Pose')})
  shield=node('SequencePlayer',folder+'/'+title+'_ShieldUpper')
  layer=node('LayeredBoneBlend',props={'Node':'(BlendPoses=(()),BlendWeights=(0.0),LayerSetup=((BranchFilters=((BoneName=spine_01,BlendDepth=1)))),bMeshSpaceRotationBlend=True)'})
  g.bind(layer,{'BasePose':blend.out('Pose'),'BlendPoses_0':shield.out('Pose'),'BlendWeights_0':g.get('ShieldWeight')})
  slot=node('Slot',props={'Node':'(SlotName=DefaultSlot)'});g.bind(slot,{'Source':layer.out('Pose')})
  comp=node('LocalToComponentSpace');g.bind(comp,{'LocalPose':slot.out('Pose')})
  aim=node('ModifyBone',props={'Node':'(BoneToModify=(BoneName=spine_04),RotationMode=BMM_Additive,RotationSpace=BCS_ComponentSpace)'},expose=['Rotation'])
  g.bind(aim,{'ComponentPose':comp.out('ComponentPose'),'Rotation':g.pure(MATH,'MakeRotator',Roll=g.get('AimPitch'))})
  local=node('ComponentToLocalSpace');g.bind(local,{'ComponentPose':aim.out('Pose')})
  root=node('Root');g.bind(root,{'Result':local.out('Pose')});g.build()
  unreal.EditorAssetLibrary.save_asset(bs);unreal.EditorAssetLibrary.save_asset(abp)
  bp=BASE+'/Enemies/BP_Enemy'+role
  defaults(bp,'Mesh',RelativeLocation='(X=0,Y=0,Z=-90)',RelativeRotation='(Pitch=0,Yaw=-90,Roll=0)',RelativeScale3D='(X=1,Y=1,Z=1)',SkinnedAsset=path+'/SK_'+title,AnimClass=cls(abp),AnimationMode='AnimationBlueprint')
  defaults(bp,'CapsuleComponent',CapsuleRadius=radius,CapsuleHalfHeight=90)
  defaults(bp,'CharacterMovement',NavAgentProps=f'(AgentRadius={44 if role=="Tank" else 34},AgentHeight=180,bCanCrouch=True)',NavMovementProperties='(bUpdateNavAgentWithOwnersCollision=False)',CrouchedHalfHeight=70)
  defaults(bp,RobotMaterial=path+'/M_'+title,RobotMesh=path+'/SK_'+title,RobotAnimClass=cls(abp),VisualWidthScale=1,VisualHeightScale=1,CorpseSeconds=3,RobotFireClip=folder+'/'+title+'_MM_'+weapon+'_Fire',RobotHurtClip=folder+'/'+title+'_MM_HitReact_Front_Lgt_01',RobotDeathClip=folder+'/'+title+'_MM_Death_Front_01',RobotKnifeClip=folder+'/'+title+'_KnifeStrike')
  unreal.EditorAssetLibrary.save_asset(bp)


def robot_graphs():
 def mesh(g):return g.get('Mesh',owner=CHAR)
 def socket(g,name):return g.pure(SCENE,'GetSocketLocation',self=mesh(g),InSocketName=name)
 def attach(g,component,socketname):return g.do(SCENE,'K2_AttachToComponent',self=g.get(component),Parent=mesh(g),SocketName=socketname,LocationRule='SnapToTarget',RotationRule='SnapToTarget',ScaleRule='KeepWorld',bWeldSimulatedBodies=False)
 def montage(g,clip):return g.do(ANIM,'PlaySlotAnimationAsDynamicMontage',self=g.pure(SKEL,'GetAnimInstance',self=mesh(g)),Asset=clip,SlotNodeName='DefaultSlot',BlendInTime=.04,BlendOutTime=.12,InPlayRate=1,LoopCount=1,BlendOutTriggerTime=-1,InTimeToStartMontageAt=0)
 g=Graph(E,'ConfigureHitZones')
 capsule=g.get('CapsuleComponent',owner=CHAR)
 for channel in ['ECC_Visibility','ECC_GameTraceChannel1']:g.do(PRIM,'SetCollisionResponseToChannel',self=capsule,Channel=channel,NewResponse='ECR_Ignore')
 for name in ['Proxy','HeadVisual','TorsoVisual','LegsVisual']:
  g.do(PRIM,'SetCollisionEnabled',self=g.get(name),NewType='NoCollision');g.do(SCENE,'SetHiddenInGame',self=g.get(name),NewHidden=True,bPropagateToChildren=False)
 for name,a,b,r,group in ZONES:
  hit=g.get(name);g.do(PRIM,'SetCollisionEnabled',self=hit,NewType='QueryOnly');g.do(PRIM,'SetCollisionResponseToAllChannels',self=hit,NewResponse='ECR_Ignore')
  for channel in ['ECC_Visibility','ECC_GameTraceChannel1']:g.do(PRIM,'SetCollisionResponseToChannel',self=hit,Channel=channel,NewResponse='ECR_Block')
 g.call('RobotInitialize');g.build()
 g=Graph(E,'GetHitMultiplier');hit=g.inp('HitComponent')
 head=or_(g,g.op('EqualEqual_ObjectObject',hit,g.get('HeadHit')),g.pure('/Script/Engine.ActorComponent','ComponentHasTag',self=hit,Tag='Head'));leg=or_(g,g.op('EqualEqual_ObjectObject',hit,g.get('LegsHit')),g.pure('/Script/Engine.ActorComponent','ComponentHasTag',self=hit,Tag='Legs'))
 g.ret(Multiplier=g.pure(MATH,'SelectFloat',A=g.get('HeadMultiplier'),B=g.pure(MATH,'SelectFloat',A=g.get('LegMultiplier'),B=g.get('TorsoMultiplier'),bPickA=leg),bPickA=head));g.build()
 g=Graph(E,'RobotUpdateHitZones')
 def update_zones():
  for name,a,b,r,group in ZONES:
   start=socket(g,a);end=socket(g,b)
   if name=='HeadHit':end=g.op('Add_VectorVector',end,g.pure(MATH,'MakeVector',Z=12))
   mid=g.pure(MATH,'Multiply_VectorFloat',A=g.op('Add_VectorVector',start,end),B=.5)
   g.do(SCENE,'K2_SetWorldLocationAndRotation',self=g.get(name),NewLocation=mid,NewRotation=g.pure(MATH,'FindLookAtRotation',Start=start,Target=end),bSweep=False,bTeleport=True)
   width=g.pure(MATH,'SelectFloat',A=1.18,B=1,bPickA=eq(g,g.get('Kind'),2))
   length_=add(g,mul(g,distance(g,start,end),.5),r*.4)
   g.do(BOX,'SetBoxExtent',self=g.get(name),InBoxExtent=g.pure(MATH,'MakeVector',X=length_,Y=mul(g,r,width),Z=mul(g,r,width)),bUpdateOverlaps=False)
  # Retargeted hand axes differ from Manny; keep the weapon barrel on the saved aim ray.
  aim=g.pure(MATH,'SelectVector',A=g.get('ShotDirection'),B=g.pure(ACT,'GetActorForwardVector'),bPickA=g.op('Greater_DoubleDouble',g.pure(MATH,'VSize',A=g.get('ShotDirection')),0.1))
  g.do(SCENE,'K2_SetWorldRotation',self=g.get('TacticalGun'),NewRotation=g.pure(MATH,'MakeRotFromYZ',Y=aim,Z=g.pure(MATH,'MakeVector',Z=1)),bSweep=False,bTeleport=True)
  def shield_pose():
   pos=g.op('Add_VectorVector',socket(g,'hand_l'),g.op('Add_VectorVector',g.pure(MATH,'Multiply_VectorFloat',A=g.pure(ACT,'GetActorForwardVector'),B=22),'(X=0,Y=0,Z=-40)'))
   g.do(ACT,'K2_SetActorLocationAndRotation',self=g.get('ShieldActor'),NewLocation=pos,NewRotation=g.pure(ACT,'K2_GetActorRotation'),bSweep=False,bTeleport=True)
  g.if_(g.valid(g.get('ShieldActor')),shield_pose)
 g.if_(and_(g,g.get('RobotPresentationReady'),not_(g,g.get('Dead'))),update_zones);g.build()
 g=Graph(E,'RobotInitialize')
 g.do(SKEL,'SetSkeletalMeshAsset',self=mesh(g),NewMesh=g.get('RobotMesh'));g.do(SKEL,'SetAnimInstanceClass',self=mesh(g),NewClass=g.get('RobotAnimClass'))
 g.do(PRIM,'SetMaterial',self=mesh(g),ElementIndex=0,Material=g.get('RobotMaterial'))
 attach(g,'TacticalGun','WeaponSocket');attach(g,'TacticalKnife','KnifeSocket')
 # Hand-palm offset; weapon meshes point along local +Y.
 g.do(SCENE,'K2_SetRelativeLocationAndRotation',self=g.get('TacticalGun'),NewLocation='(X=-7,Y=2,Z=0)',NewRotation=g.pure(MATH,'MakeRotator',Yaw=90),bSweep=False,bTeleport=True)
 g.do(SCENE,'SetRelativeScale3D',self=g.get('TacticalGun'),NewScale3D='(X=1,Y=1,Z=1)')
 g.do('/Script/Engine.StaticMeshComponent','SetStaticMesh',self=g.get('TacticalGun'),NewMesh='/Game/Weapons/Rifle/Meshes/SM_Rifle')
 g.if_(eq(g,g.get('Kind'),1),lambda:g.do('/Script/Engine.StaticMeshComponent','SetStaticMesh',self=g.get('TacticalGun'),NewMesh='/Game/Weapons/Pistol/Meshes/SM_Pistol'))
 g.set('RobotPresentationReady',True);g.call('RobotUpdateHitZones');g.build()
 g=Graph(E,'RobotAttackFeedback');g.if_(and_(g,not_(g,g.get('Dead')),not_(g,g.get('TacticalMelee'))),lambda:montage(g,g.get('RobotFireClip')));g.build()
 g=Graph(E,'RobotHurtFeedback');g.if_(and_(g,not_(g,g.get('Dead')),g.op('Greater_DoubleDouble',g.get('Health'),0)),lambda:montage(g,g.get('RobotHurtClip')));g.build()
 g=Graph(E,'RobotDeathFeedback');g.do(SKEL,'PlayAnimation',self=mesh(g),NewAnimToPlay=g.get('RobotDeathClip'),bLooping=False);g.build()
 g=Graph(E,'UpdateCorpse');g.build() # authored death sequence; collision is already disabled by damage entry
 g=Graph(E,'RobotTick')
 def alive():
  g.set('RobotShielding',and_(g,g.valid(g.get('ShieldActor')),and_(g,g.get('ShieldDeployed'),not_(g,g.get('ShieldBroken')))))
  cover=and_(g,g.valid(g.get('ChosenCover')),and_(g,g.get('TacticalMoving'),g.op('Less_DoubleDouble',distance(g,g.loc(),g.get('MoveGoal')),160)))
  g.if_(cover,lambda:g.do(CHAR,'Crouch',bClientSimulation=False),lambda:g.do(CHAR,'UnCrouch',bClientSimulation=False))
  g.set('RobotCrouched',g.get('bIsCrouched',owner=CHAR))
  rot=g.pure(MATH,'Conv_VectorToRotator',InVec=g.get('ShotDirection'));pitch=g.pure(MATH,'BreakRotator',InRot=rot).out('Pitch')
  g.set('RobotAimPitch',g.pure(MATH,'FClamp',Value=pitch,Min=-45,Max=45))
  entered=and_(g,eq(g,g.get('AttackState'),1),not_(g,eq(g,g.get('RobotPreviousAttack'),1)))
  g.if_(and_(g,entered,eq(g,g.get('Kind'),1)),lambda:montage(g,g.get('RobotKnifeClip')))
  g.set('RobotPreviousAttack',g.get('AttackState'))
 g.if_(not_(g,g.get('Dead')),alive);g.build()
 # Inject calls immediately before feedback, idempotently across tactical and legacy graphs.
 for graph in run('inspect',E)['graphs']:
  for feedback,fn in [('OnAttackFeedback','RobotAttackFeedback'),('OnHurtFeedback','RobotHurtFeedback'),('OnDeathFeedback','RobotDeathFeedback')]:
   if any(n.get('function')==fn for n in graph['nodes']):continue
   for n in graph['nodes']:
    if n['node_class']=='K2Node_CallDelegate' and feedback in n['title'].replace(' ',''):
     g=Graph(E,graph['name']);g.tail=[];p=g.pure(cls(E),fn)
     for e in n['edges']:
      if e['direction']=='in' and e['pin']=='execute':g.links.append([e['node'],e['other_pin'],p.node,'execute'])
     g.links.append([p.node,'then',n['id'],'execute']);g.build(clear=False)
 graph=next(x for x in run('inspect',E)['graphs'] if x['name']=='EventGraph')
 if not any(n.get('function')=='RobotTick' for n in graph['nodes']):
  ev=next(n for n in graph['nodes'] if n['title'].startswith('Event Tick'))
  g=Graph(E);g.tail=[Pin(ev['id'],'then')];p=g.call('RobotTick')
  for edge in ev['edges']:
   if edge['direction']=='out' and edge['pin']=='then':g.links.append([p.node,'then',edge['node'],edge['other_pin']])
  g.build(clear=False)
 for asset_ in [E]+[BASE+'/Enemies/BP_Enemy'+x[0]for x in MODELS]:unreal.EditorAssetLibrary.save_asset(asset_)

robot_declarations();animation_blueprints();robot_graphs()
unreal.log('ROBOT_RUNTIME_READY')

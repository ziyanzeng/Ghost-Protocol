"""Port FabAssetLab's paired reload presentation onto Michael's components.

One-time migration. Preserve source weapon classes, original animation assets,
source inventory and all ammunition/transaction graphs. New named functions own
only visibility, attachment, animation playback and first-person framing.
"""
from pathlib import Path
import json,sys
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,signature,cls,component,ACT,MATH,SYS
PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
MASTER='/Game/_Project/Props/Weapons/BP_WeaponMaster'
RIFLE='/Game/_Project/Props/Weapons/BP_KA47_X'
PISTOL='/Game/_Project/Props/Weapons/BP_SKM_Pistol'
BASE='/Game/Alpha/Weapons/Presentation'
RIFLE_ABP=BASE+'/ABP_AlphaRifleHands';PISTOL_ABP='/Game/Variant_Shooter/Anims/ABP_FP_Pistol'
PACK='/Game/FirstPersonRifleAnimations';ANIMS=PACK+'/Animations/'
LAB='/Game/RelayNine/Armory/Animations/'
SK='/Script/Engine.SkeletalMeshComponent';SC='/Script/Engine.SceneComponent';PRIM='/Script/Engine.PrimitiveComponent';ANIM='/Script/Engine.AnimInstance';CAM='/Script/Engine.CameraComponent';COMP='/Script/Engine.ActorComponent'
before={p:run('inspect',p) for p in [PLAYER,MASTER]}
assert 'SyncAlphaWeaponPresentation' not in [g['name'] for g in before[PLAYER]['graphs']], 'Already migrated. Preserve subsequent edits.'

def variable(bp,name,typ='float',value=0,subtype=''):
    run('var',bp,name=name,type=typ,subtype=subtype,default=str(value),category='Alpha | Presentation')
def save(p):
    f=ROOT/'Content'/(p.removeprefix('/Game/')+'.uasset')
    if f.exists():f.chmod(f.stat().st_mode|0o200)
    assert u.EditorAssetLibrary.save_asset(p,False),p

def build_rifle_hands():
    factory=u.AnimBlueprintFactory();factory.set_editor_property('target_skeleton',u.load_asset(PACK+'/Demo/FirstPersonArms/Character/Mesh/SK_Mannequin_Arms_Skeleton'));factory.set_editor_property('parent_class',u.AnimInstance)
    if not u.EditorAssetLibrary.does_asset_exist(RIFLE_ABP):
        assert u.AssetToolsHelpers.get_asset_tools().create_asset('ABP_AlphaRifleHands',BASE,u.AnimBlueprint,factory)
    variable(RIFLE_ABP,'TravelSpeed')
    g=Graph(RIFLE_ABP);ev=g.event('BlueprintUpdateAnimation',ANIM);owner=g.pure(ANIM,'GetOwningActor')
    def update():
        speed=g.pure(MATH,'VSizeXY',A=g.pure(ACT,'GetVelocity',self=owner))
        g.set('TravelSpeed',g.pure(MATH,'FInterpTo',Current=g.get('TravelSpeed'),Target=speed,DeltaTime=ev.out('DeltaTimeX'),InterpSpeed=9))
    g.if_(g.valid(owner),update);g.build()
    bs=BASE+'/BS_AlphaRifleHands'
    run('blendspace',bs,skeleton=PACK+'/Demo/FirstPersonArms/Character/Mesh/SK_Mannequin_Arms_Skeleton',samples=[dict(speed=v,animation=ANIMS+'AS_Rifle_'+n) for v,n in [(0,'Idle'),(270,'Walk'),(450,'Sprint')]])
    blend=u.load_asset(bs);axes=blend.get_editor_property('blend_parameters');axes[0].set_editor_property('display_name','Speed');axes[0].set_editor_property('min',0.);axes[0].set_editor_property('max',450.);blend.set_editor_property('blend_parameters',axes)
    g=Graph(RIFLE_ABP,'AnimGraph');g.tail=[]
    moving=g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_BlendSpacePlayer','asset':bs,'expose':['X']});g.bind(moving,{'X':g.get('TravelSpeed')})
    slot=g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_Slot','props':{'Node':'(SlotName=DefaultSlot)'}});g.bind(slot,{'Source':moving.out('Pose')})
    g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_Root'}),{'Result':slot.out('Pose')});g.build();save(bs);save(RIFLE_ABP)

build_rifle_hands()
for name in ['AlphaRifleHands','AlphaRifleGloves']:
    component(PLAYER,name,SK,bHiddenInGame='true',bOnlyOwnerSee='true',CastShadow='false',bCanEverAffectNavigation='false',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)')
variable(PLAYER,'AlphaPresentationWeapon','object','None',cls(MASTER))
for name,typ,value,subtype in [
 ('AlphaRiflePresentation','bool','false',''),('AlphaViewShown','bool','false',''),('AlphaViewInitialized','bool','false',''),
 ('AlphaReloadDuration','float',0,''),('AlphaReloadEndsAt','float',0,''),('AlphaRestFOV','float',70,''),('AlphaRestScale','float',.4,''),
 ('AlphaReloadClip','object','None','/Script/Engine.AnimSequence'),('AlphaMechanicsClip','object','None','/Script/Engine.AnimSequence'),
 ('AlphaReloadMontage','object','None','/Script/Engine.AnimMontage'),('AlphaReloadInstance','object','None',ANIM)]:variable(MASTER,name,typ,value,subtype)
for name in ['ConfigureAlphaPresentation','StopAlphaPresentation','StartAlphaReloadPresentation','PlayAlphaReloadPresentation','FinishAlphaReloadPresentation','TickAlphaReloadPresentation','PlayAlphaFirePresentation','UpdateAlphaPresentation']:signature(MASTER,name)
signature(PLAYER,'SyncAlphaWeaponPresentation')

def owner(g):return g.cast(g.pure(COMP,'GetOwner'),cls(PLAYER))
def get(g,p,n):return g.get(n,p,cls(PLAYER))
def show(g,c,value):
    g.do(SC,'SetHiddenInGame',self=c,NewHidden=not value,bPropagateToChildren=False)
    g.do(SC,'SetVisibility',self=c,bNewVisibility=value,bPropagateToChildren=False)
def attach(g,c,parent,socket='None'):
    g.do(SC,'K2_AttachToComponent',self=c,Parent=parent,SocketName=socket,LocationRule='SnapToTarget',RotationRule='SnapToTarget',ScaleRule='SnapToTarget',bWeldSimulatedBodies=False)
def transform(g,c,position,rotation):g.do(SC,'K2_SetRelativeLocationAndRotation',self=c,NewLocation=position,NewRotation=rotation,bSweep=False,bTeleport=True)
def camera(g,p):return get(g,p,'FirstPersonCamera')
def stop_montage(g):
    g.if_(g.op('BooleanAND',g.valid(g.get('AlphaReloadInstance')),g.valid(g.get('AlphaReloadMontage'))),lambda:g.do(ANIM,'Montage_Stop',self=g.get('AlphaReloadInstance'),InBlendOutTime=.06,Montage=g.get('AlphaReloadMontage')))
    g.set('AlphaReloadMontage','None');g.set('AlphaReloadInstance','None')

g=Graph(PLAYER,'SyncAlphaWeaponPresentation');active=g.get('Active Weapon Component');old=g.get('AlphaPresentationWeapon')
def clear():
    g.if_(g.valid(old),lambda:g.call('StopAlphaPresentation',old,cls(MASTER)))
    g.set('AlphaPresentationWeapon','None')
def sync():
    def change():
        clear();g.set('AlphaPresentationWeapon',active);g.call('ConfigureAlphaPresentation',active,cls(MASTER))
    g.if_(g.op('NotEqual_ObjectObject',active,old),change)
live=g.op('BooleanAND',g.get('AlphaRunActive'),g.op('Greater_DoubleDouble',g.get('Current HP'),0))
g.if_(g.op('BooleanAND',live,g.valid(active)),sync,clear)
g.node('comment',text='One presentation owner follows the existing Active Weapon Component. Switching stops only the old view; inventory, reload timer and reserve accounting stay in the source component module.',x=-400,y=-400,w=2100,h=140);g.build()

g=Graph(MASTER,'UpdateAlphaPresentation');p=owner(g);g.call('SyncAlphaWeaponPresentation',p,cls(PLAYER));g.if_(g.get('AlphaViewShown'),lambda:g.call('TickAlphaReloadPresentation'));g.build()

g=Graph(MASTER,'ConfigureAlphaPresentation');p=owner(g);cam=camera(g,p);fp=get(g,p,'FirstPersonMesh');hands=get(g,p,'AlphaRifleHands');gloves=get(g,p,'AlphaRifleGloves')
g.set('AlphaRestFOV',g.get('FirstPersonFieldOfView',cam,CAM));g.set('AlphaRestScale',g.get('FirstPersonScale',cam,CAM))
def rifle():
    g.do(SK,'SetAnimInstanceClass',self=g.get('Mesh',p,'/Script/Engine.Character'),NewClass=cls('/Game/Variant_Shooter/Anims/ABP_TP_Rifle'))
    g.do(SK,'SetAnimInstanceClass',self=fp,NewClass=cls('/Game/Variant_Shooter/Anims/ABP_FP_Weapon'))
    show(g,fp,False)
    def initialize():
        g.do(SK,'SetSkeletalMeshAsset',self=hands,NewMesh=PACK+'/Hands/Female/SKM_FirstPersonHand_Female')
        g.do(SK,'SetAnimInstanceClass',self=hands,NewClass=cls(RIFLE_ABP))
        g.do(SK,'SetSkeletalMeshAsset',self=gloves,NewMesh=PACK+'/Hands/Female/SKM_GlovesHalf_Female')
        g.do(SK,'SetSkeletalMeshAsset',self=g.self,NewMesh='/Game/RelayNine/Armory/Deadghost/SK_DeadghostKA47')
    g.if_(g.pure(MATH,'Not_PreBool',A=g.get('AlphaViewInitialized')),initialize)
    attach(g,hands,cam)
    inv=g.op('Divide_VectorVector','(X=1,Y=1,Z=1)',g.pure(SC,'K2_GetComponentScale',self=cam))
    g.do(SC,'SetRelativeScale3D',self=hands,NewScale3D=inv)
    transform(g,hands,g.op('Multiply_VectorVector',inv,'(X=10,Y=0,Z=-162)'),g.pure(MATH,'MakeRotator',Yaw=-90.))
    attach(g,gloves,hands);g.do('/Script/Engine.SkinnedMeshComponent','SetLeaderPoseComponent',self=gloves,NewLeaderBoneComponent=hands,bForceUpdate=True,bInFollowerShouldTickPose=False)
    attach(g,g.self,hands,'hand_r');rot=u.Quat(-.1005,-.0861,.9863,.0983).rotator()
    transform(g,g.self,'(X=-8.6637,Y=2.8387,Z=.8274)',g.pure(MATH,'MakeRotator',Pitch=rot.pitch,Yaw=rot.yaw,Roll=rot.roll))
    for c in [hands,gloves,g.self]:g.do(PRIM,'SetFirstPersonPrimitiveType',self=c,Value='FirstPerson');show(g,c,True)
    for i,m in enumerate(u.load_asset('/Game/RelayNine/Armory/Deadghost/SK_DeadghostKA47').materials):g.do(PRIM,'SetMaterial',self=g.self,ElementIndex=i,Material=m.material_interface.get_path_name())
    g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=ANIMS+'Weapons/AS_Weapon_Rifle_Idle',bLooping=True)
def pistol():
    g.do(SK,'SetAnimInstanceClass',self=g.get('Mesh',p,'/Script/Engine.Character'),NewClass=cls('/Game/Variant_Shooter/Anims/ABP_TP_Pistol'))
    show(g,hands,False);show(g,gloves,False);show(g,fp,True)
    g.do(SK,'SetAnimInstanceClass',self=fp,NewClass=cls(PISTOL_ABP))
    g.do(SK,'SetSkeletalMeshAsset',self=g.self,NewMesh=LAB+'SK_FP_Pistol')
    g.do(PRIM,'SetMaterial',self=g.self,ElementIndex=0,Material='/Game/FPS_Weapon_Bundle/Weapons/UE_StarterWeapons/Pistol/Materials/MI_Weapon_Pistol')
    attach(g,g.self,fp,'hand_r');transform(g,g.self,'(X=-7.012,Y=2.049,Z=0)',g.pure(MATH,'MakeRotator',Yaw=90.))
    g.do(PRIM,'SetFirstPersonPrimitiveType',self=g.self,Value='FirstPerson');show(g,g.self,True)
    g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=LAB+'A_FP_Pistol_Magazine',bLooping=False);g.do(SK,'SetPosition',self=g.self,InPos=0,bFireNotifies=False);g.do(SK,'Stop',self=g.self)
g.if_(g.get('AlphaRiflePresentation'),rifle,pistol)
g.set('AlphaViewInitialized',True);g.set('AlphaViewShown',True)
g.if_(g.get('Reloading'),lambda:g.call('PlayAlphaReloadPresentation'));g.build()

g=Graph(MASTER,'StopAlphaPresentation');p=owner(g);cam=camera(g,p)
def stow():
    stop_montage(g)
    for n in ['AlphaRifleHands','AlphaRifleGloves']:show(g,get(g,p,n),False)
    show(g,get(g,p,'FirstPersonMesh'),True)
    g.do(CAM,'SetFirstPersonFieldOfView',self=cam,InFirstPersonFieldOfView=g.get('AlphaRestFOV'))
    g.do(CAM,'SetFirstPersonScale',self=cam,InFirstPersonScale=g.get('AlphaRestScale'))
    g.set('AlphaViewShown',False)
g.if_(g.get('AlphaViewShown'),stow);g.build()

g=Graph(MASTER,'StartAlphaReloadPresentation')
duration=g.op('Divide_DoubleDouble',g.get('Base Reload Seconds'),g.pure(MATH,'FMax',A=g.get('Reload Speed Multiplier'),B=.01))
g.set('AlphaReloadDuration',duration);g.set('AlphaReloadEndsAt',g.op('Add_DoubleDouble',g.now(),g.get('AlphaReloadDuration')))
def pair(suffix):g.set('AlphaReloadClip',ANIMS+'AS_Rifle_Reload'+suffix);g.set('AlphaMechanicsClip',ANIMS+'Weapons/AS_Weapon_Rifle_Reload'+suffix)
def rifle_pair():g.if_(g.op('LessEqual_IntInt',g.get('Magazine Ammo'),0),lambda:pair('_Empty'),lambda:pair(''))
def pistol_pair():g.set('AlphaReloadClip',LAB+'A_FP_Pistol_Reload');g.set('AlphaMechanicsClip',LAB+'A_FP_Pistol_Magazine')
g.if_(g.get('AlphaRiflePresentation'),rifle_pair,pistol_pair);g.call('PlayAlphaReloadPresentation');g.build()

g=Graph(MASTER,'PlayAlphaReloadPresentation');p=owner(g)
def play():
    def choose(n):g.set('AlphaReloadInstance',g.pure(SK,'GetAnimInstance',self=get(g,p,n)))
    g.if_(g.get('AlphaRiflePresentation'),lambda:choose('AlphaRifleHands'),lambda:choose('FirstPersonMesh'))
    rate=g.op('Divide_DoubleDouble',g.pure('/Script/Engine.AnimSequenceBase','GetPlayLength',self=g.get('AlphaReloadClip')),g.pure(MATH,'FMax',A=g.get('AlphaReloadDuration'),B=.01))
    elapsed=g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.now(),g.op('Subtract_DoubleDouble',g.get('AlphaReloadEndsAt'),g.get('AlphaReloadDuration'))),B=0)
    def hands():
        montage=g.do(ANIM,'PlaySlotAnimationAsDynamicMontage',self=g.get('AlphaReloadInstance'),Asset=g.get('AlphaReloadClip'),SlotNodeName=g.pure(MATH,'SelectName',A='DefaultSlot',B='Arms',bPickA=g.get('AlphaRiflePresentation')),BlendInTime=.045,BlendOutTime=.09,InPlayRate=rate,LoopCount=1,InTimeToStartMontageAt=g.op('Multiply_DoubleDouble',elapsed,rate));g.set('AlphaReloadMontage',montage)
    g.if_(g.valid(g.get('AlphaReloadInstance')),hands)
    gun_rate=g.op('Divide_DoubleDouble',g.pure('/Script/Engine.AnimSequenceBase','GetPlayLength',self=g.get('AlphaMechanicsClip')),g.pure(MATH,'FMax',A=g.get('AlphaReloadDuration'),B=.01))
    g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=g.get('AlphaMechanicsClip'),bLooping=False);g.do(SK,'SetPlayRate',self=g.self,Rate=gun_rate);g.do(SK,'SetPosition',self=g.self,InPos=g.op('Multiply_DoubleDouble',elapsed,gun_rate),bFireNotifies=False)
g.if_(g.op('BooleanAND',g.get('AlphaViewShown'),g.get('Reloading')),play);g.build()

g=Graph(MASTER,'FinishAlphaReloadPresentation')
def finish():
    stop_montage(g)
    def rifle_ready():g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=ANIMS+'Weapons/AS_Weapon_Rifle_Idle',bLooping=True);g.do(SK,'SetPlayRate',self=g.self,Rate=1.)
    def pistol_ready():g.do(SK,'SetPosition',self=g.self,InPos=0,bFireNotifies=False);g.do(SK,'Stop',self=g.self)
    g.if_(g.get('AlphaRiflePresentation'),rifle_ready,pistol_ready)
    g.if_(g.get('AlphaViewShown'),lambda:g.call('TickAlphaReloadPresentation'))
g.if_(g.get('AlphaViewInitialized'),finish);g.build()

g=Graph(MASTER,'TickAlphaReloadPresentation');p=owner(g);cam=camera(g,p)
remaining=g.op('Subtract_DoubleDouble',g.get('AlphaReloadEndsAt'),g.now());elapsed=g.op('Subtract_DoubleDouble',g.get('AlphaReloadDuration'),remaining)
t=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',g.pure(MATH,'FMin',A=remaining,B=elapsed),.17),Min=0,Max=1)
smooth=g.op('Multiply_DoubleDouble',g.op('Multiply_DoubleDouble',t,t),g.op('Subtract_DoubleDouble',3.,g.op('Multiply_DoubleDouble',2.,t)))
a=g.pure(MATH,'SelectFloat',A=smooth,B=0.,bPickA=g.get('Reloading'))
def rifle_frame():
    pos=g.pure(MATH,'VLerp',A='(X=10,Y=0,Z=-162)',B='(X=21,Y=0,Z=-157)',Alpha=a)
    g.do(SC,'K2_SetRelativeLocation',self=get(g,p,'AlphaRifleHands'),NewLocation=g.op('Divide_VectorVector',pos,g.pure(SC,'K2_GetComponentScale',self=cam)),bSweep=False,bTeleport=True)
def pistol_frame():
    def blend(start,end):return g.op('Add_DoubleDouble',start,g.op('Multiply_DoubleDouble',a,g.op('Subtract_DoubleDouble',end,start)))
    g.do(CAM,'SetFirstPersonFieldOfView',self=cam,InFirstPersonFieldOfView=blend(g.get('AlphaRestFOV'),84.))
    g.do(CAM,'SetFirstPersonScale',self=cam,InFirstPersonScale=blend(g.get('AlphaRestScale'),.95))
g.if_(g.get('AlphaRiflePresentation'),rifle_frame,pistol_frame);g.build()

g=Graph(MASTER,'PlayAlphaFirePresentation');p=owner(g)
def fire():
    instance=g.pure(SK,'GetAnimInstance',self=get(g,p,'AlphaRifleHands'))
    g.if_(g.valid(instance),lambda:g.do(ANIM,'PlaySlotAnimationAsDynamicMontage',self=instance,Asset=ANIMS+'AS_Rifle_Fire',SlotNodeName='DefaultSlot',BlendInTime=.018,BlendOutTime=.06,InPlayRate=1.,LoopCount=1))
    g.do(SK,'PlayAnimation',self=g.self,NewAnimToPlay=ANIMS+'Weapons/AS_Weapon_Rifle_Fire',bLooping=False);g.do(SK,'SetPlayRate',self=g.self,Rate=1.)
g.if_(g.op('BooleanAND',g.get('AlphaViewShown'),g.get('AlphaRiflePresentation')),fire);g.build()

def hook(bp,graph_name,node_id,method,before_node=False):
    desc=next(x for x in run('inspect',bp)['graphs'] if x['name']==graph_name);node=next(n for n in desc['nodes'] if n['id']==node_id)
    g=Graph(bp,graph_name)
    if before_node:
        edges=[e for e in node['edges'] if e['direction']=='in' and e['pin']=='execute'];assert len(edges)==1
        g.tail=[Pin(edges[0]['node'],edges[0]['other_pin'])];g.call(method);g.links += [[p.node,p.name,node_id,'execute'] for p in g.tail]
    else:
        edges=[e for e in node['edges'] if e['direction']=='out' and e['pin']=='then'];g.tail=[Pin(node_id,'then')];g.call(method)
        g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)

def by_function(graph_name,function):return next(n['id'] for q in run('inspect',MASTER)['graphs'] if q['name']==graph_name for n in q['nodes'] if n.get('function')==function)
hook(MASTER,'EventGraph',by_function('EventGraph','UpdateFiring'),'UpdateAlphaPresentation',True)
hook(MASTER,'BeginReload',by_function('BeginReload','K2_SetTimer'),'StartAlphaReloadPresentation')
finish_node=next(n['id'] for q in before[MASTER]['graphs'] if q['name']=='CompleteReload' for n in q['nodes'] if n.get('title')=='Set Reloading')
hook(MASTER,'CompleteReload',finish_node,'FinishAlphaReloadPresentation')
hook(MASTER,'TryFire',by_function('TryFire','FireFromCamera'),'PlayAlphaFirePresentation')
run('defaults',RIFLE,props={'AlphaRiflePresentation':'true'})
for p,old in before.items():
    new=run('inspect',p)
    for graph in old['graphs']:
        current=next(x for x in new['graphs'] if x['name']==graph['name'])
        assert {n['id'] for n in graph['nodes']}.issubset({n['id'] for n in current['nodes']}),(p,graph['name'])
for p in [MASTER,PLAYER,RIFLE,PISTOL]:save(p)
(ROOT/'Saved/Alpha/reload-presentation-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,ammo_graph_nodes_retained=True,source_presentation_assets_unchanged=True,visual_acceptance='pending',imported_source='FabAssetLab paired Epic pistol and xidePunk rifle presentation'),indent=2))

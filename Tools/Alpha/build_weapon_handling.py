"""Model-specific support-hand IK and whole-assembly holster/draw transitions."""
from shop_common import *
from blueprint_patches import prefix,append,inspect_graph,save
SC='/Script/Engine.SceneComponent';ANIM='/Script/Engine.AnimInstance';SK='/Script/Engine.SkeletalMeshComponent'
ABP='/Game/Alpha/Weapons/Presentation/ABP_AlphaRifleHands';V='/Script/CoreUObject.Vector'
for n,t,v in [('SwitchPhase','int',0),('PendingCarriedSlot','int',1),('SwitchStartedAt','float',0),('SwitchingWeapon','bool','false')]:var(P,n,t,v)
for fn,ins in [('BeginCarriedSwitch',[param('Slot','int')]),('ApplyCarriedSlot',[param('Slot','int')]),('UpdateCarriedSwitch',[]),('ResetCarriedSwitch',[])]:signature(P,fn,ins)
def apply_slot(g):
 wp=g.cast(g.pure(MATH,'SelectObject',A=g.get('CarriedSlot1'),B=g.get('CarriedSlot2'),bSelectA=eq(g,g.inp('Slot'),1)),cls(W))
 g.if_(g.valid(wp),lambda:(g.set('ActiveCarriedSlot',g.inp('Slot')),g.call('SelectTeamWeapon',WeaponType=g.get('Weapon Class',wp,cls(W)))))
g=Graph(P,'ApplyCarriedSlot');apply_slot(g);g.build()
g=Graph(P,'ResetCarriedSwitch');g.set('SwitchingWeapon',False);g.set('SwitchPhase',0);g.build()
g=Graph(P,'BeginCarriedSwitch');g.set('PendingCarriedSlot',g.inp('Slot'));g.set('SwitchingWeapon',True);g.set('SwitchPhase',1);g.set('SwitchStartedAt',g.now());g.call('ResetAlphaAim');g.call('StopFiring',g.get('Active Weapon Component'),cls(W));g.build()
g=Graph(P,'SelectCarriedSlot');pc=g.cast(g.pure(PAWN,'GetController'),cls(C));slot=g.pure(MATH,'SelectObject',A=g.get('CarriedSlot1'),B=g.get('CarriedSlot2'),bSelectA=eq(g,g.inp('Slot'),1));flow=g.get('FlowState',pc,cls(C))
allowed=both(g,g.get('AlphaRunActive'),both(g,g.op('Greater_DoubleDouble',g.get('Current HP'),0),both(g,g.op('BooleanOR',eq(g,flow,1),eq(g,flow,3)),both(g,g.op('BooleanOR',eq(g,g.inp('Slot'),1),eq(g,g.inp('Slot'),2)),g.valid(slot)))))
def select():
 def combat():
  g.if_(both(g,g.pure(MATH,'Not_PreBool',A=g.get('SwitchingWeapon')),g.op('NotEqual_ObjectObject',slot,g.get('Active Weapon Component'))),lambda:g.call('BeginCarriedSwitch',Slot=g.inp('Slot')))
 g.if_(eq(g,flow,1),combat,lambda:(g.call('ResetCarriedSwitch'),g.call('ApplyCarriedSlot',Slot=g.inp('Slot'))))
g.if_(allowed,select);g.build()
g=Graph(P,'UpdateCarriedSwitch')
def update():
 pc=g.cast(g.pure(PAWN,'GetController'),cls(C));live=both(g,eq(g,g.get('FlowState',pc,cls(C)),1),g.op('Greater_DoubleDouble',g.get('Current HP'),0))
 def active():
  t=g.op('Subtract_DoubleDouble',g.now(),g.get('SwitchStartedAt'))
  def midpoint():
   g.call('ApplyCarriedSlot',Slot=g.get('PendingCarriedSlot'));g.set('SwitchPhase',2);g.set('SwitchStartedAt',g.now())
  g.if_(both(g,eq(g,g.get('SwitchPhase'),1),g.op('GreaterEqual_DoubleDouble',t,.16)),midpoint)
  duration=g.pure(MATH,'SelectFloat',A=.16,B=.24,bPickA=eq(g,g.get('SwitchPhase'),1));a=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('SwitchStartedAt')),duration),Min=0,Max=1)
  smooth=g.op('Multiply_DoubleDouble',g.op('Multiply_DoubleDouble',a,a),g.op('Subtract_DoubleDouble',3,g.op('Multiply_DoubleDouble',2,a)))
  amount=g.pure(MATH,'SelectFloat',A=smooth,B=g.op('Subtract_DoubleDouble',1,smooth),bPickA=eq(g,g.get('SwitchPhase'),1))
  gun=g.get('Active Weapon Component');view=g.cast(g.pure(MATH,'SelectObject',A=g.get('AlphaRifleHands'),B=g.get('FirstPersonMesh'),bSelectA=g.get('AlphaRiflePresentation',gun,cls(W))),SC)
  offset=g.pure(MATH,'MakeVector',X=g.op('Multiply_DoubleDouble',amount,-8),Y=g.op('Multiply_DoubleDouble',amount,5),Z=g.op('Multiply_DoubleDouble',amount,-55))
  g.do(SC,'K2_SetRelativeLocation',self=view,NewLocation=g.op('Add_VectorVector',g.get('RelativeLocation',view,SC),offset),bSweep=False,bTeleport=True)
  g.if_(both(g,eq(g,g.get('SwitchPhase'),2),g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('SwitchStartedAt')),.24)),lambda:g.call('ResetCarriedSwitch'))
 g.if_(live,active,lambda:(g.call('ResetCarriedSwitch'),g.call('ResetAlphaAim')))
g.if_(g.get('SwitchingWeapon'),update);g.build()
old=inspect_graph(W,'UpdateAlphaPresentation')
if not any(n.get('function')=='UpdateCarriedSwitch' for n in old['nodes']):
 append(W,'UpdateAlphaPresentation',lambda g:g.if_(g.get('AlphaViewShown'),lambda:g.call('UpdateCarriedSwitch',g.cast(g.pure('/Script/Engine.ActorComponent','GetOwner'),cls(P)),cls(P))))
 prefix(P,'InitializeAlphaRun',lambda g:g.call('ResetCarriedSwitch'))
 for fn in ['StartFiring','BeginReload']:
  old=inspect_graph(W,fn);entry=next(n for n in old['nodes'] if n['node_class']=='K2Node_FunctionEntry');edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then'];g=Graph(W,fn);g.tail=[Pin(entry['id'],'then')]
  p=g.cast(g.pure('/Script/Engine.ActorComponent','GetOwner'),cls(P));branch=g.exec(g.bind(g.node('branch'),{'Condition':g.get('SwitchingWeapon',p,cls(P))}));g.links += [[branch.node,'else',e['node'],e['other_pin']] for e in edges];g.build(clear=False)
# IK tracks the support hand in right-hand bone space, so there is no world-space one-frame lag.
for n,t,v,sub in [('SupportHandTarget','struct','(X=0,Y=0,Z=0)',V),('SupportHandAlpha','float',0,''),('SupportHandWeaponPoint','struct','(X=3.5,Y=24,Z=0.5)',V)]:
 var(ABP,n,t,v,sub)
var(W,'AlphaSupportHandPoint','struct','(X=3.5,Y=24,Z=0.5)',V)
signature(ABP,'UpdateSupportHand')
g=Graph(ABP,'UpdateSupportHand');owner=g.pure(ANIM,'GetOwningActor');g.set('SupportHandAlpha',0)
def support():
 p=g.cast(owner,cls(P));wp=g.get('Active Weapon Component',p,cls(P))
 def valid():
  g.set('SupportHandTarget',g.pure(MATH,'TransformLocation',T=g.pure(SC,'GetRelativeTransform',self=wp),Location=g.get('AlphaSupportHandPoint',wp,cls(W))))
  g.set('SupportHandAlpha',g.pure(MATH,'SelectFloat',A=0,B=1,bPickA=g.get('Reloading',wp,cls(W))))
 g.if_(g.valid(wp),valid)
g.if_(g.valid(owner),support);g.build()
old=inspect_graph(ABP,'EventGraph')
if not any(n.get('function')=='UpdateSupportHand' for n in old['nodes']):append(ABP,'EventGraph',lambda g:g.call('UpdateSupportHand'))
# Preserve the authored palm orientation while solving the arm. Maintaining the
# hand's relative forearm rotation rolled the fingers away from the handguard.
g=Graph(ABP,'AnimGraph');g.tail=[]
blend=g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_BlendSpacePlayer','asset':'/Game/Alpha/Weapons/Presentation/BS_AlphaRifleHands','expose':['X']}),{'X':g.get('TravelSpeed')})
slot=g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_Slot','props':{'Node':'(SlotName=DefaultSlot)'}}),{'Source':blend.out('Pose')})
cs=g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_LocalToComponentSpace'}),{'LocalPose':slot.out('Pose')})
ik=g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_TwoBoneIK','props':{'Node':'(IKBone=(BoneName=hand_l),EffectorLocationSpace=BCS_BoneSpace,EffectorTarget=(BoneReference=(BoneName=hand_r)),JointTargetLocationSpace=BCS_ComponentSpace,JointTargetLocation=(X=20,Y=-65,Z=105),bMaintainEffectorRelRot=False,bAllowStretching=False)'},'expose':['Alpha','EffectorLocation']}),{'ComponentPose':cs.out('ComponentPose'),'Alpha':g.get('SupportHandAlpha'),'EffectorLocation':g.get('SupportHandTarget')})
local=g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_ComponentToLocalSpace'}),{'ComponentPose':ik.out('Pose')})
g.bind(g.node('anim',**{'class':'/Script/AnimGraph.AnimGraphNode_Root'}),{'Result':local.out('Pose')});g.build()
# Reduce muzzle flashes at their source, especially the high-rate drum weapon.
defaults(W,AlphaSupportHandPoint='(X=3.5,Y=24,Z=0.5)')
defaults('/Game/_Project/Props/Weapons/BP_KA47_X',AlphaSupportHandPoint='(X=2.5,Y=20,Z=-1.5)')
defaults('/Game/_Project/Props/Weapons/BP_MachineGun',AlphaNiagaraMuzzleScale=.10,AlphaSupportHandPoint='(X=2.5,Y=22,Z=0)')
defaults('/Game/_Project/Props/Weapons/BP_Shotgun',AlphaNiagaraMuzzleScale=.22,AlphaSupportHandPoint='(X=2.5,Y=25,Z=-1.5)')
old=inspect_graph(W,'PlayAlphaShotFeedback');g=Graph(W,'PlayAlphaShotFeedback');g.tail=[]
for n in old['nodes']:
 if n.get('function') in ['MakeTransform','SpawnEmitterAttached']:
  scale=.22 if n.get('function')=='MakeTransform' else .08
  vector=g.pure(MATH,'MakeVector',X=scale,Y=scale,Z=scale);g.links.append([vector.node,vector.name,n['id'],'Scale'])
g.build(clear=False)
for a in [P,W,ABP,'/Game/_Project/Props/Weapons/BP_KA47_X','/Game/_Project/Props/Weapons/BP_MachineGun','/Game/_Project/Props/Weapons/BP_Shotgun']:safe_save(a)
(ROOT/'Saved/Presentation/handling-authoring.json').write_text(json.dumps({a:run('compile',a) for a in [P,W,ABP]},indent=2))

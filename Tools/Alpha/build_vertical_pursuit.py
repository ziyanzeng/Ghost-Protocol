"""Add bounded, swept mantling and reachable fallback goals to existing enemy AI.

Authoring only. All runtime behavior is stored in ordinary Blueprint graphs.
Preserves the original combat, damage, wave and behavior-tree nodes.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,signature,param,ACT,CHAR,PAWN,AI,BB,SYS,GAME,MATH,ARRAY,NAV,defaults
from blueprint_patches import append,prefix,save,inspect_graph
E='/Game/GroupB/Enemies/BP_EnemyBase'; LINK='/Game/GroupB/AI/BP_ClimbApproach'
MOVE='/Script/Engine.CharacterMovementComponent';CAP='/Script/Engine.CapsuleComponent';PATH='/Script/NavigationSystem.NavigationPath'
V='/Script/CoreUObject.Vector'
run('create',LINK,parent=ACT)
run('var',LINK,name='Landing',type='struct',subtype=V,default='(X=0,Y=0,Z=0)',category='Traversal')
defaults(LINK,bHidden=True,bCanBeDamaged=False)
existing=run('inspect',E)
before_path=ROOT/'Saved/Vertical/enemy-before.json'
if not before_path.exists():before_path.write_text(json.dumps(existing,indent=2))
vars=[('VerticalActive','bool','false',''),('VerticalClimbing','bool','false',''),
 ('VerticalMode','int',0,''),('VerticalNextPlan','float',0,''),('VerticalBestScore','float',1e12,''),
 ('VerticalNextThreat','float',0,''),('VerticalClimbStartTime','float',0,''),('VerticalClimbCooldown','float',0,''),
 ('VerticalClimbCount','int',0,''),('VerticalThreatCount','int',0,''),
 ('VerticalMaxClimbHeight','float',230,''),('VerticalClimbDuration','float',.9,''),
 ('VerticalGoal','struct','(X=0,Y=0,Z=0)',V),('VerticalTargetFeet','struct','(X=0,Y=0,Z=0)',V),
 ('VerticalClimbStart','struct','(X=0,Y=0,Z=0)',V),('VerticalClimbMiddle','struct','(X=0,Y=0,Z=0)',V),
 ('VerticalClimbEnd','struct','(X=0,Y=0,Z=0)',V),('VerticalChosenLink','object','None',cls(LINK))]
names={v['name'] for v in existing['variables']}
for n,t,val,sub in vars:
 if n not in names:run('var',E,name=n,type=t,subtype=sub,default=str(val),category='Alpha | Vertical Pursuit')
for f in ['UpdateVerticalPursuit','PlanVerticalPursuit','ChooseVerticalClimb','StartVerticalClimb','TickVerticalClimb','StopVerticalClimb','PlayVerticalThreat']:
 signature(E,f)
signature(E,'ConsiderVerticalGround',[param('Candidate','struct',V)])

def AND(g,a,b):return g.op('BooleanAND',a,b)
def OR(g,a,b):return g.op('BooleanOR',a,b)
def NOT(g,x):return g.pure(MATH,'Not_PreBool',A=x)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def sub(g,a,b):return g.op('Subtract_DoubleDouble',a,b)
def mul(g,a,b):return g.op('Multiply_DoubleDouble',a,b)
def va(g,a,b):return g.op('Add_VectorVector',a,b)
def vs(g,a,b):return g.op('Subtract_VectorVector',a,b)
def vec(g,x=0,y=0,z=0):return g.pure(MATH,'MakeVector',X=x,Y=y,Z=z)
def z(g,v):return g.pure(MATH,'BreakVector',InVec=v).out('Z')
def xy(g,a,b):return g.pure(MATH,'VSizeXY',A=vs(g,a,b))
def dist(g,a,b):return g.pure(MATH,'Vector_Distance',V1=a,V2=b)
def abs_(g,a):return g.pure(MATH,'Abs',A=a)
def lt(g,a,b):return g.op('Less_DoubleDouble',a,b)
def gt(g,a,b):return g.op('Greater_DoubleDouble',a,b)
def due(g,name):return g.op('GreaterEqual_DoubleDouble',g.now(),g.get(name))
def hh(g):return g.pure(CAP,'GetScaledCapsuleHalfHeight',self=g.get('CapsuleComponent',owner=CHAR))
def radius(g):return g.pure(CAP,'GetScaledCapsuleRadius',self=g.get('CapsuleComponent',owner=CHAR))
def live(g):return AND(g,g.get('AlphaPursuitPolicy'),AND(g,g.get('CombatActive'),NOT(g,OR(g,g.get('Dead'),g.get('Stopped')))))
def finish(g,text):g.node('comment',text=text,x=-400,y=-470,w=2500,h=150);g.build()
def stop(g):g.do(AI,'StopMovement',self=g.cast(g.pure(PAWN,'GetController'),AI))
def sweep(g,a,b):
 return g.do(SYS,'CapsuleTraceSingle',Start=a,End=b,Radius=sub(g,radius(g),2),HalfHeight=sub(g,hh(g),2),TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType='None')

g=Graph(E,'ConsiderVerticalGround')
p=g.pure(NAV,'K2_ProjectPointToNavigation',Point=g.inp('Candidate'),NavData=g.get('PathNav'),QueryExtent='(X=120,Y=120,Z=4000)')
def projected():
 point=p.out('ProjectedLocation');path=g.call('TacticalPath',Destination=point)
 # Prefer the closest reachable place beneath the player, not a random detour.
 score=add(g,xy(g,point,g.get('VerticalTargetFeet')),mul(g,dist(g,g.loc(),point),.04))
 def accept():g.set('VerticalBestScore',score);g.set('VerticalGoal',point)
 g.if_(AND(g,path.out('Valid'),lt(g,score,g.get('VerticalBestScore'))),accept)
g.if_(p,projected);finish(g,'Choose a complete path on this enemy agent navmesh. Project near the player down to reachable ground; never send MoveTo the unreachable airborne actor location.')

g=Graph(E,'ChooseVerticalClimb');g.set('VerticalChosenLink','None');g.set('VerticalBestScore',1e12)
def candidate(a,i):
 link=g.cast(a,cls(LINK));end=g.get('Landing',link,cls(LINK));start=g.loc(link)
 dz=abs_(g,sub(g,z(g,end),z(g,g.get('VerticalTargetFeet'))))
 height=sub(g,z(g,end),z(g,start))
 allowed=AND(g,lt(g,dz,110),AND(g,lt(g,xy(g,end,g.get('VerticalTargetFeet')),550),AND(g,gt(g,height,45),lt(g,height,g.get('VerticalMaxClimbHeight')))))
 def test():
  path=g.call('TacticalPath',Destination=start)
  def reachable():
   # Both vertical lift and traverse must fit the actual capsule, including Tank.
   foot=va(g,start,vec(g,z=add(g,hh(g),5)));landing=va(g,end,vec(g,z=add(g,hh(g),5)))
   middle=va(g,foot,vec(g,z=add(g,height,12)))
   a=sweep(g,foot,middle)
   def above():
    b=sweep(g,middle,landing)
    score=add(g,dist(g,g.loc(),start),dist(g,end,g.get('VerticalTargetFeet')))
    def choose():g.set('VerticalChosenLink',link);g.set('VerticalBestScore',score)
    g.if_(AND(g,NOT(g,b),lt(g,score,g.get('VerticalBestScore'))),choose)
   g.if_(NOT(g,a),above)
  g.if_(path.out('Valid'),reachable)
 g.if_(allowed,test)
g.each(g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(LINK)).out('OutActors'),candidate)
finish(g,'Search authored, geometry-validated ledge approaches near the target. Recheck full entry path, rise limit and two swept capsule legs at runtime; no arbitrary wall climbing.')

g=Graph(E,'PlanVerticalPursuit');g.set('VerticalNextPlan',add(g,g.now(),g.pure(MATH,'RandomFloatInRange',Min=.75,Max=1.15)))
g.set('VerticalMode',0);g.set('VerticalActive',False);g.set('VerticalChosenLink','None')
target=g.cast(g.get('Target'),CHAR);th=g.pure(CAP,'GetScaledCapsuleHalfHeight',self=g.get('CapsuleComponent',target,CHAR))
g.set('VerticalTargetFeet',vs(g,g.loc(target),vec(g,z=th)))
path=g.call('TacticalPath',Destination=g.get('VerticalTargetFeet'))
right_height=lt(g,abs_(g,sub(g,z(g,path.out('Projected')),z(g,g.get('VerticalTargetFeet')))),45)
def normal():
 g.set('VerticalGoal',path.out('Projected'))
 # Goal is feet on the correct floor, rather than an airborne actor.
 g.set('MoveGoal',g.get('VerticalGoal'))
def unreachable():
 g.set('VerticalActive',True);g.set('VerticalMode',2)
 g.set('VerticalGoal',vs(g,g.loc(),vec(g,z=hh(g))));g.set('VerticalBestScore',1e12)
 g.call('ConsiderVerticalGround',Candidate=g.get('VerticalTargetFeet'))
 import math
 for r in [220,600,1100]:
  for i in range(8):
   angle=i*math.tau/8
   g.call('ConsiderVerticalGround',Candidate=va(g,g.get('VerticalTargetFeet'),vec(g,x=round(r*math.cos(angle),2),y=round(r*math.sin(angle),2))))
 def climb():
  g.call('ChooseVerticalClimb')
  g.if_(g.valid(g.get('VerticalChosenLink')),lambda:(g.set('VerticalMode',1),g.set('VerticalGoal',g.loc(g.get('VerticalChosenLink')))))
 g.if_(due(g,'VerticalClimbCooldown'),climb)
g.if_(AND(g,path.out('Valid'),right_height),normal,unreachable)
finish(g,'Rate-limited planner: complete route first (including stairs), then collision-checked mantle entry, then nearest reachable ground. Ordinary combat stays authoritative.')

g=Graph(E,'StartVerticalClimb')
def start():
 end=va(g,g.get('Landing',g.get('VerticalChosenLink'),cls(LINK)),vec(g,z=add(g,hh(g),5)))
 g.set('VerticalClimbStart',g.loc());g.set('VerticalClimbEnd',end)
 g.set('VerticalClimbMiddle',va(g,g.loc(),vec(g,z=add(g,sub(g,z(g,end),z(g,g.loc())),12))))
 def reject():
  g.set('VerticalClimbCooldown',add(g,g.now(),3));g.call('PlanVerticalPursuit')
 a=sweep(g,g.get('VerticalClimbStart'),g.get('VerticalClimbMiddle'))
 def lift_clear():
  b=sweep(g,g.get('VerticalClimbMiddle'),g.get('VerticalClimbEnd'))
  def begin():
   stop(g);g.call('CancelAttack');g.set('VerticalClimbing',True);g.set('VerticalClimbStartTime',g.now())
   g.do('/Script/Engine.MovementComponent','StopMovementImmediately',self=g.get('CharacterMovement',owner=CHAR))
   g.do(MOVE,'SetMovementMode',self=g.get('CharacterMovement',owner=CHAR),NewMovementMode='MOVE_Flying')
   anim=g.pure('/Script/Engine.SkeletalMeshComponent','GetAnimInstance',self=g.get('Mesh',owner=CHAR))
   g.if_(g.get('LyraPresentation'),lambda:g.do('/Script/Engine.AnimInstance','PlaySlotAnimationAsDynamicMontage',self=anim,Asset='/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Jump',SlotNodeName='DefaultSlot',BlendInTime=.1,BlendOutTime=.15,InPlayRate=1,LoopCount=1))
  g.if_(NOT(g,b),begin,reject)
 g.if_(NOT(g,a),lift_clear,reject)
g.if_(g.valid(g.get('VerticalChosenLink')),start)
finish(g,'Bounded low-obstacle mantle. Preserve collisions, verify both motion segments, stop path following and use existing jump presentation. Never teleport or disable collision.')

g=Graph(E,'StopVerticalClimb');g.set('VerticalClimbing',False);g.set('VerticalNextPlan',0);g.set('VerticalClimbCooldown',add(g,g.now(),2))
g.if_(AND(g,live(g),NOT(g,g.get('AlphaStaggered'))),lambda:g.do(MOVE,'SetMovementMode',self=g.get('CharacterMovement',owner=CHAR),NewMovementMode='MOVE_Walking'))
finish(g,'Return movement ownership to the original AI after landing or obstruction. Dead and stopped enemies never regain movement.')

g=Graph(E,'TickVerticalClimb')
def tick():
 def alive():
  elapsed=sub(g,g.now(),g.get('VerticalClimbStartTime'));alpha=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',elapsed,g.get('VerticalClimbDuration')),Min=0,Max=1)
  lift=g.pure(MATH,'VLerp',A=g.get('VerticalClimbStart'),B=g.get('VerticalClimbMiddle'),Alpha=g.pure(MATH,'FClamp',Value=mul(g,alpha,2),Min=0,Max=1))
  traverse=g.pure(MATH,'VLerp',A=g.get('VerticalClimbMiddle'),B=g.get('VerticalClimbEnd'),Alpha=g.pure(MATH,'FClamp',Value=sub(g,mul(g,alpha,2),1),Min=0,Max=1))
  position=g.pure(MATH,'SelectVector',A=lift,B=traverse,bPickA=lt(g,alpha,.5))
  moved=g.do(ACT,'K2_SetActorLocation',NewLocation=position,bSweep=True,bTeleport=False)
  hit=g.pure(GAME,'BreakHitResult',Hit=moved.out('SweepHitResult')).out('bBlockingHit')
  def done():
   g.if_(lt(g,dist(g,g.loc(),g.get('VerticalClimbEnd')),35),lambda:g.set('VerticalClimbCount',g.op('Add_IntInt',g.get('VerticalClimbCount'),1)))
   g.call('StopVerticalClimb')
  g.if_(OR(g,hit,gt(g,alpha,.999)),done)
 g.if_(AND(g,live(g),NOT(g,g.get('AlphaStaggered'))),alive,lambda:g.call('StopVerticalClimb'))
g.if_(g.get('VerticalClimbing'),tick)
finish(g,'Frame-rate-independent swept two-segment motion. Dynamic blockers, death and stagger interrupt the traversal. Count only actual arrivals, not attempted climbs.')

g=Graph(E,'PlayVerticalThreat')
g.set('VerticalNextThreat',add(g,g.now(),g.pure(MATH,'RandomFloatInRange',Min=.95,Max=1.45)))
g.set('VerticalThreatCount',g.op('Add_IntInt',g.get('VerticalThreatCount'),1))
anim=g.pure('/Script/Engine.SkeletalMeshComponent','GetAnimInstance',self=g.get('Mesh',owner=CHAR))
g.if_(g.valid(anim),lambda:g.do('/Script/Engine.AnimInstance','PlaySlotAnimationAsDynamicMontage',self=anim,Asset=g.get('RobotKnifeClip'),SlotNodeName='DefaultSlot',BlendInTime=.08,BlendOutTime=.15,InPlayRate=1,LoopCount=1))
rot=g.pure(MATH,'FindLookAtRotation',Start=g.loc(),Target=g.loc(g.get('Target')))
yaw=g.pure(MATH,'BreakRotator',InRot=rot).out('Yaw')
g.do(ACT,'K2_SetActorRotation',NewRotation=g.pure(MATH,'MakeRotator',Yaw=yaw),bTeleportPhysics=False)
finish(g,'Visible attack attempts at unreachable players. This presentation-only function applies no damage; real melee still uses original range and visibility checks.')

g=Graph(E,'UpdateVerticalPursuit')
def active():
 board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
 def climbing():
  g.set('DebugState','CLIMB');g.set('AlphaLastProgressAt',g.now());g.set('CanAttackNow',False)
  g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=True)
  g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=False)
 def walking():
  g.if_(due(g,'VerticalNextPlan'),lambda:g.call('PlanVerticalPursuit'))
  def special():
   g.set('MoveGoal',g.get('VerticalGoal'));g.call('TacticalMoveGoal')
   # Stop the old random-recovery watchdog from replacing deliberate gathering.
   g.set('AlphaLastProgressAt',g.now());g.set('AlphaLastPosition',g.loc())
   g.set('DebugState',g.pure(MATH,'SelectString',A='APPROACH CLIMB',B='SURROUND BELOW',bPickA=eq(g,g.get('VerticalMode'),1)))
   close=lt(g,xy(g,g.loc(),g.get('VerticalGoal')),g.pure(MATH,'SelectFloat',A=45,B=420,bPickA=eq(g,g.get('VerticalMode'),1)))
   def arrived():
    g.if_(eq(g,g.get('VerticalMode'),1),lambda:g.call('StartVerticalClimb'),lambda:g.if_(AND(g,due(g,'VerticalNextThreat'),lt(g,xy(g,g.loc(),g.loc(g.get('Target'))),1500)),lambda:g.call('PlayVerticalThreat')))
   g.if_(close,arrived)
  g.if_(g.get('VerticalActive'),special)
  # Full-route feet goal also corrects airborne target destinations.
  g.if_(NOT(g,g.get('AlphaSeekingHighPoint')),lambda:(g.set('MoveGoal',g.get('VerticalGoal')),g.call('TacticalMoveGoal')))
 busy=OR(g,g.get('AlphaStaggered'),gt(g,g.get('AttackState'),0))
 g.if_(g.get('VerticalClimbing'),climbing,lambda:g.if_(NOT(g,busy),walking))
g.if_(AND(g,live(g),g.valid(g.get('Target'))),active)
finish(g,'Additive post-pass over source pursuit. Keep original attacks/stagger/snipers; publish safe reachable goals and suppress the behavior tree only during a validated mantle.')

if not any(n.get('function')=='UpdateVerticalPursuit' for n in inspect_graph(E,'RefreshAlphaPursuit')['nodes']):
 append(E,'RefreshAlphaPursuit',lambda g:g.call('UpdateVerticalPursuit'))
if not any(n.get('function')=='TickVerticalClimb' for n in inspect_graph(E,'RobotTick')['nodes']):
 append(E,'RobotTick',lambda g:g.call('TickVerticalClimb'))
for a in [LINK,E]:
 run('compile',a)
 f=ROOT/'Content'/(a.removeprefix('/Game/')+'.uasset')
 if f.exists():f.chmod(f.stat().st_mode|0o200)
 assert u.EditorAssetLibrary.save_asset(a,False),a
(ROOT/'Saved/Vertical/vertical-authoring.json').write_text(json.dumps(dict(passed=True,assets=[LINK,E]),indent=2))

# Preserve the tree topology; precise goal arrival is needed for short ledge entries.
tree=u.load_asset('/Game/GroupB/AI/BT_Enemy')
def precise_move(node):
 if isinstance(node,u.BTTask_MoveTo):
  for name,value in [('acceptable_radius',20.0),('reach_test_includes_agent_radius',False),('reach_test_includes_goal_radius',False)]:
   setting=node.get_editor_property(name);setting.set_editor_property('default_value',value);node.set_editor_property(name,setting)
 elif isinstance(node,u.BTCompositeNode):
  for child in node.get_editor_property('children'):
   nested=child.get_editor_property('child_composite') or child.get_editor_property('child_task')
   if nested:precise_move(nested)
precise_move(tree.get_editor_property('root_node'))
p=ROOT/'Content/GroupB/AI/BT_Enemy.uasset';p.chmod(p.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset('/Game/GroupB/AI/BT_Enemy',False)

"""Spatial enemy audio attached to real movement, damage and shield callbacks."""
from shop_common import *
from blueprint_patches import after_node,preserve
E='/Game/GroupB/Enemies/BP_EnemyBase';SH='/Game/GroupB/Enemies/BP_RiotShield';A=F+'/Audio/Enemies';MOVE='/Script/Engine.CharacterMovementComponent'
old={bp:run('inspect',bp) for bp in [E,SH]};first=not any(n.get('function')=='UpdateEnemyAudio' for g in old[E]['graphs'] if g['name']=='RobotTick' for n in g['nodes'])
GROUPS=[('Footstep_Light_Concrete',6,'Footsteps','FootLight'),('Footstep_Heavy_Concrete',6,'Footsteps','FootHeavy'),('Attack_Swing_Light',3,'EnemyCombat','Combat'),('Attack_Swing_Heavy',3,'EnemyCombat','Combat'),('Attack_Impact',3,'EnemyCombat','Combat'),('Hit_Body',4,'EnemyCombat','Combat'),('Hit_Armor',4,'EnemyCombat','Combat'),('Hit_Shield',4,'EnemyCombat','Combat'),('Shield_Break',2,'EnemyCombat','Combat'),('Climb_Grab',2,'EnemyCombat','Combat'),('Climb_Land',2,'EnemyCombat','Combat')]
for i,(group,count,_,_) in enumerate(GROUPS):
 var(E,'AudioGroup'+str(i),'object','('+','.join("SoundWave'"+A+'/SW_Enemy_'+group+'_'+str(k+1).zfill(2)+'.SW_Enemy_'+group+'_'+str(k+1).zfill(2)+"'" for k in range(count))+')','/Script/Engine.SoundBase','array');var(E,'AudioLastVariant'+str(i),'int',-1)
for n in ['AudioVariant','AudioPreviousAttack','AudioPendingHit','AudioLastEvent','AudioFootstepCount','AudioSwingCount','AudioImpactCount','AudioHitCount']:var(E,n,'int',0)
for n in ['AudioWalkDistance','AudioHitDue','AudioNextHitAt','AudioNextImpactAt']:var(E,n,'float',0)
var(E,'AudioPreviousLocation','struct','(X=0,Y=0,Z=0)','/Script/CoreUObject.Vector');var(E,'AudioWasClimbing');var(E,'AudioLastSound','object','None','/Script/Engine.SoundBase')
for fn,ins in [('InitializeEnemyAudio',[]),('PlayEnemyAudio',[param('Event','int')]),('QueueEnemyHitAudio',[param('Priority','int')]),('UpdateEnemyAudio',[]),('PlayMeleeImpactAudio',[])]:signature(E,fn,ins)
g=Graph(E,'PlayEnemyAudio')
for i,(group,count,atten,concurrency) in enumerate(GROUPS):
 def play(i=i,group=group,count=count,atten=atten,concurrency=concurrency):
  g.set('AudioVariant',g.pure(MATH,'RandomIntegerInRange',Min=0,Max=count-1));g.if_(eq(g,g.get('AudioVariant'),g.get('AudioLastVariant'+str(i))),lambda:g.set('AudioVariant',g.op('Percent_IntInt',g.op('Add_IntInt',g.get('AudioVariant'),1),count)))
  g.set('AudioLastVariant'+str(i),g.get('AudioVariant'));g.set('AudioLastSound',at(g,g.get('AudioGroup'+str(i)),g.get('AudioVariant')));g.set('AudioLastEvent',i)
  g.do(GAME,'PlaySoundAtLocation',Sound=g.get('AudioLastSound'),Location=g.loc(),Rotation='(Pitch=0,Yaw=0,Roll=0)',VolumeMultiplier=1,PitchMultiplier=g.pure(MATH,'RandomFloatInRange',Min=.97 if i==1 else .95,Max=1.03 if i==1 else 1.05),StartTime=0,AttenuationSettings=F+'/Audio/ATT_'+atten,ConcurrencySettings=F+'/Audio/CON_'+concurrency,OwningActor=g.self)
  counter='AudioFootstepCount' if i<2 else 'AudioSwingCount' if i<4 else 'AudioImpactCount' if i==4 else 'AudioHitCount' if i<9 else None
  if counter:g.set(counter,g.op('Add_IntInt',g.get(counter),1))
 g.if_(eq(g,g.inp('Event'),i),play)
g.build()
g=Graph(E,'InitializeEnemyAudio')
for n in ['AudioWalkDistance','AudioHitDue','AudioNextHitAt','AudioNextImpactAt','AudioPreviousAttack','AudioPendingHit','AudioFootstepCount','AudioSwingCount','AudioImpactCount','AudioHitCount']:g.set(n,0)
g.set('AudioPreviousLocation',g.loc());g.set('AudioWasClimbing',False);g.build()
g=Graph(E,'QueueEnemyHitAudio')
# Defer to the next tick so shield, penetration and shotgun pellets merge.
g.if_(eq(g,g.get('AudioPendingHit'),0),lambda:g.set('AudioHitDue',g.pure(MATH,'FMax',A=g.op('Add_DoubleDouble',g.now(),.008),B=g.get('AudioNextHitAt'))))
g.set('AudioPendingHit',g.pure(MATH,'Max',A=g.get('AudioPendingHit'),B=g.inp('Priority')));g.build()
g=Graph(E,'PlayMeleeImpactAudio')
g.if_(both(g,g.op('Less_IntInt',g.get('Kind'),3),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('AudioNextImpactAt'))),lambda:(g.call('PlayEnemyAudio',Event=4),g.set('AudioNextImpactAt',g.op('Add_DoubleDouble',g.now(),.1))));g.build()
g=Graph(E,'UpdateEnemyAudio')
def flush():
 g.call('PlayEnemyAudio',Event=g.op('Add_IntInt',g.get('AudioPendingHit'),4));g.set('AudioPendingHit',0);g.set('AudioNextHitAt',g.op('Add_DoubleDouble',g.now(),.04))
g.if_(both(g,g.op('Greater_IntInt',g.get('AudioPendingHit'),0),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('AudioHitDue'))),flush)
alive=both(g,g.pure(MATH,'Not_PreBool',A=g.get('Dead')),g.pure(MATH,'Not_PreBool',A=g.get('Stopped')))
def active():
 moving=g.op('Greater_DoubleDouble',g.pure(MATH,'VSizeXY',A=g.pure(ACT,'GetVelocity')),10)
 grounded=g.pure(MOVE,'IsMovingOnGround',self=g.get('CharacterMovement'))
 walk=both(g,both(g,moving,grounded),g.pure(MATH,'Not_PreBool',A=g.get('VerticalClimbing')))
 def step():
  delta=g.pure(MATH,'Vector_Distance2D',V1=g.loc(),V2=g.get('AudioPreviousLocation'))
  g.if_(g.op('Less_DoubleDouble',delta,150),lambda:g.set('AudioWalkDistance',g.op('Add_DoubleDouble',g.get('AudioWalkDistance'),delta)))
  stride=g.pure(MATH,'SelectFloat',A=125,B=100,bPickA=eq(g,g.get('Kind'),2))
  g.if_(g.op('GreaterEqual_DoubleDouble',g.get('AudioWalkDistance'),stride),lambda:(g.call('PlayEnemyAudio',Event=g.pure(MATH,'SelectInt',A=1,B=0,bPickA=eq(g,g.get('Kind'),2))),g.set('AudioWalkDistance',0)))
 g.if_(walk,step,lambda:g.set('AudioWalkDistance',0))
 attack=both(g,g.op('Less_IntInt',g.get('Kind'),3),both(g,eq(g,g.get('AttackState'),1),g.op('NotEqual_IntInt',g.get('AudioPreviousAttack'),1)))
 g.if_(attack,lambda:g.call('PlayEnemyAudio',Event=g.pure(MATH,'SelectInt',A=3,B=2,bPickA=eq(g,g.get('Kind'),2))))
 g.if_(both(g,g.get('AudioWasClimbing'),both(g,g.pure(MATH,'Not_PreBool',A=g.get('VerticalClimbing')),grounded)),lambda:g.call('PlayEnemyAudio',Event=10))
g.if_(alive,active);g.set('AudioPreviousLocation',g.loc());g.set('AudioPreviousAttack',g.get('AttackState'));g.set('AudioWasClimbing',g.get('VerticalClimbing'));g.build()
if first:
 append(E,'RobotInitialize',lambda g:g.call('InitializeEnemyAudio'))
 append(E,'RobotTick',lambda g:g.call('UpdateEnemyAudio'))
 prefix(E,'RobotHurtFeedback',lambda g:g.call('QueueEnemyHitAudio',Priority=g.pure(MATH,'SelectInt',A=2,B=1,bPickA=eq(g,g.get('Kind'),2))))
 append(E,'PlayVerticalThreat',lambda g:g.call('PlayEnemyAudio',Event=g.pure(MATH,'SelectInt',A=3,B=2,bPickA=eq(g,g.get('Kind'),2))))
 node=next(n for n in inspect_graph(E,'StartVerticalClimb')['nodes'] if n['title'].replace(' ','')=='SetVerticalClimbing')
 after_node(E,'StartVerticalClimb',node,lambda g:g.call('PlayEnemyAudio',Event=9))
 for fn in ['FinishAttack','TacticalFire']:
  for node in [n for n in inspect_graph(E,fn)['nodes'] if n.get('function')=='ApplyDamage']:
   after_node(E,fn,node,lambda g,node=node:g.if_(g.op('Greater_DoubleDouble',Pin(node['id'],'ReturnValue'),0),lambda:g.call('PlayMeleeImpactAudio')))
 node=next(n for n in inspect_graph(SH,'EventGraph')['nodes'] if n['title'].replace(' ','')=='SetShieldHealth')
 def shield_sound(g,priority):g.if_(g.valid(g.get('Tank')),lambda:g.call('QueueEnemyHitAudio',g.get('Tank'),cls(E),Priority=priority))
 after_node(SH,'EventGraph',node,lambda g:shield_sound(g,3))
 node=next(n for n in inspect_graph(SH,'BreakShield')['nodes'] if n['title'].replace(' ','')=='SetBroken')
 after_node(SH,'BreakShield',node,lambda g:shield_sound(g,4))
for bp in old:old[bp]['graphs']=[g for g in old[bp]['graphs'] if g['name'] not in ['InitializeEnemyAudio','PlayEnemyAudio','QueueEnemyHitAudio','UpdateEnemyAudio','PlayMeleeImpactAudio']]
report=preserve(old)
for kind in ['Basic','Fast','Tank','Sniper']:
 bp='/Game/GroupB/Enemies/Alpha/BP_AlphaEnemy'+kind;run('compile',bp);safe_save(bp)
(ROOT/'Saved/Presentation/enemy-audio-authoring.json').write_text(json.dumps(report,indent=2))

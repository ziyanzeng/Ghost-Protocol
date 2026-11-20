"""Replace Alpha cover decisions with pursuit, initial sniper ascent and hit stun.

Preserve original behavior-tree, attack and damage nodes. The previous Alpha
cover policy remains a historical fallback behind AlphaPursuitPolicy, disabled
for formal Alpha spawns by this one-time migration.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,signature,param,ACT,CHAR,PAWN,AI,BB,SYS,GAME,MATH
from blueprint_patches import prefix,append,after_node,inspect_graph,preserve
E='/Game/GroupB/Enemies/BP_EnemyBase';D='/Game/GroupB/Waves/BP_WaveDirector'
COVER='/Game/GroupB/AI/BP_TacticalCoverPoint';MOVE='/Script/Engine.CharacterMovementComponent'
before={a:run('inspect',a) for a in [E,D]}
assert 'RefreshAlphaPursuit' not in [g['name'] for g in before[E]['graphs']],'Already migrated.'
for name,typ,value,sub in [
 ('AlphaPursuitPolicy','bool','false',''),('AlphaSeekingHighPoint','bool','false',''),('AlphaStaggered','bool','false',''),
 ('AlphaStaggerUntil','float',0,''),('AlphaHitStaggerSeconds','float',.25,''),
 ('AlphaHighPointScore','float',1e9,''),('AlphaSniperHighPoint','object','None',ACT),
 ('AlphaHighPointPosition','struct','(X=0,Y=0,Z=0)','/Script/CoreUObject.Vector')]:
    run('var',E,name=name,type=typ,default=str(value),subtype=sub,category='Alpha | Pursuit and Stagger')
for name in ['InitializeAlphaPursuit','SelectAlphaSniperHighPoint','RefreshAlphaPursuit','ApplyAlphaHitStagger']:
    signature(E,name)
signature(D,'ApplyAlphaTankMovementScale',[param('Enemy','object',cls(E))])
def both(g,a,b):return g.op('BooleanAND',a,b)
def either(g,a,b):return g.op('BooleanOR',a,b)
def neg(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def dist(g,a,b):return g.pure(MATH,'Vector_Distance',V1=a,V2=b)
def due(g,n):return g.op('GreaterEqual_DoubleDouble',g.now(),g.get(n))
def live(g):return both(g,g.get('CombatActive'),neg(g,either(g,g.get('Dead'),g.get('Stopped'))))
def finish(g,text):g.node('comment',text=text,x=-400,y=-440,w=2500,h=150);g.build()

g=Graph(E,'SelectAlphaSniperHighPoint');g.set('AlphaSniperHighPoint','None');g.set('AlphaHighPointScore',1e9)
def point(a,index):
    marker=g.cast(a,cls(COVER));distance=dist(g,g.loc(),g.loc(a))
    def check():
        path=g.call('TacticalPath',Destination=g.loc(a))
        def choose():
            g.set('AlphaSniperHighPoint',a);g.set('AlphaHighPointPosition',path.out('Projected'));g.set('AlphaHighPointScore',distance)
        g.if_(both(g,path.out('Valid'),g.op('Less_DoubleDouble',distance,g.get('AlphaHighPointScore'))),choose)
    g.if_(both(g,g.get('HighPoint',marker,cls(COVER)),g.op('Greater_DoubleDouble',distance,220)),check)
g.each(g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(COVER)).out('OutActors'),point)
g.set('AlphaSeekingHighPoint',g.valid(g.get('AlphaSniperHighPoint')))
finish(g,'Use existing HighPoint markers as elevated navigation destinations, not cover. Select a reachable distinct point once after spawn. No suitable point falls back to player pursuit; a valid shot can interrupt ascent at any time.')

g=Graph(E,'InitializeAlphaPursuit');g.set('AlphaPursuitPolicy',True);g.set('AlphaMovementMode',0)
g.set('AlphaStaggerUntil',0);g.set('AlphaStaggered',False);g.set('AlphaMoveBeforeAttackUntil',0);g.set('AlphaDetourUntil',0)
g.set('TacticalMoving',False);g.set('ChosenCover','None');g.set('AlphaSeekingHighPoint',False)
g.if_(eq(g,g.get('Kind'),3),lambda:g.call('SelectAlphaSniperHighPoint'))
finish(g,'Formal Alpha policy: Basic/Fast/Tank pursue the player. Sniper first approaches a reachable high point and stops whenever a valid shot is available. No random cover decisions or post-shot forced relocation.')

g=Graph(E,'ApplyAlphaHitStagger')
allowed=both(g,g.get('AlphaPursuitPolicy'),both(g,live(g),both(g,g.op('Less_IntInt',g.get('Kind'),2),g.op('Greater_DoubleDouble',g.get('Health'),0))))
def stagger():
    g.set('AlphaStaggerUntil',add(g,g.now(),g.get('AlphaHitStaggerSeconds')));g.set('AlphaStaggered',True)
    g.call('CancelAttack');g.do(AI,'StopMovement',self=g.cast(g.pure(PAWN,'GetController'),AI))
    movement=g.get('CharacterMovement',owner=CHAR)
    g.do('/Script/Engine.MovementComponent','StopMovementImmediately',self=movement);g.do(MOVE,'DisableMovement',self=movement)
    anim=g.pure('/Script/Engine.SkeletalMeshComponent','GetAnimInstance',self=g.get('Mesh',owner=CHAR))
    g.if_(g.valid(anim),lambda:g.do('/Script/Engine.AnimInstance','Montage_Stop',self=anim,InBlendOutTime=.06))
    g.call('RefreshAlphaPursuit')
g.if_(allowed,stagger)
finish(g,'Only surviving positive-damage hits on Basic/Fast refresh a 0.25-second stun. Stop path, velocity and melee windup; resume automatically after the latest hit. Tank and Sniper never enter this hit-stagger path. Death remains authoritative.')

g=Graph(E,'RefreshAlphaPursuit');controller=g.pure(PAWN,'GetController')
def refresh():
    ai=g.cast(controller,AI);board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
    active=both(g,live(g),g.valid(g.get('Target')));busy=g.op('Greater_IntInt',g.get('AttackState'),0)
    g.set('AlphaStaggered',both(g,active,both(g,g.op('Less_IntInt',g.get('Kind'),2),neg(g,due(g,'AlphaStaggerUntil')))))
    def update():
        g.call('TacticalCheckRange')
        g.if_(g.op('Less_IntInt',g.get('Kind'),3),lambda:g.set('CanAttackNow',both(g,g.get('InKnifeRange'),g.get('HasSight'))))
        g.if_(both(g,eq(g,g.get('Kind'),2),g.get('HasSight')),lambda:g.call('TacticalDeployShield'))
        def stunned():
            g.set('CanAttackNow',False);g.set('DebugState','HIT STAGGER');g.set('AlphaLastProgressAt',g.now());g.set('AlphaLastPosition',g.loc())
        def normal():
            def idle():
                movement=g.get('CharacterMovement',owner=CHAR)
                g.if_(g.op('EqualEqual_ByteByte',g.get('MovementMode',movement,MOVE),0),lambda:g.do(MOVE,'SetMovementMode',self=movement,NewMovementMode='MOVE_Walking'))
                reached=both(g,g.get('AlphaSeekingHighPoint'),g.op('Less_DoubleDouble',dist(g,g.loc(),g.get('AlphaHighPointPosition')),180))
                g.if_(reached,lambda:g.set('AlphaSeekingHighPoint',False))
                def set_goal():
                    g.set('MoveGoal',g.pure(MATH,'SelectVector',A=g.get('AlphaHighPointPosition'),B=g.loc(g.get('Target')),bPickA=g.get('AlphaSeekingHighPoint')))
                g.if_(due(g,'AlphaDetourUntil'),set_goal)
                g.call('TacticalMoveGoal')
                g.set('DebugState',g.pure(MATH,'SelectString',A='ASCEND HIGH POINT',B='CHASE',bPickA=g.get('AlphaSeekingHighPoint')))
                def progress_check():
                    g.set('AlphaNextProgressCheck',add(g,g.now(),.5))
                    moved=g.op('Greater_DoubleDouble',dist(g,g.loc(),g.get('AlphaLastPosition')),15)
                    def progress():g.set('AlphaLastPosition',g.loc());g.set('AlphaLastProgressAt',g.now());g.set('NavigationFailure',False)
                    def stuck():g.if_(g.op('Greater_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaLastProgressAt')),2),lambda:g.call('RecoverAlphaNavigation'))
                    g.if_(either(g,moved,g.get('CanAttackNow')),progress,stuck)
                g.if_(due(g,'AlphaNextProgressCheck'),progress_check)
            g.if_(neg(g,busy),idle,lambda:(g.set('AlphaLastProgressAt',g.now()),g.set('AlphaLastPosition',g.loc())))
        g.if_(g.get('AlphaStaggered'),stunned,normal)
        g.set('TacticalMoving',False) # Source attack guard must allow a shot during ascent.
        g.do(BB,'SetValueAsObject',self=board,KeyName='TargetActor',ObjectValue=g.get('GoalActor'))
        can=both(g,g.get('CanAttackNow'),neg(g,either(g,busy,g.get('AlphaStaggered'))))
        g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=can)
    g.if_(active,update,lambda:(g.set('CanAttackNow',False),g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=False)))
    g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=either(g,neg(g,active),either(g,busy,g.get('AlphaStaggered'))))
g.if_(g.valid(controller),refresh)
finish(g,'No cover selection: publish pursuit or initial sniper ascent to the retained BT. A valid sniper shot preempts movement. Hit stun counts as intentional inactivity, so the path watchdog cannot cancel it. Original windup, lock quota and damage rechecks remain.')

g=Graph(D,'ApplyAlphaTankMovementScale');enemy=g.inp('Enemy')
def scale():
    stage=g.pure(MATH,'Clamp',Value=g.op('Subtract_IntInt',g.get('WaveIndex'),1),Min=0,Max=20)
    multiplier=g.op('Multiply_DoubleDouble',.9,add(g,1,g.op('Multiply_DoubleDouble',stage,.01)))
    g.set('MoveSpeed',g.op('Multiply_DoubleDouble',g.get('BaseSpeed',enemy,cls(E)),multiplier),enemy,cls(E))
    g.set('ShieldSpeed',g.op('Multiply_DoubleDouble',g.get('AlphaBaseShieldSpeed',enemy,cls(E)),multiplier),enemy,cls(E))
    g.set('MaxWalkSpeed',g.get('MoveSpeed',enemy,cls(E)),g.get('CharacterMovement',enemy,CHAR),MOVE)
g.if_(both(g,g.get('AlphaStages'),both(g,g.valid(enemy),eq(g,g.get('Kind',enemy,cls(E)),2))),scale)
finish(g,'Tank only: 10 percent lower unshielded and shielded speed, derived from immutable bases and stage scaling. Recalculation never multiplies an already-reduced speed. Tank remains immune to hit stagger.')
append(E,'InitializeAlphaMovement',lambda g:g.call('InitializeAlphaPursuit'))
prefix(E,'RefreshAlphaMovement',lambda g:g.call('RefreshAlphaPursuit'),gate='AlphaPursuitPolicy')
append(D,'ApplyAlphaEnemyScaling',lambda g:g.call('ApplyAlphaTankMovementScale',Enemy=g.inp('Enemy')))
hurt=next(n for n in inspect_graph(E,'EventGraph')['nodes'] if n['title']=='Call On Hurt Feedback')
after_node(E,'EventGraph',hurt,lambda g:g.call('ApplyAlphaHitStagger'))
report=preserve(before)
(ROOT/'Saved/Alpha/pursuit-stagger-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,cover_policy_disabled_in_alpha=True,compilation=report),indent=2))

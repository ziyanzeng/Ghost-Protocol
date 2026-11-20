"""Add Alpha pursuit/cover decisions without replacing the team behavior tree.

Retain source attack, hitbox, shield, death, navigation and sniper lock graphs.
The opt-in Alpha policy uses the existing goal actor for every role, avoiding
the source actor-goal arrival radius exceeding melee reach. No teleport rescue.
"""
import json, sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph, Pin, run, cls, signature, ACT, CHAR, PAWN, AI, BB, SYS, GAME, MATH, NAV
E='/Game/GroupB/Enemies/BP_EnemyBase'
D='/Game/GroupB/Waves/BP_WaveDirector'
GOAL='/Game/GroupB/AI/BP_TacticalGoal'
COVER='/Game/GroupB/AI/BP_TacticalCoverPoint'
MOVE='/Script/Engine.CharacterMovementComponent'
CAP='/Script/Engine.CapsuleComponent'
before={bp:run('inspect',bp) for bp in [E,D]}
assert 'InitializeAlphaMovement' not in [g['name'] for g in before[E]['graphs']], 'Already migrated.'
for name,typ,value in [
 ('AlphaContinuousMovement','bool','false'),('AlphaWasAttacking','bool','false'),
 ('AlphaMovementMode','int',0),('AlphaRepathCount','int',0),('AlphaDecisionCount','int',0),
 ('AlphaNextDecisionAt','float',0),('AlphaNextMovementPulse','float',0),
 ('AlphaLastProgressAt','float',0),('AlphaNextProgressCheck','float',0),
 ('AlphaDetourUntil','float',0),('AlphaMoveBeforeAttackUntil','float',0),
 ('AlphaCoverScore','float',1e9)]:
    run('var',E,name=name,type=typ,default=str(value),category='Alpha | Movement')
for name in ['AlphaLastPosition','AlphaCoverCandidate']:
    run('var',E,name=name,type='struct',subtype='/Script/CoreUObject.Vector',default='(X=0,Y=0,Z=0)',category='Alpha | Movement')
for fn in ['InitializeAlphaMovement','SelectAlphaMovement','SelectAlphaCover','RefreshAlphaMovement','RecoverAlphaNavigation','PulseAlphaMovement','RequestAlphaMovementReaction']:
    signature(E,fn)
def both(g,a,b):return g.op('BooleanAND',a,b)
def either(g,a,b):return g.op('BooleanOR',a,b)
def neg(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def distance(g,a,b):return g.pure(MATH,'Vector_Distance',V1=a,V2=b)
def due(g,n):return g.op('GreaterEqual_DoubleDouble',g.now(),g.get(n))
def alive(g):return both(g,g.get('AlphaContinuousMovement'),both(g,g.get('CombatActive'),neg(g,either(g,g.get('Dead'),g.get('Stopped')))))
def comment(g,text):g.node('comment',text=text,x=-400,y=-440,w=2500,h=150);g.build()

g=Graph(E,'InitializeAlphaMovement');g.set('AlphaContinuousMovement',True)
g.set('AlphaMovementMode',0);g.set('AlphaNextDecisionAt',add(g,g.now(),g.pure(MATH,'RandomFloatInRange',Min=1,Max=2)))
g.set('AlphaLastProgressAt',g.now());g.set('AlphaLastPosition',g.loc());g.set('KnifeReach',g.get('MeleeReach'))
g.if_(neg(g,g.valid(g.get('GoalActor'))),lambda:g.set('GoalActor',g.spawn(cls(GOAL),g.pure(MATH,'MakeTransform',Location=g.loc(),Scale='(X=1,Y=1,Z=1)'))))
comment(g,'Alpha only: reuse a zero-radius goal actor for every role. Source BT MoveTo radius 85 plus player radius can stop outside melee reach 75; a location goal removes that arrival gap. Historical callers remain unchanged.')

g=Graph(E,'SelectAlphaCover');g.set('ChosenCover','None');g.set('AlphaCoverScore',1e9)
def candidate(a,index):
    separation=distance(g,g.loc(),g.loc(a))
    def inspect():
        path=g.call('TacticalPath',Destination=g.loc(a))
        def reachable():
            eye=add_vector(g,path.out('Projected'),g.pure(MATH,'MakeVector',Z=g.pure(CAP,'GetScaledCapsuleHalfHeight',self=g.get('CapsuleComponent',owner=CHAR))))
            trace=g.do(SYS,'LineTraceSingle',Start=eye,End=g.loc(g.get('Target')),TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,ActorsToIgnore=g.get('TacticalIgnored'),DrawDebugType='None')
            actor=g.pure(GAME,'BreakHitResult',Hit=trace.out('OutHit')).out('HitActor')
            blocked=both(g,trace,neg(g,g.op('EqualEqual_ObjectObject',actor,g.get('Target'))))
            def choose():g.set('ChosenCover',a);g.set('AlphaCoverScore',separation);g.set('MoveGoal',path.out('Projected'))
            g.if_(both(g,blocked,g.op('Less_DoubleDouble',separation,g.get('AlphaCoverScore'))),choose)
        g.if_(path.out('Valid'),reachable)
    g.if_(g.op('Greater_DoubleDouble',separation,250),inspect)
def add_vector(g,a,b):return g.op('Add_VectorVector',a,b)
g.each(g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(COVER)).out('OutActors'),candidate)
comment(g,'Choose a different, reachable, occluded cover point using the role-specific NavMesh. Points within 250 cm are excluded so reaching cover never becomes a permanent idle state. No cover means pursuit.')

g=Graph(E,'SelectAlphaMovement')
g.set('AlphaDecisionCount',g.op('Add_IntInt',g.get('AlphaDecisionCount'),1))
g.set('AlphaMovementMode',g.pure(MATH,'RandomIntegerInRange',Min=0,Max=1))
g.set('AlphaNextDecisionAt',add(g,g.now(),g.pure(MATH,'RandomFloatInRange',Min=3,Max=6)))
g.set('AlphaDetourUntil',0)
g.if_(eq(g,g.get('AlphaMovementMode'),1),lambda:(g.call('SelectAlphaCover'),g.if_(neg(g,g.valid(g.get('ChosenCover'))),lambda:g.set('AlphaMovementMode',0))))
comment(g,'Exactly two movement intentions: 0 pursuit, 1 seek cover. Randomly reconsider every 3-6 seconds and immediately after reaching cover. Attack windup, locked shot and recovery are bounded actions, not idle movement modes.')

g=Graph(E,'RecoverAlphaNavigation')
g.set('AlphaRepathCount',g.op('Add_IntInt',g.get('AlphaRepathCount'),1));g.set('NavigationFailure',True)
g.set('AlphaLastProgressAt',g.now());g.set('AlphaLastPosition',g.loc())
g.do(AI,'StopMovement',self=g.cast(g.pure(PAWN,'GetController'),AI))
g.set('AlphaMovementMode',0);g.set('AlphaNextDecisionAt',add(g,g.now(),3))
# Resolve the correct Standard/Tank navigation dataset through the retained helper.
g.call('TacticalPath',Destination=g.loc(g.get('Target')))
point=g.pure(NAV,'K2_GetRandomReachablePointInRadius',Origin=g.loc(),Radius=450,NavData=g.get('PathNav'))
g.set('AlphaCoverCandidate',point.out('RandomLocation'))
checked=g.call('TacticalPath',Destination=g.get('AlphaCoverCandidate'))
def detour():
    g.set('MoveGoal',checked.out('Projected'));g.set('AlphaDetourUntil',add(g,g.now(),2))
g.if_(both(g,checked.out('Valid'),g.op('Greater_DoubleDouble',distance(g,g.loc(),checked.out('Projected')),180)),detour,lambda:(g.set('AlphaDetourUntil',0),g.set('MoveGoal',g.loc(g.get('Target')))))
g.call('TacticalMoveGoal')
comment(g,'After two seconds without progress, abort the old path and request a reachable local detour on the correct nav dataset; then resume pursuit. Never teleport, disable collision, or revive stopped/dead enemies.')

g=Graph(E,'RefreshAlphaMovement')
controller=g.pure(PAWN,'GetController')
def refresh():
    ai=g.cast(controller,AI);board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
    active=both(g,alive(g),g.valid(g.get('Target')))
    busy=g.op('Greater_IntInt',g.get('AttackState'),0)
    def update():
        g.call('TacticalCheckRange')
        g.if_(g.op('Less_IntInt',g.get('Kind'),3),lambda:g.set('CanAttackNow',both(g,g.get('InKnifeRange'),g.get('HasSight'))))
        g.if_(both(g,eq(g,g.get('Kind'),2),g.get('HasSight')),lambda:g.call('TacticalDeployShield'))
        def busy_update():
            g.set('AlphaWasAttacking',True);g.set('AlphaLastProgressAt',g.now());g.set('AlphaLastPosition',g.loc())
        def idle_update():
            def after_attack():
                g.set('AlphaWasAttacking',False);g.set('AlphaNextDecisionAt',0)
                g.if_(eq(g,g.get('Kind'),3),lambda:g.set('AlphaMoveBeforeAttackUntil',add(g,g.now(),1.25)))
            g.if_(g.get('AlphaWasAttacking'),after_attack)
            movement=g.get('CharacterMovement',owner=CHAR)
            g.if_(g.op('EqualEqual_ByteByte',g.get('MovementMode',movement,MOVE),0),lambda:g.do(MOVE,'SetMovementMode',self=movement,NewMovementMode='MOVE_Walking'))
            reached=both(g,eq(g,g.get('AlphaMovementMode'),1),g.op('Less_DoubleDouble',distance(g,g.loc(),g.get('MoveGoal')),180))
            g.if_(either(g,due(g,'AlphaNextDecisionAt'),reached),lambda:g.call('SelectAlphaMovement'))
            # A nearby melee strike can interrupt seeking cover; movement remains
            # a two-mode decision and the original windup still rechecks range.
            g.if_(both(g,g.op('Less_IntInt',g.get('Kind'),3),g.get('CanAttackNow')),lambda:(g.set('AlphaMovementMode',0),g.set('AlphaDetourUntil',0)))
            pursue=both(g,eq(g,g.get('AlphaMovementMode'),0),due(g,'AlphaDetourUntil'))
            g.if_(pursue,lambda:g.set('MoveGoal',g.loc(g.get('Target'))))
            g.set('DebugState',g.pure(MATH,'SelectString',A='SEEK COVER',B='CHASE',bPickA=eq(g,g.get('AlphaMovementMode'),1)))
            g.call('TacticalMoveGoal')
            def check_progress():
                g.set('AlphaNextProgressCheck',add(g,g.now(),.5))
                moved=g.op('Greater_DoubleDouble',distance(g,g.loc(),g.get('AlphaLastPosition')),15)
                def progress():g.set('AlphaLastPosition',g.loc());g.set('AlphaLastProgressAt',g.now());g.set('NavigationFailure',False)
                def stalled():
                    g.if_(g.op('Greater_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaLastProgressAt')),2),lambda:g.call('RecoverAlphaNavigation'))
                g.if_(moved,progress,stalled)
            g.if_(due(g,'AlphaNextProgressCheck'),check_progress)
        g.if_(busy,busy_update,idle_update)
        moving=either(g,eq(g,g.get('AlphaMovementMode'),1),neg(g,due(g,'AlphaMoveBeforeAttackUntil')))
        g.set('TacticalMoving',moving)
        g.do(BB,'SetValueAsObject',self=board,KeyName='TargetActor',ObjectValue=g.get('GoalActor'))
        g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=both(g,g.get('CanAttackNow'),both(g,neg(g,busy),neg(g,moving))))
    g.if_(active,update,lambda:(g.set('CanAttackNow',False),g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=False)))
    g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=either(g,neg(g,active),busy))
g.if_(g.valid(controller),refresh)
comment(g,'Reuse the original BT attack and MoveTo branches, publishing one goal and correct melee/ranged availability. Restore accidentally disabled walking only when live and idle. Snipers relocate for at least 1.25 seconds after a shot instead of holding their spawn point.')

g=Graph(E,'PulseAlphaMovement')
def pulse():
    g.set('AlphaNextMovementPulse',add(g,g.now(),.2))
    expired=both(g,g.op('Greater_IntInt',g.get('AttackState'),0),g.op('Greater_DoubleDouble',g.now(),add(g,g.get('StateEndsAt'),2)))
    g.if_(expired,lambda:g.call('FinishRecovery'))
    g.call('RefreshAlphaMovement')
g.if_(both(g,alive(g),due(g,'AlphaNextMovementPulse')),pulse)
comment(g,'Movement watchdog is independent of BT service scheduling. Normal attack deadlines remain authoritative; an overdue action is cancelled only after an additional two-second grace. Dead/stopped enemies never recover movement.')
g=Graph(E,'RequestAlphaMovementReaction');g.set('AlphaNextDecisionAt',0)
comment(g,'Damage requests a new pursuit/cover decision after the current bounded attack. It never substitutes a stationary RETURN FIRE state or cancels a locked sniper shot.')

def graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def prefix(bp,name,fn,route=False):
    original=graph(bp,name);entry=next(n for n in original['nodes'] if n['node_class']=='K2Node_FunctionEntry')
    edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
    g=Graph(bp,name);g.tail=[Pin(entry['id'],'then')]
    if route:
        branch=g.exec(g.bind(g.node('branch'),{'Condition':g.get('AlphaContinuousMovement')}))
        g.tail=[branch.out('then')];g.call(fn);g.tail=[branch.out('else')]
    else:g.call(fn)
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)
for name in ['RefreshIntent','TacticalRefreshIntent']:prefix(E,name,'RefreshAlphaMovement',True)
prefix(E,'TacticalHurt','RequestAlphaMovementReaction',True)
prefix(E,'UpdateAttack','PulseAlphaMovement')
# Append to every completion of the existing Alpha initializer, preserving all
# source role/scale nodes and initializing only this formal Alpha spawn path.
original=graph(D,'InitializeAlphaEnemyCombat')
terminals=[]
for node in original['nodes']:
    if any(p['name']=='then' and p['direction']=='out' for p in node.get('pins',[])) and not any(e['direction']=='out' and e['pin']=='then' for e in node['edges']):terminals.append(node)
assert terminals, 'No initializer terminal found.'
g=Graph(D,'InitializeAlphaEnemyCombat');g.tail=[Pin(n['id'],'then') for n in terminals]
g.if_(both(g,g.get('AlphaStages'),g.valid(g.inp('Enemy'))),lambda:g.call('InitializeAlphaMovement',g.inp('Enemy'),cls(E)))
g.build(clear=False)
report={}
for bp,old in before.items():
    after=run('inspect',bp)
    for old_graph in old['graphs']:
        new_graph=next(g for g in after['graphs'] if g['name']==old_graph['name'])
        assert {n['id'] for n in old_graph['nodes']} <= {n['id'] for n in new_graph['nodes']},old_graph['name']
    report[bp]=run('compile',bp)
    file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
    assert u.EditorAssetLibrary.save_asset(bp,False)
(ROOT/'Saved/Alpha/pursuit-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,behavior_tree_unchanged=True,compilation=report),indent=2))

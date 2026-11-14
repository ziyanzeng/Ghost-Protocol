"""Opt-in Blueprint tactical prototype; ordinary wave enemies keep their legacy policy.
Behavior Tree remains movement/attack authority. Goal actors supply flank/cover destinations.
Units are cm, seconds and degrees. Numeric defaults are playtest hypotheses.
"""
GOAL=BASE+'/AI/BP_TacticalGoal'
COVER=BASE+'/AI/BP_TacticalCoverPoint'
SHIELD=BASE+'/Enemies/BP_RiotShield'
CP=BASE+'/Testing/BP_CombatPlayer'
CPC=BASE+'/Testing/BP_CombatController'

def tactical_revision():
    for asset in [GOAL,COVER,SHIELD]:run('create',asset,parent=ACT)
    component(GOAL,'Root','/Script/Engine.SceneComponent')
    component(COVER,'Marker','/Script/Engine.ArrowComponent')
    var(COVER,'HighPoint','bool','false')
    component(SHIELD,'Panel','/Script/Engine.StaticMeshComponent',StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeScale3D='(X=.16,Y=1.72,Z=3.2)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=QueryOnly)',bCanEverAffectNavigation='false')
    var(SHIELD,'Tank','object','None',cls(E));var(SHIELD,'ShieldHealth',default=150);var(SHIELD,'Broken','bool','false')
    signature(SHIELD,'BreakShield')
    for n in ['GoalActor','ShieldActor','ChosenCover']:var(E,n,'object','None',ACT)
    for n in ['HomePosition','MoveGoal','CoverCandidate']:var(E,n,'struct','(X=0,Y=0,Z=0)',VECTOR)
    for n in ['ShieldDeployed','ShieldBroken','TacticalMoving','TacticalMelee','HasSight','FlankSelection']:var(E,n,'bool','false')
    for n,v in [('ReactionPolicy',-1),('BurstRemaining',0),('ShotCount',0),('ReactionCount',0)]:var(E,n,'int',v)
    var(E,'TacticalIgnored','object','',ACT,'array')
    for n in ['RoleName','LastReaction']:var(E,n,'string','')
    for n,v in [('RifleRange',3000),('PistolRange',1800),('SniperRange',10000),('KnifeReach',100),('ShieldSpeed',140),('ShieldTurnRate',90),('TacticalTrack',.35),('TacticalLock',.18),('TacticalRecovery',.8),('RangedDamage',6),('BurstInterval',.15),('SpreadDegrees',.8),('MoveUntil',0),('NextPlanAt',0),('NextReactionAt',0),('ReactionCooldown',3),('CoverScore',1e9),('FlankDistance',650),('FlankSide',550),('NextBurstAt',0)]:var(E,n,default=v)
    for fn in ['TacticalInitialize','TacticalRefreshIntent','TacticalTryAttack','TacticalUpdateAttack','TacticalHurt','TacticalStop','TacticalSelectCover','TacticalPlanFlank','TacticalDeployShield','TacticalFire','TacticalRecover','TacticalAim','TacticalMoveGoal','TacticalCheckRange','TacticalNavProgress'] :signature(E,fn)
    signature(E,'TacticalPath',[param('Destination','struct',VECTOR)],[param('Valid','bool'),param('Projected','struct',VECTOR)])
    var(E,'PathNav','object','None','/Script/NavigationSystem.NavigationData');var(E,'PathValid','bool','false');var(E,'PathPosition','struct','(X=0,Y=0,Z=0)',VECTOR)
    component(E,'TacticalGun','/Script/Engine.StaticMeshComponent',parent='Proxy',StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeLocation='(X=42,Y=20,Z=20)',RelativeScale3D='(X=.65,Y=.09,Z=.12)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false',bHiddenInGame='true')
    component(E,'TacticalKnife','/Script/Engine.StaticMeshComponent',parent='Proxy',StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeLocation='(X=40,Y=20,Z=20)',RelativeScale3D='(X=.35,Y=.03,Z=.10)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false',bHiddenInGame='true')
    def hidden(g,c,b):g.do(SCENE,'SetHiddenInGame',self=g.get(c),NewHidden=b,bPropagateToChildren=True)
    def stopped(g):return or_(g,or_(g,g.get('Dead'),g.get('Stopped')),not_(g,g.get('CombatActive')))
    def stop(g):
        g.do('/Script/Engine.MovementComponent','StopMovementImmediately',self=g.get('CharacterMovement',owner=CHAR));g.do(MOVE,'DisableMovement',self=g.get('CharacterMovement',owner=CHAR))
        c=g.pure(PAWN,'GetController');g.if_(g.valid(c),lambda:g.do(AI,'StopMovement',self=g.cast(c,AI)))
    def walk(g):g.do(MOVE,'SetMovementMode',self=g.get('CharacterMovement',owner=CHAR),NewMovementMode='MOVE_Walking')
    def sight(g):
        tr=trace(g,g.loc(),g.loc(g.get('Target')))
        return g.op('EqualEqual_ObjectObject',g.pure(GAME,'BreakHitResult',Hit=tr.out('OutHit')).out('HitActor'),g.get('Target'))
    def move_actor(g,a,p):g.do(ACT,'K2_SetActorLocation',self=a,NewLocation=p,bSweep=False,bTeleport=True)
    def shield_alive(g):return and_(g,g.get('ShieldDeployed'),not_(g,g.get('ShieldBroken')))
    def ray_end(g):return g.op('Add_VectorVector',g.get('ShotOrigin'),g.pure(MATH,'Multiply_VectorFloat',A=g.get('ShotDirection'),B=g.get('AttackRange')))
    def trace(g,start,end,draw='None'):return g.do(SYS,'LineTraceSingle',Start=start,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,ActorsToIgnore=g.get('TacticalIgnored'),DrawDebugType=draw,DrawTime=.15)
    def apply(g,amount):g.do(GAME,'ApplyDamage',DamagedActor=g.get('Target'),BaseDamage=amount,EventInstigator=g.pure(PAWN,'GetController'),DamageCauser=g.self)

    g=Graph(SHIELD);g.event('ReceiveBeginPlay')
    panel=g.get('Panel');g.do(PRIM,'SetCollisionEnabled',self=panel,NewType='QueryOnly');g.do(PRIM,'SetCollisionResponseToAllChannels',self=panel,NewResponse='ECR_Ignore')
    for channel in ['ECC_Visibility','ECC_GameTraceChannel1']:g.do(PRIM,'SetCollisionResponseToChannel',self=panel,Channel=channel,NewResponse='ECR_Block')
    g.do(PRIM,'SetMaterial',self=panel,ElementIndex=0,Material=BASE+'/Testing/Materials/M_LabWall')
    ev=g.event('ReceiveAnyDamage')
    def shield_hit():
        g.set('ShieldHealth',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('ShieldHealth'),ev.out('Damage')),B=0))
        g.if_(g.op('LessEqual_DoubleDouble',g.get('ShieldHealth'),0),lambda:g.call('BreakShield'))
        g.if_(g.valid(g.get('Tank')),lambda:g.call('TacticalHurt',g.get('Tank'),cls(E)))
    g.if_(and_(g,not_(g,g.get('Broken')),g.op('Greater_DoubleDouble',ev.out('Damage'),0)),shield_hit);g.build()
    g=Graph(SHIELD,'BreakShield');g.set('Broken',True);g.do(ACT,'SetActorEnableCollision',bNewActorEnableCollision=False)
    g.do(ACT,'SetActorHiddenInGame',bNewHidden=True)
    g.if_(g.valid(g.get('Tank')),lambda:g.set('ShieldBroken',True,g.get('Tank'),cls(E)));g.build()

    g=Graph(E,'TacticalInitialize');g.set('TacticalMode',True);g.do(ARRAY,'Array_Clear',TargetArray=g.get('TacticalIgnored'));g.set('HomePosition',g.loc());g.set('MoveGoal',g.loc())
    transform=g.pure(MATH,'MakeTransform',Location=g.loc(),Scale='(X=1,Y=1,Z=1)');g.set('GoalActor',g.spawn(cls(GOAL),transform))
    g.set('LastReaction','NONE');g.set('NextPlanAt',g.now());g.set('ShieldBroken',False);g.set('ShieldDeployed',False)
    hidden(g,'TacticalGun',eq(g,g.get('Kind'),2));hidden(g,'TacticalKnife',True)
    g.do(PRIM,'SetMaterial',self=g.get('TacticalGun'),ElementIndex=0,Material=BASE+'/Testing/Materials/M_HitLegs')
    for kind,role,rng,damage,track,lock,recovery,spread in [(0,'RIFLE',3000,6,.35,.18,.8,.8),(1,'FLANKER / PISTOL',1800,8,.3,.2,.7,1),(2,'RIOT TANK',180,20,.5,0,1,0),(3,'SNIPER',10000,18,.5,1,1.5,0)]:
        def configure(role=role,rng=rng,kind=kind):
            g.set('RoleName',role)
            g.set('AttackRange',g.get({0:'RifleRange',1:'PistolRange',3:'SniperRange'}[kind]) if kind!=2 else rng)
        g.if_(eq(g,g.get('Kind'),kind),configure)
        defaults(BASE+'/Enemies/BP_Enemy'+['Basic','Fast','Tank','Shooter'][kind],RangedDamage=damage,TacticalTrack=track,TacticalLock=lock,TacticalRecovery=recovery,SpreadDegrees=spread)
    g.if_(eq(g,g.get('Kind'),2),lambda:(g.set('MoveSpeed',300),g.set('MaxWalkSpeed',300,g.get('CharacterMovement',owner=CHAR),MOVE)))
    # Scale a short pistol and a long sniper barrel; visuals never participate in hits.
    for kind,x in [(1,.28),(3,.95)]:g.if_(eq(g,g.get('Kind'),kind),lambda x=x:g.do(SCENE,'SetRelativeScale3D',self=g.get('TacticalGun'),NewScale3D=f'(X={x},Y=.09,Z=.12)'))
    g.build()
    g=Graph(E,'TacticalStop')
    for n in ['GoalActor','ShieldActor']:g.if_(g.valid(g.get(n)),lambda n=n:g.do(ACT,'K2_DestroyActor',self=g.get(n)))
    g.set('TacticalMoving',False);g.set('BurstRemaining',0);g.build()

    g=Graph(E,'TacticalPath');g.set('PathValid',False);g.set('PathPosition',g.inp('Destination'))
    def path():
        d=g.cast(g.get('Director'),cls(D));nav=g.get('StandardNav',d,cls(D))
        # Native SelectObject keeps the exact nav dataset used by spawn validation.
        g.set('PathNav',nav);g.if_(eq(g,g.get('Kind'),2),lambda:g.set('PathNav',g.get('TankNav',d,cls(D))));nav=g.get('PathNav')
        projected=g.pure(NAV,'K2_ProjectPointToNavigation',Point=g.inp('Destination'),NavData=nav,QueryExtent='(X=150,Y=150,Z=250)')
        def check():
            g.set('PathPosition',projected.out('ProjectedLocation'))
            result=g.do(NAV,'FindPathToLocationSynchronously',PathStart=g.loc(),PathEnd=g.get('PathPosition'),PathfindingContext=nav)
            g.if_(g.valid(result),lambda:g.set('PathValid',and_(g,g.pure(HPATH,'IsValid',self=result),not_(g,g.pure(HPATH,'IsPartial',self=result)))))
        g.if_(projected,check)
    g.if_(g.valid(g.get('Director')),path);g.ret(Valid=g.get('PathValid'),Projected=g.get('PathPosition'));g.build()
    g=Graph(E,'TacticalMoveGoal');g.if_(g.valid(g.get('GoalActor')),lambda:move_actor(g,g.get('GoalActor'),g.get('MoveGoal')));g.build()
    g=Graph(E,'TacticalSelectCover');g.set('ChosenCover','None');g.set('CoverScore',1e9)
    def candidate(a,i):
        point=g.cast(a,cls(COVER));high=g.get('HighPoint',point,cls(COVER))
        eligible=or_(g,not_(g,eq(g,g.get('Kind'),3)),and_(g,high,g.op('Less_DoubleDouble',distance(g,g.loc(a),g.get('HomePosition')),1400)))
        delta=g.op('Subtract_VectorVector',g.loc(a),g.loc(g.get('Target')))
        behind=g.op('Less_DoubleDouble',g.pure(MATH,'Dot_VectorVector',A=delta,B=g.pure(ACT,'GetActorForwardVector',self=g.get('Target'))),0)
        eligible=and_(g,eligible,or_(g,not_(g,g.get('FlankSelection')),behind))
        def inspect():
            g.set('CoverCandidate',g.loc(a));delta=g.op('Subtract_VectorVector',g.get('CoverCandidate'),g.loc(g.get('Target')))
            path=g.call('TacticalPath',Destination=g.get('CoverCandidate'))
            def usable():
                eye=g.op('Add_VectorVector',g.get('CoverCandidate'),g.pure(MATH,'MakeVector',Z=g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleHalfHeight',self=g.get('CapsuleComponent',owner=CHAR))))
                tr=trace(g,eye,g.loc(g.get('Target')));first=g.pure(GAME,'BreakHitResult',Hit=tr.out('OutHit')).out('HitActor')
                blocked=and_(g,tr,not_(g,g.op('EqualEqual_ObjectObject',first,g.get('Target'))))
                score=distance(g,g.loc(),g.get('CoverCandidate'))
                def choose():g.set('CoverScore',score);g.set('ChosenCover',a);g.set('MoveGoal',path.out('Projected'))
                g.if_(and_(g,blocked,g.op('Less_DoubleDouble',score,g.get('CoverScore'))),choose)
            g.if_(path.out('Valid'),usable)
        g.if_(eligible,inspect)
    g.each(g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(COVER)).out('OutActors'),candidate);g.build()
    g=Graph(E,'TacticalPlanFlank')
    forward=g.pure(ACT,'GetActorForwardVector',self=g.get('Target'));right=g.pure(ACT,'GetActorRightVector',self=g.get('Target'))
    behind=g.op('Subtract_VectorVector',g.loc(g.get('Target')),g.pure(MATH,'Multiply_VectorFloat',A=forward,B=g.get('FlankDistance')))
    side=g.pure(MATH,'SelectFloat',A=g.get('FlankSide'),B=mul(g,g.get('FlankSide'),-1),bPickA=eq(g,g.op('Percent_IntInt',g.get('EnemyId'),2),0))
    target=g.op('Add_VectorVector',behind,g.pure(MATH,'Multiply_VectorFloat',A=right,B=side))
    path=g.call('TacticalPath',Destination=target)
    def flank():g.set('MoveGoal',path.out('Projected'));g.set('TacticalMoving',True);g.set('MoveUntil',add(g,g.now(),3));g.set('DebugState','FLANK BEHIND');g.call('TacticalMoveGoal')
    g.if_(path.out('Valid'),flank)
    # A concealed nearby waypoint is preferred when it also lies behind the player.
    saved=g.get('MoveGoal');var(E,'SavedFlank','struct','(X=0,Y=0,Z=0)',VECTOR);g.set('SavedFlank',saved)
    g.set('FlankSelection',True);g.call('TacticalSelectCover');g.set('FlankSelection',False)
    def cover():
        delta=g.op('Subtract_VectorVector',g.get('MoveGoal'),g.loc(g.get('Target')))
        dot=g.pure(MATH,'Dot_VectorVector',A=delta,B=forward)
        def use():g.set('TacticalMoving',True);g.set('MoveUntil',add(g,g.now(),3));g.set('DebugState','FLANK VIA COVER');g.call('TacticalMoveGoal')
        g.if_(g.op('Less_DoubleDouble',dot,0),use,lambda:g.set('MoveGoal',g.get('SavedFlank')))
    g.if_(g.valid(g.get('ChosenCover')),cover);g.call('TacticalMoveGoal');g.set('NextPlanAt',add(g,g.now(),4.5));g.build()

    g=Graph(E,'TacticalDeployShield')
    def deploy():
        g.set('ShieldDeployed',True);g.set('bOrientRotationToMovement',False,g.get('CharacterMovement',owner=CHAR),MOVE)
        actor=g.spawn(cls(SHIELD),g.pure(MATH,'MakeTransform',Location=g.loc(),Scale='(X=1,Y=1,Z=1)'));g.set('ShieldActor',actor)
        def attach():
            shield=g.cast(g.get('ShieldActor'),cls(SHIELD));g.set('Tank',g.self,shield,cls(SHIELD))
            g.do(ACT,'K2_AttachToActor',self=shield,ParentActor=g.self,LocationRule='SnapToTarget',RotationRule='SnapToTarget',ScaleRule='KeepWorld',bWeldSimulatedBodies=False)
            g.do(ACT,'K2_SetActorRelativeLocation',self=shield,NewRelativeLocation='(X=95,Y=0,Z=-10)',bSweep=False,bTeleport=True)
        g.if_(g.valid(g.get('ShieldActor')),attach,lambda:(g.set('ShieldDeployed',False),g.set('ShieldBroken',True)))
    g.if_(and_(g,not_(g,g.get('ShieldDeployed')),not_(g,g.get('ShieldBroken'))),deploy);g.build()
    g=Graph(E,'TacticalCheckRange');g.set('HasSight',sight(g))
    ec=g.get('CapsuleComponent',owner=CHAR);tc=g.get('CapsuleComponent',g.cast(g.get('Target'),CHAR),CHAR)
    radii=add(g,g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleRadius',self=ec),g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleRadius',self=tc))
    reach=g.pure(MATH,'SelectFloat',A=g.get('KnifeReach'),B=g.get('MeleeReach'),bPickA=eq(g,g.get('Kind'),1))
    close=g.op('LessEqual_DoubleDouble',g.pure(MATH,'VSizeXY',A=g.op('Subtract_VectorVector',g.loc(),g.loc(g.get('Target')))),add(g,radii,reach))
    dz=g.pure(MATH,'Abs',A=g.pure(MATH,'BreakVector',InVec=g.op('Subtract_VectorVector',g.loc(),g.loc(g.get('Target')))).out('Z'))
    close=and_(g,close,g.op('Less_DoubleDouble',dz,add(g,g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleHalfHeight',self=ec),g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleHalfHeight',self=tc))))
    # Attack kind is fixed at start; range checks never turn a missed knife strike into a pistol shot.
    g.set('CanAttackNow',and_(g,g.get('HasSight'),or_(g,and_(g,eq(g,g.get('Kind'),2),close),and_(g,not_(g,eq(g,g.get('Kind'),2)),g.op('LessEqual_DoubleDouble',distance(g,g.loc(),g.loc(g.get('Target'))),g.get('AttackRange'))))))
    var(E,'InKnifeRange','bool','false');g.set('InKnifeRange',close);g.build()
    g=Graph(E,'TacticalNavProgress')
    def check_progress():
        g.set('NextPathCheck',add(g,g.now(),1))
        stationary=or_(g,g.op('Greater_IntInt',g.get('AttackState'),0),g.op('Less_DoubleDouble',distance(g,g.loc(),g.get('MoveGoal')),200))
        moved=g.op('Greater_DoubleDouble',distance(g,g.loc(),g.get('LastPosition')),20)
        def progress():g.set('LastPosition',g.loc());g.set('LastProgressTime',g.now());g.set('NavigationFailure',False)
        def stuck():
            def repath():g.set('NavigationFailure',True);g.set('DebugState','PATH STALLED / RETRY');g.do(AI,'StopMovement',self=g.cast(g.pure(PAWN,'GetController'),AI))
            g.if_(g.op('Greater_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastProgressTime')),5),repath)
        g.if_(or_(g,stationary,moved),progress,stuck)
    g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextPathCheck')),check_progress);g.build()
    g=Graph(E,'TacticalRefreshIntent');ctrl=g.pure(PAWN,'GetController')
    def refresh_intent():
        board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
        inactive=or_(g,stopped(g),not_(g,g.valid(g.get('Target'))));busy=g.op('Greater_IntInt',g.get('AttackState'),0)
        g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=or_(g,inactive,busy));g.set('CanAttackNow',False)
        def active():
            g.call('TacticalCheckRange')
            g.if_(and_(g,eq(g,g.get('Kind'),2),g.get('HasSight')),lambda:g.call('TacticalDeployShield'))
            def idle():
                g.if_(g.get('TacticalMoving'),lambda:g.if_(or_(g,g.op('Less_DoubleDouble',distance(g,g.loc(),g.get('MoveGoal')),130),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('MoveUntil'))),lambda:(g.set('TacticalMoving',False),g.set('DebugState','COVER PEEK'))))
                def plan():
                    g.if_(eq(g,g.get('Kind'),1),lambda:g.call('TacticalPlanFlank'))
                g.if_(and_(g,not_(g,g.get('TacticalMoving')),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextPlanAt'))),plan)
                # Point-blank knife takes priority over a flank waypoint.
                g.if_(and_(g,eq(g,g.get('Kind'),1),g.get('InKnifeRange')),lambda:g.set('TacticalMoving',False))
                def follow():
                    g.set('MoveGoal',g.get('HomePosition'))
                    g.if_(not_(g,eq(g,g.get('Kind'),3)),lambda:g.set('MoveGoal',g.loc(g.get('Target'))))
                    g.call('TacticalMoveGoal');g.set('DebugState','HOLD HIGH POINT')
                    g.if_(not_(g,eq(g,g.get('Kind'),3)),lambda:g.set('DebugState','APPROACH'))
                g.if_(not_(g,g.get('TacticalMoving')),follow)
            g.if_(not_(g,busy),idle)
            g.do(BB,'SetValueAsObject',self=board,KeyName='TargetActor',ObjectValue=g.get('GoalActor'))
            g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=and_(g,g.get('CanAttackNow'),and_(g,not_(g,busy),not_(g,g.get('TacticalMoving')))))
            g.call('TacticalNavProgress')
            # Visible role/state helps distinguish decisions from accidental stalls.
            text=g.pure(STR,'Concat_StrStr',A=g.pure(STR,'Concat_StrStr',A=g.get('RoleName'),B=' | '),B=g.get('DebugState'))
            text=g.pure(STR,'BuildString_Double',AppendTo=text,Prefix=' | HP ',InDouble=g.get('Health'),Suffix='')
            g.do(SYS,'DrawDebugString',TextLocation='(X=0,Y=0,Z=230)',Text=text,TestBaseActor=g.self,TextColor='(R=1,G=1,B=1,A=1)',Duration=.21)
        g.if_(not_(g,inactive),active,lambda:g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=False))
    g.if_(g.valid(ctrl),refresh_intent);g.build()

    g=Graph(E,'TacticalAim');g.set('ShotOrigin',g.op('Add_VectorVector',g.loc(),'(X=0,Y=0,Z=25)'));g.set('ShotDirection',g.pure(MATH,'GetDirectionUnitVector',From=g.get('ShotOrigin'),To=g.loc(g.get('Target'))))
    yaw=g.pure(MATH,'BreakRotator',InRot=g.pure(MATH,'FindLookAtRotation',Start=g.loc(),Target=g.loc(g.get('Target')))).out('Yaw')
    g.do(ACT,'K2_SetActorRotation',NewRotation=g.pure(MATH,'MakeRotator',Yaw=yaw),bTeleportPhysics=True);g.build()
    g=Graph(E,'TacticalTryAttack');g.call('TacticalRefreshIntent')
    def begin():
        stop(g);g.set('ShotResolved',False);g.set('WindingUp',True);g.set('AttackSerial',g.op('Add_IntInt',g.get('AttackSerial'),1))
        g.set('TacticalMelee',or_(g,eq(g,g.get('Kind'),2),and_(g,eq(g,g.get('Kind'),1),g.get('InKnifeRange'))))
        hidden(g,'TacticalGun',g.get('TacticalMelee'));hidden(g,'TacticalKnife',not_(g,and_(g,eq(g,g.get('Kind'),1),g.get('TacticalMelee'))))
        def melee():g.set('AttackState',1);g.set('StateEndsAt',add(g,g.now(),.5));g.set('DebugState','KNIFE / BASH WINDUP')
        def gun():g.set('AttackState',2);g.set('StateEndsAt',add(g,g.now(),g.get('TacticalTrack')));g.set('DebugState','AIM TRACKING');g.call('TacticalAim')
        g.if_(g.get('TacticalMelee'),melee,gun)
    ready=and_(g,and_(g,g.get('CanAttackNow'),eq(g,g.get('AttackState'),0)),and_(g,not_(g,stopped(g)),not_(g,g.get('TacticalMoving'))))
    g.if_(ready,begin);g.build()
    g=Graph(E,'TacticalRecover');g.set('AttackState',4);g.set('WindingUp',False);g.set('DebugState','RECOVERY');g.set('StateEndsAt',add(g,g.now(),g.pure(MATH,'SelectFloat',A=1,B=g.get('TacticalRecovery'),bPickA=g.get('TacticalMelee'))));g.build()
    g=Graph(E,'TacticalFire')
    def fire():
        g.set('ShotCount',g.op('Add_IntInt',g.get('ShotCount'),1));g.notify('OnAttackFeedback')
        # Apply spread to the saved lock vector, never retarget after the warning.
        direction=g.pure(MATH,'RandomUnitVectorInConeInDegrees',ConeDir=g.get('ShotDirection'),ConeHalfAngleInDegrees=g.get('SpreadDegrees'))
        end=g.op('Add_VectorVector',g.get('ShotOrigin'),g.pure(MATH,'Multiply_VectorFloat',A=direction,B=g.get('AttackRange')))
        tr=trace(g,g.get('ShotOrigin'),end,'ForDuration');actor=g.pure(GAME,'BreakHitResult',Hit=tr.out('OutHit')).out('HitActor')
        g.if_(g.op('EqualEqual_ObjectObject',actor,g.get('Target')),lambda:apply(g,g.get('RangedDamage')))
        g.set('BurstRemaining',g.op('Subtract_IntInt',g.get('BurstRemaining'),1));g.set('NextBurstAt',add(g,g.now(),g.get('BurstInterval')))
        g.if_(g.op('LessEqual_IntInt',g.get('BurstRemaining'),0),lambda:g.call('TacticalRecover'),lambda:g.set('AttackState',5))
    g.if_(and_(g,not_(g,stopped(g)),g.valid(g.get('Target'))),fire);g.build()
    g=Graph(E,'TacticalUpdateAttack')
    def tick():
        def tank_turn():
            target=g.pure(MATH,'FindLookAtRotation',Start=g.loc(),Target=g.loc(g.get('Target')));yaw=g.pure(MATH,'BreakRotator',InRot=target).out('Yaw')
            rot=g.pure(MATH,'RInterpTo_Constant',Current=g.pure(ACT,'K2_GetActorRotation'),Target=g.pure(MATH,'MakeRotator',Yaw=yaw),DeltaTime=g.pure(GAME,'GetWorldDeltaSeconds'),InterpSpeed=g.get('ShieldTurnRate'))
            g.do(ACT,'K2_SetActorRotation',NewRotation=rot,bTeleportPhysics=True)
        g.if_(and_(g,eq(g,g.get('Kind'),2),shield_alive(g)),tank_turn)
        g.if_(eq(g,g.get('Kind'),2),lambda:g.set('bOrientRotationToMovement',not_(g,shield_alive(g)),g.get('CharacterMovement',owner=CHAR),MOVE))
        speed=g.pure(MATH,'SelectFloat',A=g.get('ShieldSpeed'),B=g.get('MoveSpeed'),bPickA=shield_alive(g));g.set('MaxWalkSpeed',speed,g.get('CharacterMovement',owner=CHAR),MOVE)
        due=g.op('GreaterEqual_DoubleDouble',g.now(),g.get('StateEndsAt'))
        def track():
            g.call('TacticalCheckRange')
            def track_valid():
                g.call('TacticalAim')
                def lock():g.set('AttackState',3);g.set('StateEndsAt',add(g,g.now(),g.get('TacticalLock')));g.set('DebugState','DIRECTION LOCKED')
                g.if_(due,lock)
            g.if_(g.get('CanAttackNow'),track_valid,lambda:g.call('TacticalRecover'))
        g.if_(eq(g,g.get('AttackState'),2),track)
        def telegraph():
            color=g.pure(MATH,'SelectColor',A='(R=1,G=.08,B=.05,A=1)',B='(R=1,G=.8,B=.1,A=1)',bPickA=eq(g,g.get('AttackState'),3))
            g.do(SYS,'DrawDebugLine',LineStart=g.get('ShotOrigin'),LineEnd=ray_end(g),LineColor=color,Duration=0,Thickness=2)
        g.if_(and_(g,eq(g,g.get('Kind'),3),or_(g,eq(g,g.get('AttackState'),2),eq(g,g.get('AttackState'),3))),telegraph)
        def melee_strike():
            g.set('ShotResolved',True);g.call('TacticalCheckRange');g.notify('OnAttackFeedback')
            g.if_(and_(g,g.get('InKnifeRange'),g.get('HasSight')),lambda:apply(g,g.get('Damage')))
            g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation='(Pitch=18,Yaw=0,Roll=0)',bSweep=False,bTeleport=True)
            g.set('StrikeFeedbackEndsAt',add(g,g.now(),.15));g.call('TacticalRecover')
        g.if_(and_(g,due,eq(g,g.get('AttackState'),1)),melee_strike)
        def first_shot():g.set('BurstRemaining',1);g.if_(eq(g,g.get('Kind'),0),lambda:g.set('BurstRemaining',3));g.call('TacticalFire')
        g.if_(and_(g,due,eq(g,g.get('AttackState'),3)),first_shot)
        g.if_(and_(g,eq(g,g.get('AttackState'),5),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextBurstAt'))),lambda:g.call('TacticalFire'))
        def recover():
            g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('StrikeFeedbackEndsAt')),lambda:g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation='(Pitch=0,Yaw=0,Roll=0)',bSweep=False,bTeleport=True))
            def finish():g.call('CancelAttack');walk(g);g.call('TacticalRefreshIntent')
            g.if_(due,finish)
        g.if_(eq(g,g.get('AttackState'),4),recover)
    g.if_(and_(g,not_(g,stopped(g)),g.valid(g.get('Target'))),tick);g.build()
    g=Graph(E,'TacticalHurt')
    def react():
        g.set('NextReactionAt',add(g,g.now(),g.get('ReactionCooldown')));g.set('ReactionCount',g.op('Add_IntInt',g.get('ReactionCount'),1))
        var(E,'ReactionDraw','int',0);g.set('ReactionDraw',g.get('ReactionPolicy'))
        g.if_(g.op('Less_IntInt',g.get('ReactionDraw'),0),lambda:g.set('ReactionDraw',g.pure(MATH,'RandomIntegerInRange',Min=0,Max=1)))
        # Do not cancel an already locked sniper shot; react after it finishes.
        g.if_(not_(g,eq(g,g.get('AttackState'),3)),lambda:(g.call('CancelAttack'),walk(g)))
        def return_fire():
            g.set('LastReaction','RETURN FIRE');g.set('TacticalMoving',False);g.set('NextPlanAt',add(g,g.now(),2));g.call('TacticalTryAttack')
        def cover():
            g.call('TacticalSelectCover')
            def found():
                g.set('LastReaction','SEEK COVER');g.set('DebugState','SEEK COVER');g.set('TacticalMoving',True);g.set('MoveUntil',add(g,g.now(),4));g.set('NextPlanAt',add(g,g.now(),5));g.call('TacticalMoveGoal')
            g.if_(g.valid(g.get('ChosenCover')),found,return_fire)
        g.if_(eq(g,g.get('ReactionDraw'),1),cover,return_fire)
    g.if_(and_(g,and_(g,g.get('TacticalMode'),not_(g,stopped(g))),and_(g,g.valid(g.get('Target')),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextReactionAt')))),react);g.build()
    # Template projectiles previously discarded non-Character damage targets.
    # Extend only the existing Character cast's failure path to riot shields;
    # retain the original projectile DoOnce, team checks and physical hit source.
    projectile='/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase'
    signature(projectile,'ApplyShieldHit',[param('Victim','object',ACT),param('HitComponent','object',PRIM),param('Impact','struct',VECTOR),param('Direction','struct',VECTOR)])
    g=Graph(projectile,'ApplyShieldHit');shield=g.cast(g.inp('Victim'),cls(SHIELD))
    g.call('ApplyLocalizedHit',Victim=shield,HitComponent=g.inp('HitComponent'),Impact=g.inp('Impact'),Direction=g.inp('Direction'));g.build()
    graph=next(x for x in run('inspect',projectile)['graphs'] if x['name']=='EventGraph')
    if not any(n.get('function')=='ApplyShieldHit' for n in graph['nodes']):
        event=next(n for n in graph['nodes'] if n['title'].startswith('Process Hit\nCustom'))
        cast=next(n for n in graph['nodes'] if n['title']=='Cast To Character' and any(e['node']==event['id'] and e['other_pin']=='Hit Actor' for e in n['edges']))
        g=Graph(projectile);g.tail=[Pin(cast['id'],'CastFailed')]
        g.call('ApplyShieldHit',Victim=Pin(event['id'],'Hit Actor'),HitComponent=Pin(event['id'],'Hit Component'),Impact=Pin(event['id'],'Hit Location'),Direction=Pin(event['id'],'Hit Direction'));g.build(clear=False)
    for asset in [E,GOAL,COVER,SHIELD,projectile]+[BASE+'/Enemies/BP_Enemy'+name for name in ['Basic','Fast','Tank','Shooter']]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

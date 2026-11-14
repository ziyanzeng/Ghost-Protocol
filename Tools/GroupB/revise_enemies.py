"""Incremental, Blueprint-only dodgeable attacks and corpse presentation.
Loaded by build_combat_revision.py after build_assets.py definitions.
"""
def enemy_revision():
    var(E,'TacticalMode','bool','false')
    for fn in ['TacticalRefreshIntent','TacticalTryAttack','TacticalUpdateAttack','TacticalHurt','TacticalStop','LegacyRefreshIntent','LegacyTryAttack','LegacyUpdateAttack']:signature(E,fn)
    for name,value in [('AttackState',0),('AttackSerial',0)]:var(E,name,'int',value)
    for name,value in [('StateEndsAt',0),('StrikeFeedbackEndsAt',0),('TrackSeconds',0.5),('LockSeconds',1),('MeleeRecovery',1),('MeleeReach',75),('DeathStartedAt',0)]:var(E,name,default=value)
    for name in ['CombatActive','ShotResolved']:var(E,name,'bool','false')
    for name in ['ShotOrigin','ShotDirection']:var(E,name,'struct','(X=0,Y=0,Z=0)',VECTOR)
    for fn in ['ConfigureHitZones','ActivateEnemy','UpdateAttack','LockShot','FinishAttack','EnterRecovery','FinishRecovery','CancelAttack','UpdateTelegraph','UpdateCorpse']:signature(E,fn)

    def halted(g):return or_(g,or_(g,g.get('Dead'),g.get('Stopped')),not_(g,g.get('CombatActive')))
    def stop_motion(g):
        g.do('/Script/Engine.MovementComponent','StopMovementImmediately',self=g.get('CharacterMovement',owner=CHAR))
        g.do(MOVE,'DisableMovement',self=g.get('CharacterMovement',owner=CHAR))
        ctrl=g.pure(PAWN,'GetController')
        g.if_(g.valid(ctrl),lambda:g.do(AI,'StopMovement',self=g.cast(ctrl,AI)))
    def line(g,start,end,draw='None'):
        return g.do(SYS,'LineTraceSingle',Start=start,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType=draw,DrawTime=0.12)
    def target_hit(g,hit):return g.op('EqualEqual_ObjectObject',g.pure(GAME,'BreakHitResult',Hit=hit.out('OutHit')).out('HitActor'),g.get('Target'))
    def update_ray(g):
        g.set('ShotOrigin',g.loc())
        g.set('ShotDirection',g.pure(MATH,'GetDirectionUnitVector',From=g.get('ShotOrigin'),To=g.loc(g.get('Target'))))
    def ray_end(g):return g.op('Add_VectorVector',g.get('ShotOrigin'),g.pure(MATH,'Multiply_VectorFloat',A=g.get('ShotDirection'),B=g.get('AttackRange')))

    g=Graph(E,'ActivateEnemy');g.if_(not_(g,g.get('Dead')),lambda:g.set('CombatActive',True));g.call('RefreshIntent');g.build()
    g=Graph(E,'CancelAttack');g.set('AttackState',0);g.set('WindingUp',False);g.set('CanAttackNow',False);clear_timer(g,'FinishShot');g.build()
    g=Graph(E,'StopEnemy');g.set('Stopped',True);g.set('CombatActive',False);g.call('CancelAttack');stop_motion(g);g.call('TacticalStop');g.call('RefreshIntent');g.build()

    g=Graph(E,'LegacyRefreshIntent')
    ctrl=g.pure(PAWN,'GetController')
    def refresh():
        ai=g.cast(ctrl,AI);board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
        busy=g.op('Greater_IntInt',g.get('AttackState'),0)
        inactive=or_(g,halted(g),not_(g,g.valid(g.get('Target'))))
        g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=or_(g,inactive,busy))
        g.set('CanAttackNow',False)
        def active():
            g.do(BB,'SetValueAsObject',self=board,KeyName='TargetActor',ObjectValue=g.get('Target'))
            enemy_capsule=g.get('CapsuleComponent',owner=CHAR)
            target=g.cast(g.get('Target'),CHAR)
            target_capsule=g.get('CapsuleComponent',target,CHAR)
            radii=add(g,g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleRadius',self=enemy_capsule),g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleRadius',self=target_capsule))
            separation=g.pure(MATH,'VSizeXY',A=g.op('Subtract_VectorVector',g.loc(),g.loc(target)))
            reach=add(g,radii,g.get('MeleeReach'))
            close=g.op('LessEqual_DoubleDouble',separation,reach)
            ranged=g.op('LessEqual_DoubleDouble',distance(g,g.loc(),g.loc(target)),g.get('AttackRange'))
            selected=or_(g,and_(g,eq(g,g.get('Kind'),3),ranged),and_(g,not_(g,eq(g,g.get('Kind'),3)),close))
            heights=add(g,g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleHalfHeight',self=enemy_capsule),g.pure('/Script/Engine.CapsuleComponent','GetScaledCapsuleHalfHeight',self=target_capsule))
            dz=g.pure(MATH,'Abs',A=g.pure(MATH,'BreakVector',InVec=g.op('Subtract_VectorVector',g.loc(),g.loc(target))).out('Z'))
            g.set('CanAttackNow',and_(g,and_(g,selected,g.op('LessEqual_DoubleDouble',dz,heights)),g.pure(AI,'LineOfSightTo',self=ai,Other=target)))
            def chase():
                g.set('DebugState','CHASE')
                def check():
                    g.set('NextPathCheck',add(g,g.now(),1))
                    moved=g.op('Greater_DoubleDouble',distance(g,g.loc(),g.get('LastPosition')),20)
                    def progress():g.set('LastProgressTime',g.now());g.set('LastPosition',g.loc());g.set('NavigationFailure',False)
                    def stuck():
                        def repath():g.set('NavigationFailure',True);g.do(AI,'StopMovement',self=ai)
                        g.if_(g.op('Greater_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastProgressTime')),5),repath)
                    g.if_(moved,progress,stuck)
                g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextPathCheck')),check)
            g.if_(not_(g,busy),lambda:g.if_(g.get('CanAttackNow'),lambda:g.set('DebugState','READY'),chase),lambda:g.set('LastProgressTime',g.now()))
        g.if_(not_(g,inactive),active)
        g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=and_(g,g.get('CanAttackNow'),not_(g,busy)))
    g.if_(g.valid(ctrl),refresh);g.build()

    g=Graph(E,'LegacyTryAttack');g.call('RefreshIntent')
    def begin():
        stop_motion(g);g.set('ShotResolved',False);g.set('WindingUp',True);g.set('AttackSerial',g.op('Add_IntInt',g.get('AttackSerial'),1))
        def shooter():g.set('AttackState',2);g.set('StateEndsAt',add(g,g.now(),g.get('TrackSeconds')));g.set('DebugState','TRACKING')
        def melee():g.set('AttackState',1);g.set('StateEndsAt',add(g,g.now(),g.get('WindupSeconds')));g.set('DebugState','MELEE WINDUP')
        g.if_(eq(g,g.get('Kind'),3),shooter,melee);g.call('RefreshIntent')
    g.if_(and_(g,and_(g,g.get('CanAttackNow'),eq(g,g.get('AttackState'),0)),not_(g,halted(g))),begin);g.build()
    g=Graph(E,'LockShot');update_ray(g);g.set('AttackState',3);g.set('StateEndsAt',add(g,g.now(),g.get('LockSeconds')));g.set('DebugState','LOCKED');g.build()
    g=Graph(E,'EnterRecovery');g.set('AttackState',4);g.set('WindingUp',False);g.set('DebugState','RECOVERY')
    duration=g.pure(MATH,'SelectFloat',A=g.get('AttackCooldown'),B=g.get('MeleeRecovery'),bPickA=eq(g,g.get('Kind'),3))
    g.set('StateEndsAt',add(g,g.now(),duration));g.build()
    g=Graph(E,'FinishRecovery');g.call('CancelAttack');g.do(MOVE,'SetMovementMode',self=g.get('CharacterMovement',owner=CHAR),NewMovementMode='MOVE_Walking');g.call('RefreshIntent');g.build()
    g=Graph(E,'FinishAttack')
    def finish():
        g.set('ShotResolved',True);g.notify('OnAttackFeedback')
        def apply():g.do(GAME,'ApplyDamage',DamagedActor=g.get('Target'),BaseDamage=g.get('Damage'),EventInstigator=g.pure(PAWN,'GetController'),DamageCauser=g.self)
        def shot():g.if_(target_hit(g,line(g,g.get('ShotOrigin'),ray_end(g),'ForDuration')),apply)
        def melee():
            g.call('RefreshIntent')
            g.if_(g.get('CanAttackNow'),lambda:g.if_(target_hit(g,line(g,g.loc(),g.loc(g.get('Target')))),apply))
            g.set('StrikeFeedbackEndsAt',add(g,g.now(),.15))
            g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation='(Pitch=18,Yaw=0,Roll=0)',bSweep=False,bTeleport=True)
        g.if_(eq(g,g.get('Kind'),3),shot,melee);g.call('EnterRecovery')
    ready=and_(g,g.op('GreaterEqual_DoubleDouble',g.now(),g.get('StateEndsAt')),or_(g,eq(g,g.get('AttackState'),1),eq(g,g.get('AttackState'),3)))
    g.if_(and_(g,ready,and_(g,not_(g,or_(g,halted(g),g.get('ShotResolved'))),g.valid(g.get('Target')))),finish);g.build()
    g=Graph(E,'FinishShot');g.call('FinishAttack');g.build() # compatibility entry, guarded above
    g=Graph(E,'UpdateTelegraph')
    g.if_(eq(g,g.get('AttackState'),2),lambda:update_ray(g))
    color=g.pure(MATH,'SelectColor',A='(R=1,G=0.1,B=0.05,A=1)',B='(R=1,G=0.8,B=0.1,A=1)',bPickA=eq(g,g.get('AttackState'),3))
    g.do(SYS,'DrawDebugLine',LineStart=g.get('ShotOrigin'),LineEnd=ray_end(g),LineColor=color,Duration=0,Thickness=4);g.build()
    g=Graph(E,'LegacyUpdateAttack')
    def tick():
        due=g.op('GreaterEqual_DoubleDouble',g.now(),g.get('StateEndsAt'))
        def tracking():
            g.call('RefreshIntent')
            g.if_(g.get('CanAttackNow'),lambda:g.if_(due,lambda:g.call('LockShot')),lambda:g.call('FinishRecovery'))
        g.if_(eq(g,g.get('AttackState'),2),tracking)
        g.if_(or_(g,eq(g,g.get('AttackState'),2),eq(g,g.get('AttackState'),3)),lambda:g.call('UpdateTelegraph'))
        g.if_(and_(g,due,or_(g,eq(g,g.get('AttackState'),1),eq(g,g.get('AttackState'),3))),lambda:g.call('FinishAttack'))
        def recovering():
            g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('StrikeFeedbackEndsAt')),lambda:g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation='(Pitch=0,Yaw=0,Roll=0)',bSweep=False,bTeleport=True))
            g.if_(due,lambda:g.call('FinishRecovery'))
        g.if_(eq(g,g.get('AttackState'),4),recovering)
    g.if_(and_(g,not_(g,halted(g)),g.valid(g.get('Target'))),tick);g.build()
    g=Graph(E,'UpdateCorpse')
    alpha=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('DeathStartedAt')),0.15),Min=0,Max=1)
    g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation=g.pure(MATH,'MakeRotator',Roll=mul(g,alpha,90)),bSweep=False,bTeleport=True)
    g.do(SCENE,'K2_SetRelativeLocation',self=g.get('Proxy'),NewLocation=g.pure(MATH,'MakeVector',Z=mul(g,alpha,-60)),bSweep=False,bTeleport=True);g.build()

    g=Graph(E);g.event('ReceiveBeginPlay');g.set('Health',g.get('BaseHealth'));g.set('Damage',g.get('BaseDamage'));g.set('MoveSpeed',g.get('BaseSpeed'))
    g.set('MaxWalkSpeed',g.get('BaseSpeed'),g.get('CharacterMovement',owner=CHAR),MOVE)
    g.do(PRIM,'SetCollisionResponseToChannel',self=g.get('CapsuleComponent',owner=CHAR),Channel='ECC_Visibility',NewResponse='ECR_Block')
    for kind,name in enumerate(['Basic','Fast','Tank','Shooter']):
        g.if_(eq(g,g.get('Kind'),kind),lambda name=name:g.do(PRIM,'SetMaterial',self=g.get('Proxy'),ElementIndex=0,Material=BASE+'/Testing/Materials/M_'+name))
    g.call('ConfigureHitZones')
    ev=g.event('ReceiveAnyDamage')
    def hurt():
        g.set('Health',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('Health'),ev.out('Damage')),B=0));g.notify('OnHurtFeedback')
        def die():
            g.set('Dead',True);g.set('CombatActive',False);g.call('CancelAttack');stop_motion(g);g.call('TacticalStop')
            g.do(ACT,'SetActorEnableCollision',bNewActorEnableCollision=False);g.set('DeathStartedAt',g.now());g.set('DebugState','DEAD')
            g.if_(g.valid(g.get('Director')),lambda:g.call('ReportEnemyDeath',g.cast(g.get('Director'),cls(D)),cls(D),Enemy=g.self,Killer=ev.out('InstigatedBy'),EnemyRun=g.get('RunId'),Number=g.get('EnemyId'),EnemyKind=g.get('Kind')))
            g.notify('OnDeathFeedback');g.do(ACT,'SetLifeSpan',InLifespan=g.get('CorpseSeconds'))
        g.if_(g.op('LessEqual_DoubleDouble',g.get('Health'),0),die,lambda:g.if_(g.get('TacticalMode'),lambda:g.call('TacticalHurt')))
    g.if_(and_(g,not_(g,halted(g)),g.op('Greater_DoubleDouble',ev.out('Damage'),0)),hurt)
    g.event('ReceiveEndPlay');g.call('TacticalStop')
    g.event('ReceiveTick');g.if_(g.get('Dead'),lambda:g.call('UpdateCorpse'),lambda:g.call('UpdateAttack'));g.build()
    for fn in ['RefreshIntent','TryAttack','UpdateAttack']:
        g=Graph(E,fn);g.if_(g.get('TacticalMode'),lambda fn=fn:g.call('Tactical'+fn),lambda fn=fn:g.call('Legacy'+fn));g.build()
    defaults(E,WindupSeconds=0.5,MeleeRecovery=1,TrackSeconds=0.5,LockSeconds=1,CombatActive=False)
    for kind in ['Basic','Fast','Tank','Shooter']:
        defaults(BASE+'/Enemies/BP_Enemy'+kind,MeleeReach=100 if kind=='Tank' else 75,WindupSeconds=0.5)
    for asset in [E]+[BASE+'/Enemies/BP_Enemy'+x for x in ['Basic','Fast','Tank','Shooter']]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

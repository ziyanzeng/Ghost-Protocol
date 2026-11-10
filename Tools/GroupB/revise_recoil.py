"""Actual view recoil, manual compensation, timed recovery and angular spread."""
ROT='/Script/CoreUObject.Rotator'
def recoil_revision():
    profiles={'RecoilPitch':(.65,.85,1.0),'RecoilYaw':(.10,.16,.20),'RecoveryDelay':(.12,.20,.35),'RecoveryRate':(8,6,3),'SpreadDegrees':(.10,.15,.20)}
    for n,values in profiles.items():var(WEAPON,n+'ByMode','float',str(values),'','array')
    for n in ['LastAimDirection','LastSpreadDirection','LastShotAimPoint']:var(WEAPON,n,'struct','(X=1,Y=0,Z=0)',VECTOR)
    var(WEAPON,'DebugCombatTrace','bool','false')
    var(WEAPON,'SpreadStream','struct','(InitialSeed=703,Seed=703)','/Script/CoreUObject.RandomStream')
    for n,v in [('RecoilDebtPitch',0),('RecoilDebtYaw',0),('LastAppliedRecoilPitch',0),('LastAppliedRecoilYaw',0),('LastRecoilTime',-100),('RecoilDelay',.2),('RecoilRecoveryRate',6),('PendingYawKick',0)]:var(CP,n,default=v)
    var(CP,'ShotStreak','int','0');var(CP,'ManagedView','struct','(Pitch=0,Yaw=0,Roll=0)',ROT)
    var(CP,'RecoilStream','struct','(InitialSeed=9851,Seed=9851)','/Script/CoreUObject.RandomStream')
    signature(CP,'ApplyShotRecoil');signature(CP,'UpdateRecoil',[param('DeltaSeconds')]);signature(WEAPON,'CalculateShotTransform',[param('TargetPosition','struct',VECTOR)],[param('Transform','struct','/Script/CoreUObject.Transform')])
    for bp,pistol in [(WEAPONS+'/BP_ShooterWeapon_Pistol',True),(WEAPONS+'/BP_ShooterWeapon_Rifle',False)]:
        values={'RecoilPitch':(1.2,)*3,'RecoilYaw':(.15,)*3,'RecoveryDelay':(.18,)*3,'RecoveryRate':(6,)*3,'SpreadDegrees':(.20,)*3} if pistol else profiles
        defaults(bp,**{k+'ByMode':'('+','.join(map(str,v))+')' for k,v in values.items()})
    def element(g,weapon,n):return g.pure(ARRAY,'Array_Get',TargetArray=g.get(n+'ByMode',weapon,cls(WEAPON)),Index=g.get('FireMode',weapon,cls(WEAPON))).out('Item')
    def rotation(g,pc):return g.pure(MATH,'NormalizedDeltaRotator',A=g.pure(CTRL,'GetControlRotation',self=pc),B='(Pitch=0,Yaw=0,Roll=0)')
    g=Graph(CP,'ApplyShotRecoil');pc=g.pure(PAWN,'GetController');w=g.get('Current Weapon',owner=cls(SHOOTER))
    def kick():
        g.call('UpdateRecoil',DeltaSeconds=0)
        g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastRecoilTime')),.35),lambda:g.set('ShotStreak',0))
        g.set('ShotStreak',g.op('Add_IntInt',g.get('ShotStreak'),1));g.set('LastRecoilTime',g.now())
        g.set('RecoilDelay',element(g,w,'RecoveryDelay'));g.set('RecoilRecoveryRate',element(g,w,'RecoveryRate'))
        scale=add(g,1,mul(g,g.op('Min',g.op('Subtract_IntInt',g.get('ShotStreak'),1),8),.075))
        scale=g.pure(MATH,'SelectFloat',A=scale,B=1,bPickA=and_(g,g.get('SupportsFireModes',w,cls(WEAPON)),eq(g,g.get('FireMode',w,cls(WEAPON)),2)))
        amount=mul(g,element(g,w,'RecoilPitch'),scale);spread=element(g,w,'RecoilYaw')
        g.set('PendingYawKick',g.pure(MATH,'RandomFloatInRangeFromStream',Stream=g.get('RecoilStream'),Min=mul(g,spread,-1),Max=spread))
        current=g.pure(MATH,'BreakRotator',InRot=rotation(g,pc))
        pitch=g.pure(MATH,'FClamp',Value=add(g,current.out('Pitch'),amount),Min=-89,Max=89)
        g.set('LastAppliedRecoilPitch',g.op('Subtract_DoubleDouble',pitch,current.out('Pitch')));g.set('LastAppliedRecoilYaw',g.get('PendingYawKick'))
        text=g.pure(STR,'BuildString_Double',AppendTo=g.pure(STR,'BuildString_Double',AppendTo='',Prefix='Recoil degrees pitch=',InDouble=g.get('LastAppliedRecoilPitch'),Suffix=' yaw='),Prefix='',InDouble=g.get('LastAppliedRecoilYaw'),Suffix='')
        g.if_(g.get('DebugCombatTrace'),lambda:g.do(SYS,'PrintString',InString=text,bPrintToScreen=False,bPrintToLog=True))
        g.set('RecoilDebtPitch',add(g,g.get('RecoilDebtPitch'),g.op('Subtract_DoubleDouble',pitch,current.out('Pitch'))))
        g.set('RecoilDebtYaw',add(g,g.get('RecoilDebtYaw'),g.get('PendingYawKick')))
        g.set('ManagedView',g.pure(MATH,'MakeRotator',Pitch=pitch,Yaw=add(g,current.out('Yaw'),g.get('PendingYawKick'))))
        g.do(CTRL,'SetControlRotation',self=pc,NewRotation=g.get('ManagedView'))
    g.if_(and_(g,not_(g,g.get('CombatEnded')),g.valid(w)),kick);g.build()
    g=Graph(CP,'UpdateRecoil');pc=g.pure(PAWN,'GetController')
    def update():
        # Snapshot before changing debt or view: pure nodes otherwise reevaluate after each Set.
        g.set('CurrentRecoilView',rotation(g,pc))
        delta=g.pure(MATH,'BreakRotator',InRot=g.pure(MATH,'NormalizedDeltaRotator',A=g.get('CurrentRecoilView'),B=g.get('ManagedView')))
        def compensate(axis):
            debt=g.get('RecoilDebt'+axis);input_=delta.out(axis)
            opposite=g.op('Less_DoubleDouble',mul(g,debt,input_),0)
            magnitude=g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.pure(MATH,'Abs',A=debt),g.pure(MATH,'Abs',A=input_)),B=0)
            sign=g.pure(MATH,'SignOfFloat',A=debt)
            g.if_(opposite,lambda:g.set('RecoilDebt'+axis,mul(g,magnitude,sign)))
        compensate('Pitch');compensate('Yaw')
        g.set('ManagedView',g.get('CurrentRecoilView'))
        def recover():
            g.set('RecoveryPitchStep',g.pure(MATH,'FMin',A=g.get('RecoilDebtPitch'),B=mul(g,g.inp('DeltaSeconds'),g.get('RecoilRecoveryRate'))))
            g.set('RecoveryYawStep',mul(g,g.pure(MATH,'SignOfFloat',A=g.get('RecoilDebtYaw')),g.pure(MATH,'FMin',A=g.pure(MATH,'Abs',A=g.get('RecoilDebtYaw')),B=mul(g,g.inp('DeltaSeconds'),g.get('RecoilRecoveryRate')))))
            current=g.pure(MATH,'BreakRotator',InRot=g.get('CurrentRecoilView'))
            g.set('ManagedView',g.pure(MATH,'MakeRotator',Pitch=g.op('Subtract_DoubleDouble',current.out('Pitch'),g.get('RecoveryPitchStep')),Yaw=g.op('Subtract_DoubleDouble',current.out('Yaw'),g.get('RecoveryYawStep'))))
            for axis in ['Pitch','Yaw']:g.set('RecoilDebt'+axis,g.op('Subtract_DoubleDouble',g.get('RecoilDebt'+axis),g.get('Recovery'+axis+'Step')))
            g.do(CTRL,'SetControlRotation',self=pc,NewRotation=g.get('ManagedView'))
        g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastRecoilTime')),g.get('RecoilDelay')),recover)
    var(CP,'CurrentRecoilView','struct','(Pitch=0,Yaw=0,Roll=0)',ROT)
    for n in ['RecoveryPitchStep','RecoveryYawStep']:var(CP,n,default=0)
    g.if_(and_(g,not_(g,g.get('CombatEnded')),g.valid(pc)),update);g.build()
    g=Graph(CP);g.event('Add Weapon Recoil',cls(HOLDER));g.call('ApplyShotRecoil');ev=g.event('ReceiveTick');g.call('UpdateRecoil',DeltaSeconds=ev.out('DeltaSeconds'));g.build(clear=False,remove_guids=[n['id'] for n in event_nodes(CP) if n['title'].startswith('Event Add Weapon Recoil') or n['title']=='Event Tick'])
    # Replace distance-dependent target jitter with one cached angular cone draw per shot.
    g=Graph(WEAPON,'CalculateShotTransform')
    owner=g.pure(ACT,'GetOwner');pawn=g.cast(owner,CHAR);pc=g.pure(PAWN,'GetController',self=pawn)
    # Preserve template AI owners' supplied target; only player weapons use camera aim.
    g.if_(not_(g,g.pure(PAWN,'IsPlayerControlled',self=pawn)),lambda:g.ret(Transform=g.pure(cls(WEAPON),'Calculate Bullet Spawn Transform',**{'Target Position':g.inp('TargetPosition')}).out('NewParam')))
    cam=g.pure(GAME,'GetPlayerCameraManager',PlayerIndex=0);start=g.pure('/Script/Engine.PlayerCameraManager','GetCameraLocation',self=cam)
    direction=g.pure(MATH,'GetForwardVector',InRot=g.pure(CTRL,'GetControlRotation',self=pc));g.set('LastAimDirection',direction)
    g.set('LastSpreadDirection',g.pure(MATH,'RandomUnitVectorInConeInDegreesFromStream',Stream=g.get('SpreadStream'),ConeDir=g.get('LastAimDirection'),ConeHalfAngleInDegrees=element(g,g.self,'SpreadDegrees')))
    end=g.op('Add_VectorVector',start,g.pure(MATH,'Multiply_VectorFloat',A=g.get('LastSpreadDirection'),B=10000))
    trace=g.do(SYS,'LineTraceSingle',Start=start,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType='None',ActorsToIgnore=g.get('IgnoredShotActors'))
    hit=g.pure(GAME,'BreakHitResult',Hit=trace.out('OutHit'))
    target=g.pure(MATH,'SelectVector',A=hit.out('ImpactPoint'),B=end,bPickA=trace)
    g.set('LastShotAimPoint',target)
    text=g.pure(STR,'BuildString_Vector',AppendTo=g.pure(STR,'BuildString_Vector',AppendTo='',Prefix='Shot aim=',InVector=g.get('LastAimDirection'),Suffix=' spread='),Prefix='',InVector=g.get('LastSpreadDirection'),Suffix='')
    g.if_(g.get('DebugCombatTrace'),lambda:g.do(SYS,'PrintString',InString=text,bPrintToScreen=False,bPrintToLog=True))
    muzzle=g.pure(SCENE,'GetSocketLocation',self=g.get('FP_Weapon'),InSocketName='Muzzle')
    transform=g.pure(MATH,'MakeTransform',Location=muzzle,Rotation=g.pure(MATH,'FindLookAtRotation',Start=muzzle,Target=target),Scale='(X=1,Y=1,Z=1)')
    var(WEAPON,'IgnoredShotActors','object','',ACT,'array')
    g.ret(Transform=transform);g.build()
    # Rewire only the spawn-transform provider; preserve shot accounting and effects.
    nodes=next(x for x in run('inspect',WEAPON)['graphs'] if x['name']=='Fire Bullet')['nodes'];old=next((n for n in nodes if n.get('function')=='Calculate Bullet Spawn Transform'),None)
    # CalculateShotTransform contains a trace and must execute before SpawnActor.
    if old:
        spawn=next(n for n in nodes if n['node_class']=='K2Node_SpawnActorFromClass')
        g=Graph(WEAPON,'Fire Bullet');g.tail=[Pin('entry','then')]
        g.do(ARRAY,'Array_Clear',TargetArray=g.get('IgnoredShotActors'));g.do(ARRAY,'Array_Add',TargetArray=g.get('IgnoredShotActors'),NewItem=g.pure(ACT,'GetOwner'))
        calculation=g.call('CalculateShotTransform',TargetPosition=g.inp('Target Position'))
        g.links.append([calculation.node,'then',spawn['id'],'execute']);g.links.append([calculation.node,'Transform',spawn['id'],'SpawnTransform'])
        g.build(clear=False,remove_guids=[old['id']])
    # Mode key is enabled only once full state/recoil behavior exists.
    g=Graph(CPC);g.key('B');pawn=g.pure(CTRL,'K2_GetPawn')
    def cycle():
        p=g.cast(pawn,cls(CP));w=g.get('Current Weapon',p,cls(SHOOTER))
        g.if_(and_(g,not_(g,g.get('CombatEnded',p,cls(CP))),g.valid(w)),lambda:g.call('CycleFireMode',w,cls(WEAPON)))
    g.if_(g.valid(pawn),cycle);g.build(clear=False,remove_guids=[n['id'] for n in event_nodes(CPC) if n['node_class']=='K2Node_InputKey' and n['title']=='B'])
    for asset in [CP,CPC,WEAPON,WEAPONS+'/BP_ShooterWeapon_Pistol',WEAPONS+'/BP_ShooterWeapon_Rifle']:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

"""Atomic full-wave preparation/commit, bounded at forty enemies."""
def wave_revision():
    var(D,'ObservationMode','bool','false')
    for fn in ['LegacyPulse','ObservationPulse']:signature(D,fn)
    for fn in ['LegacyStartRun','ObservationStartRun']:signature(D,fn,[param('TargetPlayer','object',ACT)])
    for n,v in [('MaxWaveEnemies',40),('BatchKind',0),('CandidateOffset',0)]:var(D,n,'int',v)
    for n,v in [('RetrySeconds',0.5),('PrepareStartedAt',0),('SpawnRadius',34),('SpawnHalfHeight',88)]:var(D,n,default=v)
    for n in ['BatchInProgress','CandidateFound','BatchFailed','SpaceFree']:var(D,n,'bool','false')
    var(D,'FailureReason','string','')
    var(D,'LastBatchIssue','string','');var(SP,'InvalidReason','string','')
    var(D,'WaveKinds','int','','','array');var(D,'ReservedPositions','struct','',VECTOR,'array');var(D,'ReservedRadii','float','','','array')
    var(D,'CandidatePosition','struct','(X=0,Y=0,Z=0)',VECTOR)
    for n in ['PrepareWave','SelectEnemyKind','FindBatchPosition','FailRun']:signature(D,n)
    signature(SP,'ValidateCandidate',[param('Player','object',ACT),param('MinDistance'),param('Candidate','struct',VECTOR),param('Radius'),param('HalfHeight'),param('NavData','object','/Script/NavigationSystem.NavigationData')],[param('Valid','bool'),param('Projected','struct',VECTOR)])
    for n in ['StandardNav','TankNav','SelectedNav']:var(D,n,'object','None','/Script/NavigationSystem.NavigationData')
    var(D,'UseVariantSizes','bool','false')
    # Preserve scaling, death validation and reset contracts from original generator.
    source=(ROOT/'Tools/GroupB/build_waves.py').read_text().split('\nspawn_graph();director_graphs();save_all()')[0]
    source=source.replace("g.get('MaxAlive')","g.get('MaxWaveEnemies')")
    source=source.replace("g.do(ARRAY,'Array_AddUnique',TargetArray=g.get('ActiveEnemies'),NewItem=g.get('LastSpawned'))", "g.do(ARRAY,'Array_AddUnique',TargetArray=g.get('ActiveEnemies'),NewItem=g.get('LastSpawned'))\n        g.if_(not_(g,g.get('BatchInProgress')),lambda:g.call('ActivateEnemy',enemy,cls(E)))")
    source=source.replace("g=Graph(D,'StartRun')","g=Graph(D,'LegacyStartRun')")
    scope=dict(globals());exec(source,scope);scope['director_graphs']()
    def idx(g,a,i):return g.pure(ARRAY,'Array_Get',TargetArray=a,Index=i).out('Item')
    def loop(g,last,fn):
        p=g.bind(g.node('macro',name='ForLoop'),{'FirstIndex':0,'LastIndex':last});g.exec(p,inp='execute',out='LoopBody');fn(p.out('Index'));g.tail=[p.out('Completed')]
    # One source of spawn validity, including an explicit navigation dataset.
    g=Graph(SP,'ValidateCandidate');g.set('ValidResult',False);g.set('InvalidReason','anchor disabled or player unavailable')
    def evaluate():
        g.set('InvalidReason','no matching navigation at candidate')
        projected=g.pure(NAV,'K2_ProjectPointToNavigation',Point=g.inp('Candidate'),NavData=g.inp('NavData'),QueryExtent='(X=100,Y=100,Z=400)')
        def on_nav():
            g.set('InvalidReason','candidate is within ten metres of player')
            pos=projected.out('ProjectedLocation');g.set('SpawnLocation',g.op('Add_VectorVector',pos,g.pure(MATH,'MakeVector',Z=add(g,g.inp('HalfHeight'),8))))
            def space():
                g.set('InvalidReason','candidate capsule is obstructed')
                trace=g.do(SYS,'CapsuleTraceSingleByProfile',Start=g.get('SpawnLocation'),End=g.get('SpawnLocation'),Radius=g.inp('Radius'),HalfHeight=g.inp('HalfHeight'),ProfileName='Pawn',bTraceComplex=False,DrawDebugType='None',bIgnoreSelf=True)
                def path():
                    g.set('InvalidReason','no complete path on the selected navigation agent')
                    result=g.do(NAV,'FindPathToLocationSynchronously',PathStart=pos,PathEnd=g.loc(g.inp('Player')),PathfindingContext=g.inp('NavData'))
                    g.if_(g.valid(result),lambda:g.set('ValidResult',and_(g,g.pure(HPATH,'IsValid',self=result),not_(g,g.pure(HPATH,'IsPartial',self=result)))))
                g.if_(not_(g,trace),path)
            g.if_(g.op('GreaterEqual_DoubleDouble',g.pure(MATH,'VSizeXY',A=g.op('Subtract_VectorVector',g.get('SpawnLocation'),g.loc(g.inp('Player')))),g.inp('MinDistance')),space)
        g.if_(projected,on_nav)
    g.if_(and_(g,g.get('Enabled'),g.valid(g.inp('Player'))),evaluate);g.ret(Valid=g.get('ValidResult'),Projected=g.get('SpawnLocation'));g.build()

    g=Graph(D,'SelectEnemyKind');g.set('SelectedKind',0)
    def mixed():
        def full():
            weights=[g.op('Max',g.get(n+'Weight'),0) for n in ['Basic','Fast','Tank','Shooter']]
            a=weights[0];b=g.op('Add_IntInt',a,weights[1]);c=g.op('Add_IntInt',b,weights[2]);total=g.op('Add_IntInt',c,weights[3])
            g.set('SelectedKind',g.pure(MATH,'RandomIntegerFromStream',Max=g.op('Max',total,1),Stream=g.get('RandomStream')))
            value=g.get('SelectedKind')
            g.if_(g.op('Greater_IntInt',total,0),lambda:g.if_(g.op('Less_IntInt',value,a),lambda:g.set('SelectedKind',0),lambda:g.if_(g.op('Less_IntInt',value,b),lambda:g.set('SelectedKind',1),lambda:g.if_(g.op('Less_IntInt',value,c),lambda:g.set('SelectedKind',2),lambda:g.set('SelectedKind',3)))),lambda:g.set('SelectedKind',0))
        def early():
            g.set('SelectedKind',g.pure(MATH,'RandomIntegerFromStream',Max=100,Stream=g.get('RandomStream')))
            g.if_(g.op('Less_IntInt',g.get('SelectedKind'),g.get('EarlyFastPercent')),lambda:g.set('SelectedKind',1),lambda:g.set('SelectedKind',0))
        g.if_(g.op('GreaterEqual_IntInt',g.get('WaveIndex'),4),full,early)
    g.if_(and_(g,g.get('MixedWaves'),g.op('Greater_IntInt',g.get('WaveIndex'),1)),mixed);g.build()
    g=Graph(D,'StartNextWave')
    def start():
        g.set('WaveIndex',g.op('Add_IntInt',g.get('WaveIndex'),1));g.set('Phase',3);g.set('FailureReason','');g.set('BreakRemaining',0)
        count=g.op('Min',g.get('MaxWaveEnemies'),g.op('Add_IntInt',g.get('BaseCount'),g.op('Multiply_IntInt',g.op('Subtract_IntInt',g.get('WaveIndex'),1),g.get('CountIncrement'))))
        g.set('PendingSpawns',g.op('Max',count,1));g.set('PrepareStartedAt',g.now());g.set('NextSpawnAt',g.now())
        g.do(ARRAY,'Array_Clear',TargetArray=g.get('WaveKinds'))
        loop(g,g.op('Subtract_IntInt',g.get('PendingSpawns'),1),lambda i:(g.call('SelectEnemyKind'),g.do(ARRAY,'Array_Add',TargetArray=g.get('WaveKinds'),NewItem=g.get('SelectedKind'))))
        # Preserve the public start event's original lifecycle semantics: the
        # wallet/run ledger resets before any spawn or reward can occur.
        g.notify('OnWaveStarted',WaveNumber=g.get('WaveIndex'))
    g.if_(and_(g,g.get('Running'),eq(g,length(g,g.get('ActiveEnemies')),0)),start);g.build()

    g=Graph(D,'FindBatchPosition');g.set('CandidateFound',False);g.set('SpawnRadius',34);g.set('SpawnHalfHeight',88);g.set('LastBatchIssue','no spawn anchors found')
    def size():
        for kind,r,h in [(1,22.7,58.7),(2,68,176),(3,27.2,88)]:g.if_(eq(g,g.get('BatchKind'),kind),lambda r=r,h=h:(g.set('SpawnRadius',r),g.set('SpawnHalfHeight',h)))
    g.if_(g.get('UseVariantSizes'),size)
    g.set('CandidateOffset',g.pure(MATH,'RandomIntegerFromStream',Max=g.op('Max',length(g,g.get('SpawnPoints')),1),Stream=g.get('RandomStream')))
    def point(actor,index):
        pointidx=g.op('Percent_IntInt',g.op('Add_IntInt',index,g.get('CandidateOffset')),length(g,g.get('SpawnPoints')))
        sp=g.cast(idx(g,g.get('SpawnPoints'),pointidx),cls(SP))
        for x,y in [(0,0),(300,0),(-300,0),(0,300),(0,-300)]:
            def candidate(x=x,y=y):
                pos=g.op('Add_VectorVector',g.loc(sp),f'(X={x},Y={y},Z=0)')
                g.set('SelectedNav',g.get('StandardNav'))
                g.if_(and_(g,g.get('UseVariantSizes'),eq(g,g.get('BatchKind'),2)),lambda:g.set('SelectedNav',g.get('TankNav')))
                nav=g.get('SelectedNav')
                valid=g.call('ValidateCandidate',sp,cls(SP),Player=g.get('Player'),MinDistance=g.get('MinSpawnDistance'),Candidate=pos,Radius=g.get('SpawnRadius'),HalfHeight=g.get('SpawnHalfHeight'),NavData=nav)
                def available():
                    g.set('CandidatePosition',valid.out('Projected'));g.set('SpaceFree',True)
                    def reserved(loc,i):
                        dist=g.pure(MATH,'VSizeXY',A=g.op('Subtract_VectorVector',g.get('CandidatePosition'),loc))
                        gap=add(g,add(g,g.get('SpawnRadius'),idx(g,g.get('ReservedRadii'),i)),20)
                        g.if_(g.op('Less_DoubleDouble',dist,gap),lambda:(g.set('SpaceFree',False),g.set('LastBatchIssue','candidate overlaps this batch reservation')))
                    g.each(g.get('ReservedPositions'),reserved)
                    def reserve():
                        g.do(ARRAY,'Array_Add',TargetArray=g.get('ReservedPositions'),NewItem=g.get('CandidatePosition'));g.do(ARRAY,'Array_Add',TargetArray=g.get('ReservedRadii'),NewItem=g.get('SpawnRadius'));g.set('CandidateFound',True)
                    g.if_(g.get('SpaceFree'),reserve)
                g.if_(valid.out('Valid'),available,lambda:g.set('LastBatchIssue',g.get('InvalidReason',sp,cls(SP))))
            g.if_(not_(g,g.get('CandidateFound')),candidate)
    g.each(g.get('SpawnPoints'),point);g.build()

    g=Graph(D,'TrySpawn')
    def attempt():
        g.set('NextSpawnAt',add(g,g.now(),g.get('RetrySeconds')));g.set('BatchFailed',False)
        g.do(ARRAY,'Array_Clear',TargetArray=g.get('ReservedPositions'));g.do(ARRAY,'Array_Clear',TargetArray=g.get('ReservedRadii'))
        g.set('SpawnPoints',g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(SP)).out('OutActors'))
        def prepare(kind,i):
            def one():g.set('BatchKind',kind);g.call('FindBatchPosition');g.if_(not_(g,g.get('CandidateFound')),lambda:g.set('BatchFailed',True))
            g.if_(not_(g,g.get('BatchFailed')),one)
        g.each(g.get('WaveKinds'),prepare)
        def commit():
            g.set('BatchInProgress',True)
            def spawn(kind,i):
                def one():
                    actor=g.call('SpawnKind',KindToSpawn=kind,Location=idx(g,g.get('ReservedPositions'),i)).out('Spawned')
                    g.if_(not_(g,g.valid(actor)),lambda:(g.set('BatchFailed',True),g.set('LastBatchIssue','SpawnActor failed or live capacity changed during commit')))
                g.if_(not_(g,g.get('BatchFailed')),one)
            g.each(g.get('WaveKinds'),spawn)
            def rollback():
                g.each(g.get('ActiveEnemies'),lambda a,i:g.if_(g.valid(a),lambda:g.do(ACT,'K2_DestroyActor',self=a)))
                g.do(ARRAY,'Array_Clear',TargetArray=g.get('ActiveEnemies'))
            def success():
                g.set('PendingSpawns',0);g.set('Phase',1);g.set('FailureReason','')
                g.each(g.get('ActiveEnemies'),lambda a,i:g.call('ActivateEnemy',g.cast(a,cls(E)),cls(E)))
            g.if_(g.get('BatchFailed'),rollback,success);g.set('BatchInProgress',False)
        g.if_(not_(g,g.get('BatchFailed')),commit)
        def failure():
            g.set('SpawnFailures',g.op('Add_IntInt',g.get('SpawnFailures'),1))
            detail=g.pure(STR,'Concat_StrStr',A='SPAWN BLOCKED: ',B=g.get('LastBatchIssue'))
            g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('PrepareStartedAt')),5),lambda:g.set('FailureReason',detail))
        g.if_(g.get('BatchFailed'),failure)
    g.if_(and_(g,g.get('Running'),eq(g,g.get('Phase'),3)),attempt);g.build()
    g=Graph(D,'FailRun');g.set('FailureReason','RUN FAILED: enemy disappeared without a death event');g.call('StopRun');g.build()
    g=Graph(D,'ReconcileEnemies')
    def check(a,i):
        g.if_(not_(g,g.valid(a)),lambda:g.call('FailRun'),lambda:g.if_(g.get('NavigationFailure',g.cast(a,cls(E)),cls(E)),lambda:g.set('AnyNavigationFailure',True)))
    g.each(g.get('ActiveEnemies'),check);g.build()
    g=Graph(D,'LegacyPulse')
    def tick():
        def prepare():g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextSpawnAt')),lambda:g.call('TrySpawn'))
        def combat():
            g.call('ReconcileEnemies')
            def clear():g.set('Phase',2);g.set('BreakEndsAt',add(g,g.now(),g.get('BreakSeconds')));g.notify('OnWaveCleared',WaveNumber=g.get('WaveIndex'))
            g.if_(and_(g,g.get('Running'),and_(g,eq(g,g.get('PendingSpawns'),0),eq(g,length(g,g.get('ActiveEnemies')),0))),clear)
        def rest():
            g.set('BreakRemaining',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('BreakEndsAt'),g.now()),B=0))
            g.if_(g.op('LessEqual_DoubleDouble',g.get('BreakRemaining'),0),lambda:g.call('StartNextWave'))
        g.if_(eq(g,g.get('Phase'),3),prepare,lambda:g.if_(eq(g,g.get('Phase'),1),combat,lambda:g.if_(eq(g,g.get('Phase'),2),rest)))
    g.if_(g.get('Running'),tick);g.build()
    g=Graph(D,'Pulse');g.if_(g.get('ObservationMode'),lambda:g.call('ObservationPulse'),lambda:g.call('LegacyPulse'));g.build()
    g=Graph(D,'StartRun');g.if_(g.get('ObservationMode'),lambda:g.call('ObservationStartRun',TargetPlayer=g.inp('TargetPlayer')),lambda:g.call('LegacyStartRun',TargetPlayer=g.inp('TargetPlayer')));g.build()
    defaults(D,MaxWaveEnemies=40,MaxAlive=40,RetrySeconds=0.5)
    for asset in [D,SP]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

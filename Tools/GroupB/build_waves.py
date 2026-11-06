"""Blueprint wave scheduling, spawn validation and single death-event authority."""

def spawn_graph():
    g=Graph(SP,'ValidateSpawn');g.set('ValidResult',False)
    def evaluate():
        projected=g.pure(NAV,'K2_ProjectPointToNavigation',Point=g.loc(),QueryExtent='(X=80,Y=80,Z=300)')
        def on_nav():
            pos=projected.out('ProjectedLocation')
            g.set('SpawnLocation',g.pure(MATH,'Add_VectorVector',A=pos,B='(X=0,Y=0,Z=96)'))
            far=g.op('GreaterEqual_DoubleDouble',distance(g,g.get('SpawnLocation'),g.loc(g.inp('Player'))),g.inp('MinDistance'))
            def check_space():
                trace=g.do(SYS,'CapsuleTraceSingleByProfile',Start=g.get('SpawnLocation'),End=g.get('SpawnLocation'),Radius=34,HalfHeight=88,ProfileName='BlockAll',bTraceComplex=False,DrawDebugType='None',bIgnoreSelf=True)
                def check_path():
                    path=g.do(NAV,'FindPathToLocationSynchronously',PathStart=pos,PathEnd=g.loc(g.inp('Player')),PathfindingContext=g.inp('Player'))
                    def valid_path():g.set('ValidResult',and_(g,g.pure(HPATH,'IsValid',self=path),not_(g,g.pure(HPATH,'IsPartial',self=path))))
                    g.if_(g.valid(path),valid_path)
                g.if_(not_(g,trace),check_path)
            g.if_(far,check_space)
        g.if_(projected,on_nav)
    g.if_(and_(g,g.get('Enabled'),g.valid(g.inp('Player'))),evaluate)
    g.ret(Valid=g.get('ValidResult'));g.build()

def director_graphs():
    signature(D,'AutoBegin')
    g=Graph(D);g.event('ReceiveBeginPlay');g.if_(g.get('AutoStart'),lambda:timer(g,'AutoBegin',0.75));g.build()
    g=Graph(D,'AutoBegin');g.call('StartRun',TargetPlayer=g.pure(GAME,'GetPlayerPawn',PlayerIndex=0));g.build()

    g=Graph(D,'StopRun');g.set('Running',False);g.set('Phase',0);clear_timer(g,'Pulse');clear_timer(g,'AutoBegin')
    def stop(actor,index):
        def valid():g.call('StopEnemy',g.cast(actor,cls(E)),cls(E))
        g.if_(g.valid(actor),valid)
    g.each(g.get('ActiveEnemies'),stop);g.build()

    g=Graph(D,'ResetRun');g.call('StopRun')
    all_enemies=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(E));g.set('CleanupEnemies',all_enemies.out('OutActors'))
    g.do(ARRAY,'Array_Clear',TargetArray=g.get('ActiveEnemies'))
    g.each(g.get('CleanupEnemies'),lambda actor,index:g.if_(g.valid(actor),lambda:g.do(ACT,'K2_DestroyActor',self=actor)))
    g.do(ARRAY,'Array_Clear',TargetArray=g.get('CleanupEnemies'))
    for name in ['WaveIndex','PendingSpawns','NextEnemyId','DeathNotifications','SpawnFailures']:g.set(name,0)
    g.set('BreakRemaining',0);g.set('AnyNavigationFailure',False);g.set('LastSpawned','None');g.build()

    g=Graph(D,'StartRun');g.call('ResetRun');g.set('Player',g.inp('TargetPlayer'))
    def start():
        g.set('RunId',g.op('Add_IntInt',g.get('RunId'),1))
        g.set('RandomStream',g.pure(MATH,'MakeRandomStream',InitialSeed=g.get('RandomSeed')))
        g.set('Running',True);g.call('StartNextWave');timer(g,'Pulse',0.1,True)
    g.if_(g.valid(g.get('Player')),start);g.build()

    g=Graph(D,'StartNextWave')
    def start():
        g.set('WaveIndex',g.op('Add_IntInt',g.get('WaveIndex'),1))
        count=g.op('Add_IntInt',g.get('BaseCount'),g.op('Multiply_IntInt',g.op('Subtract_IntInt',g.get('WaveIndex'),1),g.get('CountIncrement')))
        g.set('PendingSpawns',count);g.set('Phase',1);g.set('BreakRemaining',0)
        g.set('NextSpawnAt',add(g,g.now(),g.get('SpawnInterval')));g.notify('OnWaveStarted',WaveNumber=g.get('WaveIndex'))
    g.if_(and_(g,g.get('Running'),eq(g,length(g,g.get('ActiveEnemies')),0)),start);g.build()

    g=Graph(D,'ReconcileEnemies');g.set('CleanupEnemies',g.get('ActiveEnemies'))
    def reconcile(actor,index):
        def missing():
            removed=g.do(ARRAY,'Array_RemoveItem',TargetArray=g.get('ActiveEnemies'),Item=actor)
            def replace():g.set('PendingSpawns',g.op('Add_IntInt',g.get('PendingSpawns'),1));print_(g,'Group B: unexpectedly removed enemy requeued; no death reward.')
            g.if_(removed,replace)
        def alive():
            enemy=g.cast(actor,cls(E))
            g.if_(g.get('NavigationFailure',enemy,cls(E)),lambda:g.set('AnyNavigationFailure',True))
        g.if_(g.valid(actor),alive,missing)
    g.each(g.get('CleanupEnemies'),reconcile);g.build()

    g=Graph(D,'Pulse')
    def tick():
        def combat():
            g.call('ReconcileEnemies')
            room=g.op('Less_IntInt',length(g,g.get('ActiveEnemies')),g.get('MaxAlive'))
            due=g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextSpawnAt'))
            pending=g.op('Greater_IntInt',g.get('PendingSpawns'),0)
            def spawn():g.set('NextSpawnAt',add(g,g.now(),g.get('SpawnInterval')));g.call('TrySpawn')
            g.if_(and_(g,and_(g,room,pending),due),spawn)
            def clear():
                g.set('Phase',2);g.set('BreakEndsAt',add(g,g.now(),g.get('BreakSeconds')));g.set('BreakRemaining',g.get('BreakSeconds'));g.notify('OnWaveCleared',WaveNumber=g.get('WaveIndex'))
            g.if_(and_(g,eq(g,g.get('PendingSpawns'),0),eq(g,length(g,g.get('ActiveEnemies')),0)),clear)
        def rest():
            g.set('BreakRemaining',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('BreakEndsAt'),g.now()),B=0))
            g.if_(g.op('LessEqual_DoubleDouble',g.get('BreakRemaining'),0),lambda:g.call('StartNextWave'))
        g.if_(eq(g,g.get('Phase'),1),combat,lambda:g.if_(eq(g,g.get('Phase'),2),rest))
    g.if_(g.get('Running'),tick);g.build()

    g=Graph(D,'SpawnKind');g.set('LastSpawned','None')
    room=g.op('Less_IntInt',length(g,g.get('ActiveEnemies')),g.get('MaxAlive'))
    g.if_(not_(g,and_(g,g.get('Running'),room)),lambda:g.ret(Spawned=g.get('LastSpawned')))
    transform=g.pure(MATH,'MakeTransform',Location=g.inp('Location'),Rotation='(Pitch=0,Yaw=0,Roll=0)',Scale='(X=1,Y=1,Z=1)')
    def spawn(name):g.set('LastSpawned',g.spawn(cls(BASE+'/Enemies/BP_Enemy'+name),transform))
    g.if_(eq(g,g.inp('KindToSpawn'),0),lambda:spawn('Basic'),lambda:g.if_(eq(g,g.inp('KindToSpawn'),1),lambda:spawn('Fast'),lambda:g.if_(eq(g,g.inp('KindToSpawn'),2),lambda:spawn('Tank'),lambda:spawn('Shooter'))))
    def register():
        g.set('NextEnemyId',g.op('Add_IntInt',g.get('NextEnemyId'),1))
        enemy=g.cast(g.get('LastSpawned'),cls(E))
        wave=g.pure(MATH,'FMax',A=g.op('Subtract_IntInt',g.get('WaveIndex'),1),B=0)
        hp=add(g,1,mul(g,wave,g.get('HealthStep')));damage=add(g,1,mul(g,wave,g.get('DamageStep')))
        speed=g.pure(MATH,'FMin',A=add(g,1,mul(g,wave,g.get('SpeedStep'))),B=g.get('MaxSpeedScale'))
        g.call('InitializeEnemy',enemy,cls(E),WaveDirector=g.self,Player=g.get('Player'),Number=g.get('NextEnemyId'),RunNumber=g.get('RunId'),HealthScale=hp,DamageScale=damage,SpeedScale=speed)
        g.do(ARRAY,'Array_AddUnique',TargetArray=g.get('ActiveEnemies'),NewItem=g.get('LastSpawned'))
    g.if_(g.valid(g.get('LastSpawned')),register);g.ret(Spawned=g.get('LastSpawned'));g.build()

    g=Graph(D,'TrySpawn');g.set('SpawnedThisAttempt',False)
    allowed=and_(g,and_(g,g.get('Running'),eq(g,g.get('Phase'),1)),and_(g,g.op('Greater_IntInt',g.get('PendingSpawns'),0),g.op('Less_IntInt',length(g,g.get('ActiveEnemies')),g.get('MaxAlive'))))
    g.if_(not_(g,allowed),lambda:g.ret())
    points=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(SP));g.set('SpawnPoints',points.out('OutActors'))
    def attempt():
        g.set('SpawnOffset',g.pure(MATH,'RandomIntegerFromStream',Max=length(g,g.get('SpawnPoints')),Stream=g.get('RandomStream')))
        def candidate(actor,index):
            def check():
                idx=g.op('Percent_IntInt',g.op('Add_IntInt',index,g.get('SpawnOffset')),length(g,g.get('SpawnPoints')))
                item=g.pure(ARRAY,'Array_Get',TargetArray=g.get('SpawnPoints'),Index=idx).out('Item')
                point=g.cast(item,cls(SP));valid=g.call('ValidateSpawn',point,cls(SP),Player=g.get('Player'),MinDistance=g.get('MinSpawnDistance')).out('Valid')
                def make():
                    g.set('SelectedKind',0)
                    def mixed():
                        # Cache the random draw once: repeated pure random nodes would change the choice.
                        def choose_full():
                            weights=[g.op('Max',g.get(n+'Weight'),0) for n in ['Basic','Fast','Tank','Shooter']]
                            first=weights[0];second=g.op('Add_IntInt',first,weights[1]);third=g.op('Add_IntInt',second,weights[2]);total=g.op('Add_IntInt',third,weights[3])
                            g.set('SelectedKind',g.pure(MATH,'RandomIntegerFromStream',Max=g.op('Max',total,1),Stream=g.get('RandomStream')))
                            value=g.get('SelectedKind')
                            def select():g.if_(g.op('Less_IntInt',value,first),lambda:g.set('SelectedKind',0),lambda:g.if_(g.op('Less_IntInt',value,second),lambda:g.set('SelectedKind',1),lambda:g.if_(g.op('Less_IntInt',value,third),lambda:g.set('SelectedKind',2),lambda:g.set('SelectedKind',3))))
                            g.if_(g.op('Greater_IntInt',total,0),select,lambda:g.set('SelectedKind',0))
                        def choose_early():
                            g.set('SelectedKind',g.pure(MATH,'RandomIntegerFromStream',Max=100,Stream=g.get('RandomStream')))
                            cutoff=g.op('Subtract_IntInt',100,g.op('Min',g.op('Max',g.get('EarlyFastPercent'),0),100))
                            g.if_(g.op('Less_IntInt',g.get('SelectedKind'),cutoff),lambda:g.set('SelectedKind',0),lambda:g.set('SelectedKind',1))
                        g.if_(g.op('GreaterEqual_IntInt',g.get('WaveIndex'),4),choose_full,choose_early)
                    g.if_(and_(g,g.get('MixedWaves'),g.op('GreaterEqual_IntInt',g.get('WaveIndex'),2)),mixed)
                    spawned=g.call('SpawnKind',KindToSpawn=g.get('SelectedKind'),Location=g.get('SpawnLocation',point,cls(SP))).out('Spawned')
                    def success():g.set('SpawnedThisAttempt',True);g.set('PendingSpawns',g.op('Subtract_IntInt',g.get('PendingSpawns'),1))
                    g.if_(g.valid(spawned),success)
                g.if_(valid,make)
            g.if_(not_(g,g.get('SpawnedThisAttempt')),check)
        g.each(g.get('SpawnPoints'),candidate)
    g.if_(g.op('Greater_IntInt',length(g,g.get('SpawnPoints')),0),attempt)
    g.if_(not_(g,g.get('SpawnedThisAttempt')),lambda:g.set('SpawnFailures',g.op('Add_IntInt',g.get('SpawnFailures'),1)))
    g.build()

    g=Graph(D,'ReportEnemyDeath')
    registered=g.pure(ARRAY,'Array_Contains',TargetArray=g.get('ActiveEnemies'),ItemToFind=g.inp('Enemy'))
    valid=and_(g,and_(g,g.get('Running'),eq(g,g.inp('EnemyRun'),g.get('RunId'))),registered)
    def report():
        enemy=g.cast(g.inp('Enemy'),cls(E))
        authentic=and_(g,g.get('Dead',enemy,cls(E)),and_(g,eq(g,g.get('RunId',enemy,cls(E)),g.inp('EnemyRun')),and_(g,eq(g,g.get('EnemyId',enemy,cls(E)),g.inp('Number')),eq(g,g.get('Kind',enemy,cls(E)),g.inp('EnemyKind')))))
        g.if_(not_(g,authentic),lambda:g.ret())
        removed=g.do(ARRAY,'Array_RemoveItem',TargetArray=g.get('ActiveEnemies'),Item=g.inp('Enemy'))
        def notify():
            g.set('DeathNotifications',g.op('Add_IntInt',g.get('DeathNotifications'),1))
            g.notify('OnEnemyDied',RunNumber=g.get('RunId'),Number=g.inp('Number'),EnemyKind=g.inp('EnemyKind'),Killer=g.inp('Killer'))
        g.if_(removed,notify)
    g.if_(valid,report);g.build()

spawn_graph();director_graphs();save_all()

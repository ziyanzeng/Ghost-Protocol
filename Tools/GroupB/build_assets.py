"""Build the Group B graybox feature as self-contained Blueprint assets.

Run in Unreal's Python editor with the optional GroupBEditor authoring plugin.
No generated game asset inherits from, or calls into, GroupBEditor.
"""
exec((ROOT/'Tools/GroupB/graph.py').read_text())

E=BASE+'/Enemies/BP_EnemyBase'
D=BASE+'/Waves/BP_WaveDirector'
SP=BASE+'/Waves/BP_EnemySpawnPoint'
P=BASE+'/Testing/BP_TestPlayer'
C=BASE+'/AI/BP_EnemyController'
SERVICE=BASE+'/AI/BTS_UpdateIntent'
ATTACK=BASE+'/AI/BTT_Attack'
HUD=BASE+'/Testing/BP_DebugHUD'
GM=BASE+'/Testing/BP_TestGameMode'
GATE=BASE+'/Testing/BP_TestGate'
MOVE='/Script/Engine.CharacterMovementComponent'
CTRL='/Script/Engine.Controller'
PRIM='/Script/Engine.PrimitiveComponent'
SCENE='/Script/Engine.SceneComponent'
HPATH='/Script/NavigationSystem.NavigationPath'
SERVICE_BASE='/Script/AIModule.BTService_BlueprintBase'
TASK_BASE='/Script/AIModule.BTTask_BlueprintBase'
VECTOR='/Script/CoreUObject.Vector'

def setup():
    for path,parent in [(E,CHAR),(D,ACT),(SP,ACT),(C,AI),(SERVICE,SERVICE_BASE),(ATTACK,TASK_BASE),
                        (P,cls('/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter')),
                        (HUD,'/Script/Engine.HUD'),(GM,'/Script/Engine.GameModeBase'),(GATE,ACT)]:
        run('create',path,parent=parent)
    # Primitive visuals remain separate from Character movement/collision.
    for bp,name,kind,props in [
        (E,'Proxy','/Script/Engine.StaticMeshComponent',dict(StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeLocation='(X=0,Y=0,Z=0)',RelativeScale3D='(X=0.55,Y=0.55,Z=1.65)',CollisionProfileName='NoCollision')),
        (SP,'Marker','/Script/Engine.ArrowComponent',dict()),
        (GATE,'Door','/Script/Engine.StaticMeshComponent',dict(StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeScale3D='(X=1,Y=4,Z=3)',CollisionProfileName='BlockAll',bCanEverAffectNavigation='false')),
        (GATE,'NavModifier','/Script/NavigationSystem.NavModifierComponent',dict(AreaClass='/Script/NavigationSystem.NavArea_Null',FailsafeExtent='(X=100,Y=250,Z=250)')),
    ]:
        component(bp,name,kind,**props)
    for name,default in [('BaseHealth',100),('BaseDamage',10),('BaseSpeed',300),('Health',100),('Damage',10),('MoveSpeed',300),('AttackRange',160),('AttackCooldown',1),('NextAttackAt',0),('WindupSeconds',0.5),('CorpseSeconds',1.5),('LastProgressTime',0),('NextPathCheck',0)]:var(E,name,default=default)
    for name in ['Dead','Stopped','WindingUp','CanAttackNow','NavigationFailure']:var(E,name,'bool','false')
    for name in ['EnemyId','RunId','Kind']:var(E,name,'int','0')
    for name in ['Director','Target']:var(E,name,'object','None',ACT)
    var(E,'LastPosition','struct','(X=0,Y=0,Z=0)',VECTOR)
    signature(E,'InitializeEnemy',[param('WaveDirector','object',ACT),param('Player','object',ACT),param('Number','int'),param('RunNumber','int'),param('HealthScale'),param('DamageScale'),param('SpeedScale')])
    for fn in ['RefreshIntent','TryAttack','FinishShot','StopEnemy']:signature(E,fn)
    for ev in ['OnAttackFeedback','OnHurtFeedback','OnDeathFeedback']:signature(E,ev,delegate=True)
    for name,default in [('WaveIndex',0),('RunId',0),('NextEnemyId',0),('PendingSpawns',0),('Phase',0),('BaseCount',5),('CountIncrement',3),('MaxAlive',20),('DeathNotifications',0),('SpawnFailures',0),('SelectedKind',0),('RandomSeed',415),('SpawnOffset',0)]:var(D,name,'int',default)
    for name,value in [('BasicWeight',55),('FastWeight',25),('TankWeight',12),('ShooterWeight',8),('EarlyFastPercent',25)]:var(D,name,'int',value)
    for name,default in [('SpawnInterval',0.75),('BreakSeconds',10),('MinSpawnDistance',1000),('NextSpawnAt',0),('BreakEndsAt',0),('BreakRemaining',0),('HealthStep',0.1),('DamageStep',0.08),('SpeedStep',0.02),('MaxSpeedScale',1.25)]:var(D,name,default=default)
    for name in ['Running','SpawnedThisAttempt','MixedWaves','AutoStart','AnyNavigationFailure']:var(D,name,'bool','true' if name in ['MixedWaves','AutoStart'] else 'false')
    for name in ['Player','LastSpawned']:var(D,name,'object','None',ACT)
    var(D,'ActiveEnemies','object','',ACT,'array');var(D,'CleanupEnemies','object','',ACT,'array')
    var(D,'SpawnPoints','object','',ACT,'array')
    var(D,'RandomStream','struct','(InitialSeed=415,Seed=415)','/Script/CoreUObject.RandomStream')
    signature(D,'StartRun',[param('TargetPlayer','object',ACT)])
    for fn in ['StopRun','ResetRun','StartNextWave','Pulse','TrySpawn','ReconcileEnemies']:signature(D,fn)
    signature(D,'ReportEnemyDeath',[param('Enemy','object',ACT),param('Killer','object',CTRL),param('EnemyRun','int'),param('Number','int'),param('EnemyKind','int')])
    signature(D,'SpawnKind',[param('KindToSpawn','int'),param('Location','struct',VECTOR)], [param('Spawned','object',ACT)])
    signature(D,'OnEnemyDied',[param('RunNumber','int'),param('Number','int'),param('EnemyKind','int'),param('Killer','object',CTRL)],delegate=True)
    for ev in ['OnWaveStarted','OnWaveCleared']:signature(D,ev,[param('WaveNumber','int')],delegate=True)
    var(SP,'Enabled','bool','true');var(SP,'ValidResult','bool','false')
    var(SP,'SpawnLocation','struct','(X=0,Y=0,Z=0)',VECTOR)
    signature(SP,'ValidateSpawn',[param('Player','object',ACT),param('MinDistance')],[param('Valid','bool')])
    for name,default in [('Health',100),('MaxHealth',100),('ShotDamage',25),('NextShotAt',0),('InvulnerableUntil',0)]:var(P,name,default=default)
    for name in ['Dead','GodMode']:var(P,name,'bool','false')
    var(P,'Director','object','None',ACT)
    for fn in ['FireDebugShot','RestartTest','ToggleGate']:signature(P,fn)
    signature(P,'SpawnDebugEnemy',[param('EnemyKind','int')])
    var(GATE,'Closed','bool','true');signature(GATE,'SetClosed',[param('ShouldClose','bool')])
    for name in ['PlayerRef','DirectorRef']:var(HUD,name,'object','None',ACT)
    defaults(E,AutoPossessAI='PlacedInWorldOrSpawned',AIControllerClass=cls(C),bUseControllerRotationYaw='false')
    defaults(E,'CharacterMovement',MaxWalkSpeed=300,bOrientRotationToMovement='true',RotationRate='(Pitch=0,Yaw=500,Roll=0)',bUseRVOAvoidance='true',AvoidanceConsiderationRadius=350)
    defaults(E,'CapsuleComponent',CapsuleRadius=34,CapsuleHalfHeight=88)
    defaults(SERVICE,Interval=0.2,RandomDeviation=0,bCallTickOnSearchStart='true')
    defaults(GM,DefaultPawnClass=cls(P),HUDClass=cls(HUD),PlayerControllerClass=cls('/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController'))
    for name,kind,hp,damage,speed,range_,cooldown in [('Basic',0,100,10,300,160,1),('Fast',1,70,7,450,160,0.8),('Tank',2,300,20,180,180,1.4),('Shooter',3,80,8,280,1400,1.5)]:
        bp=create('Enemies/BP_Enemy'+name,cls(E));defaults(bp,Kind=kind,BaseHealth=hp,BaseDamage=damage,BaseSpeed=speed,AttackRange=range_,AttackCooldown=cooldown)

def not_(g,p):return g.pure(MATH,'Not_PreBool',A=p)
def and_(g,a,b):return g.op('BooleanAND',a,b)
def or_(g,a,b):return g.op('BooleanOR',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def mul(g,a,b):return g.op('Multiply_DoubleDouble',a,b)
def length(g,a):return g.pure(ARRAY,'Array_Length',TargetArray=a)
def getactor(g,bp):return g.do(GAME,'GetActorOfClass',ActorClass=cls(bp))
def timer(g,name,time,loop=False):return g.do(SYS,'K2_SetTimer',Object=g.self,FunctionName=name,Time=time,bLooping=loop)
def clear_timer(g,name):return g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName=name)
def distance(g,a,b):return g.pure(MATH,'Vector_Distance',V1=a,V2=b)
def print_(g,msg):return g.do(SYS,'PrintString',InString=msg,Duration=3,bPrintToLog=True)
def stop_controller(g):
    controller=g.pure(PAWN,'GetController')
    def stop():
        ai=g.cast(controller,AI);g.do(AI,'StopMovement',self=ai);g.do(CTRL,'UnPossess',self=ai);g.do(ACT,'K2_DestroyActor',self=ai)
    g.if_(g.valid(controller),stop)

def enemy_graphs():
    var(E,'DebugState','string','CHASE')
    g=Graph(E,'InitializeEnemy')
    for prop,inp in [('Director','WaveDirector'),('Target','Player'),('EnemyId','Number'),('RunId','RunNumber')]:g.set(prop,g.inp(inp))
    for prop,base,scale in [('Health','BaseHealth','HealthScale'),('Damage','BaseDamage','DamageScale'),('MoveSpeed','BaseSpeed','SpeedScale')]:g.set(prop,mul(g,g.get(base),g.inp(scale)))
    movement=g.get('CharacterMovement',owner=CHAR)
    g.set('MaxWalkSpeed',g.get('MoveSpeed'),movement,MOVE)
    g.set('LastPosition',g.loc());g.set('LastProgressTime',g.now());g.call('RefreshIntent');g.build()

    g=Graph(E)
    g.event('ReceiveBeginPlay');g.set('Health',g.get('BaseHealth'));g.set('Damage',g.get('BaseDamage'));g.set('MoveSpeed',g.get('BaseSpeed'))
    g.set('MaxWalkSpeed',g.get('BaseSpeed'),g.get('CharacterMovement',owner=CHAR),MOVE)
    g.do(PRIM,'SetCollisionResponseToChannel',self=g.get('CapsuleComponent',owner=CHAR),Channel='ECC_Visibility',NewResponse='ECR_Block')
    for kind,name in enumerate(['Basic','Fast','Tank','Shooter']):
        material=BASE+'/Testing/Materials/M_'+name
        if unreal.EditorAssetLibrary.does_asset_exist(material):
            g.if_(eq(g,g.get('Kind'),kind),lambda path=material:g.do(PRIM,'SetMaterial',self=g.get('Proxy'),ElementIndex=0,Material=path+'.'+path.rsplit('/',1)[-1]))
    ev=g.event('ReceiveAnyDamage')
    def hurt():
        g.set('Health',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('Health'),ev.out('Damage')),B=0));g.notify('OnHurtFeedback')
        def die():
            g.set('Dead',True);g.set('CanAttackNow',False);clear_timer(g,'FinishShot');stop_controller(g)
            g.do(ACT,'SetActorEnableCollision',bNewActorEnableCollision=False)
            def report():
                director=g.cast(g.get('Director'),cls(D));g.call('ReportEnemyDeath',director,cls(D),Enemy=g.self,Killer=ev.out('InstigatedBy'),EnemyRun=g.get('RunId'),Number=g.get('EnemyId'),EnemyKind=g.get('Kind'))
            g.if_(g.valid(g.get('Director')),report)
            g.notify('OnDeathFeedback');g.do(ACT,'SetLifeSpan',InLifespan=g.get('CorpseSeconds'))
        g.if_(g.op('LessEqual_DoubleDouble',g.get('Health'),0),die)
    g.if_(and_(g,not_(g,g.get('Dead')),g.op('Greater_DoubleDouble',ev.out('Damage'),0)),hurt)
    g.build()

    g=Graph(E,'StopEnemy');g.set('Stopped',True);g.set('CanAttackNow',False);g.set('WindingUp',False);clear_timer(g,'FinishShot');stop_controller(g);g.build()

    g=Graph(E,'RefreshIntent')
    controller=g.pure(PAWN,'GetController')
    def update():
        ai=g.cast(controller,AI)
        board=g.pure('/Script/AIModule.AIBlueprintHelperLibrary','GetBlackboard',Target=g.self)
        inactive=or_(g,or_(g,g.get('Dead'),g.get('Stopped')),not_(g,g.valid(g.get('Target'))))
        g.do(BB,'SetValueAsBool',self=board,KeyName='Inactive',BoolValue=inactive)
        def active():
            g.do(BB,'SetValueAsObject',self=board,KeyName='TargetActor',ObjectValue=g.get('Target'))
            close=g.op('LessEqual_DoubleDouble',distance(g,g.loc(),g.loc(g.get('Target'))),g.get('AttackRange'))
            los=g.pure(AI,'LineOfSightTo',self=ai,Other=g.get('Target'))
            g.set('CanAttackNow',and_(g,close,los))
            g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=g.get('CanAttackNow'))
            def in_range():
                g.do(AI,'StopMovement',self=ai);g.set('DebugState','ATTACK');g.set('LastProgressTime',g.now())
            def chase():
                g.set('DebugState','CHASE')
                def check_progress():
                    g.set('NextPathCheck',add(g,g.now(),1))
                    moved=g.op('Greater_DoubleDouble',distance(g,g.loc(),g.get('LastPosition')),20)
                    def progress():g.set('LastProgressTime',g.now());g.set('LastPosition',g.loc());g.set('NavigationFailure',False)
                    def blocked():
                        elapsed=g.op('Greater_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastProgressTime')),5)
                        distant=g.op('Greater_DoubleDouble',distance(g,g.loc(),g.loc(g.get('Target'))),350)
                        def repath():
                            g.set('NavigationFailure',True)
                            # Abort the old move so the BT requests a fresh complete path.
                            g.do(AI,'StopMovement',self=ai)
                        g.if_(and_(g,elapsed,distant),repath)
                    g.if_(moved,progress,blocked)
                g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextPathCheck')),check_progress)
            g.if_(g.get('CanAttackNow'),in_range,chase)
            g.if_(g.get('WindingUp'),lambda:g.set('DebugState','AIMING'))
            g.if_(g.get('NavigationFailure'),lambda:g.set('DebugState','STUCK / CHECK NAV'))
            text=g.pure(STR,'BuildString_Double',AppendTo=g.get('DebugState'),Prefix='  HP ',InDouble=g.get('Health'),Suffix='')
            g.do(SYS,'DrawDebugString',TextLocation='(X=0,Y=0,Z=120)',Text=text,TestBaseActor=g.self,TextColor='(R=1,G=1,B=1,A=1)',Duration=0.21)
        g.if_(not_(g,inactive),active,lambda:g.do(BB,'SetValueAsBool',self=board,KeyName='CanAttack',BoolValue=False))
    g.if_(g.valid(controller),update);g.build()

    g=Graph(E,'TryAttack');g.call('RefreshIntent')
    can=and_(g,and_(g,g.get('CanAttackNow'),not_(g,g.get('WindingUp'))),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextAttackAt')))
    def attack():
        g.notify('OnAttackFeedback')
        def shooter():
            g.set('WindingUp',True);g.set('MaxWalkSpeed',100,g.get('CharacterMovement',owner=CHAR),MOVE)
            g.do(SYS,'DrawDebugLine',LineStart=g.loc(),LineEnd=g.loc(g.get('Target')),LineColor='(R=1,G=0.2,B=0.1,A=1)',Duration=g.get('WindupSeconds'),Thickness=3)
            timer(g,'FinishShot',g.get('WindupSeconds'))
        g.if_(eq(g,g.get('Kind'),3),shooter,lambda:g.call('FinishShot'))
    g.if_(can,attack);g.build()

    g=Graph(E,'FinishShot');g.call('RefreshIntent');g.set('WindingUp',False)
    g.set('MaxWalkSpeed',g.get('MoveSpeed'),g.get('CharacterMovement',owner=CHAR),MOVE)
    can=and_(g,g.get('CanAttackNow'),not_(g,or_(g,g.get('Dead'),g.get('Stopped'))))
    def damage():
        def apply():g.do(GAME,'ApplyDamage',DamagedActor=g.get('Target'),BaseDamage=g.get('Damage'),EventInstigator=g.pure(PAWN,'GetController'),DamageCauser=g.self)
        def shot():
            hit=g.do(SYS,'LineTraceSingle',Start=g.loc(),End=g.loc(g.get('Target')),TraceChannel='TraceTypeQuery1',bTraceComplex=False,bIgnoreSelf=True,DrawDebugType='ForDuration',DrawTime=0.1)
            info=g.pure(GAME,'BreakHitResult',Hit=hit.out('OutHit'))
            g.if_(g.pure(MATH,'EqualEqual_ObjectObject',A=info.out('HitActor'),B=g.get('Target')),apply)
        shot()
    g.if_(can,damage);g.set('NextAttackAt',add(g,g.now(),g.get('AttackCooldown')));g.build()

    g=Graph(SERVICE);ev=g.event('ReceiveTickAI',SERVICE_BASE);enemy=g.cast(ev.out('ControlledPawn'),cls(E));g.call('RefreshIntent',enemy,cls(E));g.build()
    g=Graph(ATTACK);ev=g.event('ReceiveExecuteAI',TASK_BASE);enemy=g.cast(ev.out('ControlledPawn'),cls(E));g.call('TryAttack',enemy,cls(E));g.do(TASK_BASE,'FinishExecute',bSuccess=True);g.build()
    # Build an editable Behavior Tree with Blueprint service/task instances.
    run('behavior_tree',BASE+'/AI/BT_Enemy',service=cls(SERVICE),attack=cls(ATTACK))
    g=Graph(C);ev=g.event('ReceivePossess',CTRL);g.do(AI,'RunBehaviorTree',BTAsset=BASE+'/AI/BT_Enemy.BT_Enemy');g.build()

def save_all():
    unreal.EditorAssetLibrary.save_directory(BASE,only_if_is_dirty=False,recursive=True)

if __name__=='__main__':
    setup();save_all();enemy_graphs();save_all()

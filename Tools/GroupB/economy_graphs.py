"""Incremental A+B+C Blueprint connections, loaded by build_combat_ring.py.

Group C owns the wallet/catalogue/transaction. The combat controller adapts
the wave event and terminal input; enemies never write currency directly.
"""
WALLET='/Game/GroupC/Core/BP_PlayerState'
TERMINAL=BASE+'/Testing/BP_ShopTerminal'

def setup_economy():
    defaults(CGM,PlayerStateClass=cls(WALLET))
    for name,asset in [('Wallet',WALLET),('EconomyDirector',D),('ShopTerminal',TERMINAL)]:
        if asset==TERMINAL:run('create',TERMINAL,parent=ACT)
        var(CPC,name,'object','None',cls(asset))
    for name in ['EconomyReady','CanInteractResult']:var(CPC,name,'bool','false')
    for name in ['RewardRunId','TokensEarned']:var(CPC,name,'int',0)
    var(CPC,'RewardedEnemyIds','int','','','array')
    var(CPC,'KillRewards','int','(10,15,30,20)','','array')
    var(CPC,'LastPurchaseMessage','string','Earn tokens, then buy a rifle at the terminal.')
    signature(CPC,'CanUseShop',outputs=[param('CanInteract','bool')])
    signature(CPC,'TryPurchaseRifle')
    component(TERMINAL,'TerminalBody','/Script/Engine.StaticMeshComponent',StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeScale3D='(X=0.6,Y=0.6,Z=1.2)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false')
    component(TERMINAL,'Label','/Script/Engine.TextRenderComponent',Text='E | RIFLE 150 TOKENS',WorldSize=24,HorizontalAlignment='EHTA_Center',RelativeLocation='(X=0,Y=0,Z=100)',RelativeRotation='(Pitch=0,Yaw=-90,Roll=0)')

    g=Graph(TERMINAL);g.event('ReceiveBeginPlay')
    g.do(ACT,'SetActorEnableCollision',bNewActorEnableCollision=False);g.build()

def economy_events(g):
    death=g.node('custom',name='ReceiveEnemyReward',inputs=[param('RunNumber','int'),param('Number','int'),param('EnemyKind','int'),param('Killer','object',CTRL)])
    wave=g.node('custom',name='ReceiveEconomyWave',inputs=[param('WaveNumber','int')])
    init=g.node('custom',name='InitializeEconomy');g.tail=[init.out('then')]
    def initialize():
        ps=g.get('PlayerState',owner=CTRL);d=getactor(g,D);terminal=getactor(g,TERMINAL)
        def bind():
            g.set('Wallet',g.cast(ps,cls(WALLET)))
            g.set('EconomyDirector',g.cast(d,cls(D)))
            g.set('ShopTerminal',g.cast(terminal,cls(TERMINAL)))
            for name,callback in [('OnEnemyDied',death),('OnWaveStarted',wave)]:
                g.exec(g.bind(g.node('add_delegate',name=name,**{'class':cls(D)}),{'self':g.get('EconomyDirector'),'Delegate':callback.out('OutputDelegate')}))
            g.set('EconomyReady',True);clear_timer(g,'InitializeEconomy')
        g.if_(and_(g,g.valid(ps),and_(g,g.valid(d),g.valid(terminal))),bind)
    g.if_(not_(g,g.get('EconomyReady')),initialize)

    g.tail=[wave.out('then')]
    def begin_run():
        g.call('ResetWallet',g.get('Wallet'),cls(WALLET))
        g.do(ARRAY,'Array_Clear',TargetArray=g.get('RewardedEnemyIds'))
        g.set('RewardRunId',g.get('RunId',g.get('EconomyDirector'),cls(D)))
        g.set('TokensEarned',0)
        g.set('LastPurchaseMessage','Earn tokens, then buy a rifle at the terminal.')
    g.if_(eq(g,wave.out('WaveNumber'),1),begin_run)

    g.tail=[death.out('then')]
    def reward():
        pawn=g.pure(CTRL,'K2_GetPawn')
        def alive():
            player=g.cast(pawn,cls(CP))
            matching=g.pure(MATH,'EqualEqual_ObjectObject',A=death.out('Killer'),B=g.self)
            matching=and_(g,matching,eq(g,death.out('RunNumber'),g.get('RewardRunId')))
            matching=and_(g,matching,eq(g,death.out('RunNumber'),g.get('RunId',g.get('EconomyDirector'),cls(D))))
            matching=and_(g,matching,not_(g,g.get('CombatEnded',player,cls(CP))))
            valid_kind=and_(g,g.op('GreaterEqual_IntInt',death.out('EnemyKind'),0),g.op('Less_IntInt',death.out('EnemyKind'),length(g,g.get('KillRewards'))))
            unseen=not_(g,g.pure(ARRAY,'Array_Contains',TargetArray=g.get('RewardedEnemyIds'),ItemToFind=death.out('Number')))
            def award():
                g.do(ARRAY,'Array_AddUnique',TargetArray=g.get('RewardedEnemyIds'),NewItem=death.out('Number'))
                amount=g.pure(ARRAY,'Array_Get',TargetArray=g.get('KillRewards'),Index=death.out('EnemyKind')).out('Item')
                g.call('AddCurrency',g.get('Wallet'),cls(WALLET),Amount=amount)
                g.set('TokensEarned',g.op('Add_IntInt',g.get('TokensEarned'),amount))
            g.if_(and_(g,matching,and_(g,valid_kind,and_(g,unseen,g.op('Greater_IntInt',death.out('Number'),0)))),award)
        g.if_(and_(g,g.valid(pawn),g.get('Running',g.get('EconomyDirector'),cls(D))),alive)
    g.if_(g.get('EconomyReady'),reward)
    interact=g.node('input_action',asset='/Game/GroupC/Input/IA_Interact')
    g.tail=[interact.out('Started')];g.call('TryPurchaseRifle')

def economy_functions():
    g=Graph(CPC,'CanUseShop');g.set('CanInteractResult',False)
    def ready():
        pawn=g.pure(CTRL,'K2_GetPawn')
        def valid():
            p=g.cast(pawn,cls(CP))
            active=and_(g,g.get('Running',g.get('EconomyDirector'),cls(D)),not_(g,g.get('CombatEnded',p,cls(CP))))
            close=g.op('LessEqual_DoubleDouble',distance(g,g.loc(pawn),g.loc(g.get('ShopTerminal'))),300)
            visible=g.pure(CTRL,'LineOfSightTo',Other=g.get('ShopTerminal'),ViewPoint='(X=0,Y=0,Z=0)',bAlternateChecks=False)
            g.set('CanInteractResult',and_(g,active,and_(g,close,visible)))
        g.if_(and_(g,g.valid(pawn),and_(g,g.valid(g.get('ShopTerminal')),g.valid(g.get('EconomyDirector')))),valid)
    g.if_(g.get('EconomyReady'),ready);g.ret(CanInteract=g.get('CanInteractResult'));g.build()

    g=Graph(CPC,'TryPurchaseRifle')
    def buy():
        result=g.call('TryBuyItem',g.get('Wallet'),cls(WALLET),ItemId='Rifle').out('Result')
        # Group C enum: Success, InsufficientFunds, AlreadyOwned, InvalidItem.
        g.if_(g.pure(MATH,'EqualEqual_ByteByte',A=result,B=0),lambda:g.set('LastPurchaseMessage','Purchased rifle. Q switches weapons.'),
              lambda:g.if_(g.pure(MATH,'EqualEqual_ByteByte',A=result,B=1),lambda:g.set('LastPurchaseMessage','Not enough tokens. Rifle costs 150.'),
              lambda:g.if_(g.pure(MATH,'EqualEqual_ByteByte',A=result,B=2),lambda:g.set('LastPurchaseMessage','Rifle already owned. No tokens spent.'),lambda:g.set('LastPurchaseMessage','Purchase failed. No tokens spent.'))))
    g.if_(g.call('CanUseShop').out('CanInteract'),buy,lambda:g.set('LastPurchaseMessage','Move within 3m of the terminal with a clear view.'))
    g.build()

def economy_hud(g,draw,val):
    pc=g.cast(g.pure(GAME,'GetPlayerController',PlayerIndex=0),cls(CPC))
    def show():
        wallet=g.get('Wallet',pc,cls(CPC))
        draw(val('TOKENS  ',g.get('Balance',wallet,cls(WALLET))),315,'(R=1,G=0.85,B=0.3,A=1)',1.3)
        owned=g.pure('/Script/Engine.BlueprintSetLibrary','Set_Contains',TargetSet=g.get('OwnedItemsIds',wallet,cls(WALLET)),ItemToFind=g.pure(SYS,'MakeLiteralName',Value='Rifle'))
        g.if_(owned,lambda:draw('RIFLE OWNED | Q to switch',345),lambda:draw('RIFLE 150 | E at the terminal',345))
        draw(g.get('LastPurchaseMessage',pc,cls(CPC)),375,size=0.95)
        g.if_(g.call('CanUseShop',pc,cls(CPC)).out('CanInteract'),lambda:draw('[ E ] PURCHASE RIFLE',405,'(R=0.3,G=1,B=0.6,A=1)'))
    g.if_(g.get('EconomyReady',pc,cls(CPC)),show)

exec((ROOT/'Tools/GroupB/harden_wallet.py').read_text())

def place_terminal():
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    terminals=[a for a in actors.get_all_level_actors() if a.get_class()==unreal.load_class(None,cls(TERMINAL))]
    if not terminals:
        terminal=actors.spawn_actor_from_class(unreal.load_class(None,cls(TERMINAL)),unreal.Vector(3200,100,100))
        terminal.set_actor_label('Combat_RifleTerminal')
        terminal.tags=[unreal.Name('GroupB.CombatRing.Generated')]
    else:
        assert len(terminals)==1,'Expected exactly one shop terminal'
        terminals[0].set_actor_location(unreal.Vector(3200,100,100),False,False)

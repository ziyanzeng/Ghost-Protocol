"""Graybox-only player, HUD, gate and navigation test map."""

def player_graphs():
    g=Graph(P)
    g.event('ReceiveBeginPlay')
    parent=g.node('parent',**{'class':cls('/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'),'function':'ReceiveBeginPlay'});g.exec(parent)
    g.set('Director',getactor(g,D));g.set('Health',g.get('MaxHealth'))
    g.do(PRIM,'SetCollisionResponseToChannel',self=g.get('CapsuleComponent',owner=CHAR),Channel='ECC_Visibility',NewResponse='ECR_Block')
    g.key('LeftMouseButton');g.call('FireDebugShot')
    g.key('R');g.call('RestartTest')
    g.key('I');g.set('GodMode',not_(g,g.get('GodMode')))
    g.key('G');g.call('ToggleGate')
    g.key('F5');g.do('/Script/FunctionalTesting.FunctionalTestingManager','RunAllFunctionalTests',WorldContextObject=g.self,bNewLog=True,bRunLooped=False)
    for key,kind in [('One',0),('Two',1),('Three',2),('Four',3)]:g.key(key);g.call('SpawnDebugEnemy',EnemyKind=kind)
    ev=g.event('ReceiveAnyDamage')
    can=and_(g,not_(g,or_(g,g.get('Dead'),g.get('GodMode'))),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('InvulnerableUntil')))
    def hurt():
        g.set('Health',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get('Health'),ev.out('Damage')),B=0))
        g.set('InvulnerableUntil',add(g,g.now(),0.2))
        def die():
            g.set('Dead',True);g.do(MOVE,'DisableMovement',self=g.get('CharacterMovement',owner=CHAR))
            g.if_(g.valid(g.get('Director')),lambda:g.call('StopRun',g.cast(g.get('Director'),cls(D)),cls(D)))
        g.if_(g.op('LessEqual_DoubleDouble',g.get('Health'),0),die)
    g.if_(and_(g,can,g.op('Greater_DoubleDouble',ev.out('Damage'),0)),hurt);g.build()

    g=Graph(P,'FireDebugShot')
    def shoot():
        g.set('NextShotAt',add(g,g.now(),0.15))
        camera=g.pure(GAME,'GetPlayerCameraManager',PlayerIndex=0)
        pos=g.pure('/Script/Engine.PlayerCameraManager','GetCameraLocation',self=camera)
        rot=g.pure('/Script/Engine.PlayerCameraManager','GetCameraRotation',self=camera)
        forward=g.pure(MATH,'GetForwardVector',InRot=rot)
        end=g.pure(MATH,'Add_VectorVector',A=pos,B=g.pure(MATH,'Multiply_VectorFloat',A=forward,B=10000))
        hit=g.do(SYS,'LineTraceSingle',Start=pos,End=end,TraceChannel='TraceTypeQuery1',bTraceComplex=False,DrawDebugType='ForDuration',bIgnoreSelf=True,DrawTime=0.15)
        def damage():
            info=g.pure(GAME,'BreakHitResult',Hit=hit.out('OutHit'))
            g.do(GAME,'ApplyDamage',DamagedActor=info.out('HitActor'),BaseDamage=g.get('ShotDamage'),EventInstigator=g.pure(PAWN,'GetController'),DamageCauser=g.self)
        g.if_(hit,damage)
    g.if_(and_(g,not_(g,g.get('Dead')),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextShotAt'))),shoot);g.build()

    g=Graph(P,'RestartTest')
    g.do(GAME,'OpenLevel',LevelName='L_GroupB_AITest',bAbsolute=True);g.build()

    g=Graph(P,'ToggleGate');gates=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(GATE))
    def toggle(actor,index):
        gate=g.cast(actor,cls(GATE));g.call('SetClosed',gate,cls(GATE),ShouldClose=not_(g,g.get('Closed',gate,cls(GATE))))
    g.each(gates.out('OutActors'),toggle);g.build()

    g=Graph(P,'SpawnDebugEnemy')
    def spawn():
        director=g.cast(g.get('Director'),cls(D))
        def active():
            # Debug additions still enter the director registry and obey the cap.
            forward=g.pure(ACT,'GetActorForwardVector')
            point=g.pure(MATH,'Add_VectorVector',A=g.loc(),B=g.pure(MATH,'Multiply_VectorFloat',A=forward,B=1200))
            projection=g.pure(NAV,'K2_ProjectPointToNavigation',Point=point,QueryExtent='(X=250,Y=250,Z=400)')
            def valid():
                pos=g.pure(MATH,'Add_VectorVector',A=projection.out('ProjectedLocation'),B='(X=0,Y=0,Z=96)')
                g.call('SpawnKind',director,cls(D),KindToSpawn=g.inp('EnemyKind'),Location=pos)
            g.if_(projection,valid)
        room=g.op('Less_IntInt',length(g,g.get('ActiveEnemies',director,cls(D))),g.get('MaxAlive',director,cls(D)))
        g.if_(and_(g,g.get('Running',director,cls(D)),room),active)
    g.if_(g.valid(g.get('Director')),spawn);g.build()

def gate_graphs():
    g=Graph(GATE);g.event('ReceiveBeginPlay');g.call('SetClosed',ShouldClose=g.get('Closed'));g.build()
    g=Graph(GATE,'SetClosed');g.set('Closed',g.inp('ShouldClose'))
    door=g.get('Door');modifier=g.get('NavModifier')
    def close():
        g.do(PRIM,'SetCollisionEnabled',self=door,NewType='QueryAndPhysics')
        g.do('/Script/NavigationSystem.NavModifierComponent','SetAreaClass',self=modifier,NewAreaClass='/Script/NavigationSystem.NavArea_Null')
    def open_():
        g.do(PRIM,'SetCollisionEnabled',self=door,NewType='NoCollision')
        g.do('/Script/NavigationSystem.NavModifierComponent','SetAreaClass',self=modifier,NewAreaClass='/Script/NavigationSystem.NavArea_Default')
    g.if_(g.get('Closed'),close,open_)
    g.do(SCENE,'SetVisibility',self=door,bNewVisibility=g.get('Closed'),bPropagateToChildren=True);g.build()

def hud_graph():
    g=Graph(HUD);event=g.event('ReceiveDrawHUD','/Script/Engine.HUD')
    def draw(text,y,color='(R=0.9,G=0.95,B=1,A=1)',size=1.2):
        g.do('/Script/Engine.HUD','DrawText',Text=text,TextColor=color,ScreenX=24,ScreenY=y,Scale=size)
    def intval(label,value,suffix=''):return g.pure(STR,'BuildString_Int',AppendTo='',Prefix=label,InInt=value,Suffix=suffix)
    def floatval(label,value):return g.pure(STR,'BuildString_Double',AppendTo='',Prefix=label,InDouble=value,Suffix='')
    draw('GROUP B | ENEMY / WAVE LAB',22,'(R=0.3,G=0.9,B=1,A=1)',1.5)
    draw('WASD move | Mouse aim | LMB shoot | Space jump',54)
    draw('1 basic  2 fast  3 tank  4 shooter | I invincible | G swap gates | R restart',78)
    draw('F5 death/reset contract test (R resumes a fresh run)',98,size=1.0)
    director=getactor(g,D)
    def waves():
        d=g.cast(director,cls(D))
        draw(intval('WAVE  ',g.get('WaveIndex',d,cls(D))),115)
        draw(intval('ALIVE  ',length(g,g.get('ActiveEnemies',d,cls(D)))),140)
        draw(intval('PENDING  ',g.get('PendingSpawns',d,cls(D))),165)
        draw(intval('DEATH EVENTS  ',g.get('DeathNotifications',d,cls(D))),190)
        draw(floatval('BREAK SECONDS  ',g.get('BreakRemaining',d,cls(D))),215)
        draw(intval('FAILED SPAWN ATTEMPTS  ',g.get('SpawnFailures',d,cls(D))),240)
        g.if_(g.get('AnyNavigationFailure',d,cls(D)),lambda:draw('NAVIGATION FAILURE: inspect stuck enemy / gate routes',295,'(R=1,G=0.2,B=0.1,A=1)'))
    g.if_(g.valid(director),waves)
    player=g.pure(GAME,'GetPlayerPawn',PlayerIndex=0)
    def health():
        p=g.cast(player,cls(P));draw(floatval('HP  ',g.get('Health',p,cls(P))),265)
        g.if_(g.get('GodMode',p,cls(P)),lambda:draw('TEST INVINCIBILITY ON',320,'(R=0.3,G=1,B=0.3,A=1)'))
        g.if_(g.get('Dead',p,cls(P)),lambda:draw('RUN OVER — press R to restart',365,'(R=1,G=0.3,B=0.2,A=1)',1.6))
    g.if_(g.valid(player),health)
    x=g.op('Subtract_DoubleDouble',mul(g,event.out('SizeX'),0.5),2)
    y=g.op('Subtract_DoubleDouble',mul(g,event.out('SizeY'),0.5),2)
    g.do('/Script/Engine.HUD','DrawRect',RectColor='(R=1,G=1,B=1,A=1)',ScreenX=x,ScreenY=y,ScreenW=4,ScreenH=4);g.build()

def make_map():
    assets=unreal.AssetToolsHelpers.get_asset_tools()
    def material(name,rgb):
        path=BASE+'/Testing/Materials/'+name
        m=unreal.load_asset(path)
        if not m:
            m=assets.create_asset(name,BASE+'/Testing/Materials',unreal.Material,unreal.MaterialFactoryNew())
            color=unreal.MaterialEditingLibrary.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-300,0)
            color.set_editor_property('constant',unreal.LinearColor(*rgb,1))
            unreal.MaterialEditingLibrary.connect_material_property(color,'',unreal.MaterialProperty.MP_BASE_COLOR)
            unreal.MaterialEditingLibrary.recompile_material(m)
        return m
    floor_mat=material('M_LabFloor',(0.13,0.17,0.23));wall_mat=material('M_LabWall',(0.3,0.38,0.48))
    colors=[(0.95,0.7,0.15),(0.2,0.9,0.35),(0.55,0.25,0.9),(0.95,0.2,0.15)]
    for name,rgb in zip(['Basic','Fast','Tank','Shooter'],colors):
        m=material('M_'+name,rgb)
        # Inherited component overrides are unnecessary: kind colors are assigned in BeginPlay below.
    subsystem=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    subsystem.new_level(BASE+'/Testing/L_GroupB_AITest')
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cube=unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
    def box(name,xyz,scale,mat=wall_mat):
        a=actors.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(*xyz))
        a.set_actor_label(name);a.static_mesh_component.set_static_mesh(cube);a.set_actor_scale3d(unreal.Vector(*scale));a.static_mesh_component.set_material(0,mat)
        return a
    box('Floor',(0,0,-25),(44,44,0.5),floor_mat)
    for name,xyz,scale in [('North',(0,2150,150),(44,1,3)),('South',(0,-2150,150),(44,1,3)),('East',(2150,0,150),(1,44,3)),('West',(-2150,0,150),(1,44,3)),('CenterWall',(0,0,150),(1,22,3)),('NorthDivider',(0,1850,150),(1,6,3)),('SouthDivider',(0,-1850,150),(1,6,3)),('CoverA',(900,650,90),(4,2,1.8)),('CoverB',(-900,-650,90),(4,2,1.8))]:box(name,xyz,scale)
    start=actors.spawn_actor_from_class(unreal.PlayerStart,unreal.Vector(1100,0,100),unreal.Rotator(pitch=0,yaw=180,roll=0));start.set_actor_label('GroupB_PlayerStart')
    for index,(x,y) in enumerate([(-1650,-1650),(-1650,1650),(1650,-1650),(1650,1650),(-1650,0),(0,-1700),(0,1700),(1650,0)]):
        a=actors.spawn_actor_from_class(unreal.load_class(None,cls(SP)),unreal.Vector(x,y,50));a.set_actor_label(f'Spawn_{index+1:02d}')
    for index,y in enumerate([-1325,1325]):
        a=actors.spawn_actor_from_class(unreal.load_class(None,cls(GATE)),unreal.Vector(0,y,150));a.set_actor_label('Gate_'+('South' if y<0 else 'North'));a.set_editor_property('Closed',index==0)
    d=actors.spawn_actor_from_class(unreal.load_class(None,cls(D)),unreal.Vector(500,0,100));d.set_actor_label('GroupB_WaveDirector')
    light=actors.spawn_actor_from_class(unreal.DirectionalLight,unreal.Vector(0,0,1000),unreal.Rotator(pitch=-55,yaw=-30,roll=0));light.light_component.set_editor_property('intensity',4)
    light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky=actors.spawn_actor_from_class(unreal.SkyLight,unreal.Vector(0,0,500));sky.light_component.set_editor_property('intensity',1)
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property('default_game_mode',unreal.load_class(None,cls(GM)))
    run('nav',width=4300,depth=4300,height=1000,z=200)
    for a in actors.get_all_level_actors():
        if isinstance(a,unreal.RecastNavMesh):a.set_editor_property('runtime_generation',unreal.RuntimeGenerationType.DYNAMIC_MODIFIERS_ONLY)
    run('view',x=3500,y=-4200,z=3300,pitch=-35,yaw=135)
    subsystem.save_current_level()

player_graphs();gate_graphs();hud_graph();make_map();save_all()

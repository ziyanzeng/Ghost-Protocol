"""Build only the A+B integration assets and 100m static combat ring.

Does not rebuild existing enemies, waves, old lab, or Shooter template assets.
Requires the optional GroupBEditor authoring plugin; runtime is Blueprint-only.
"""
import math
import pathlib
import time
import unreal

ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_combat'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
SHOOTER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
SHOOTER_PC='/Game/Variant_Shooter/Blueprints/BP_ShooterPlayerController'
WEAPON='/Game/Variant_Shooter/Blueprints/Pickups/BP_ShooterWeaponBase'
HOLDER='/Game/Variant_Shooter/Blueprints/Pickups/BPI_WeaponHolder'
WEAPONS='/Game/Variant_Shooter/Blueprints/Pickups/Weapons'
CP=BASE+'/Testing/BP_CombatPlayer'
CPC=BASE+'/Testing/BP_CombatController'
CGM=BASE+'/Testing/BP_CombatGameMode'
CHUD=BASE+'/Testing/BP_CombatHUD'
MAP=BASE+'/Testing/L_GroupB_CombatRing'
COMBAT_INPUT=BASE+'/Testing/IMC_CombatWeapons'

def parent(g,owner,fn,**args):
    return g.exec(g.bind(g.node('parent',**{'class':cls(owner),'function':fn}),args))

def setup_combat():
    source='/Game/Variant_Shooter/Input/IMC_Weapons'
    context=unreal.load_asset(COMBAT_INPUT) or unreal.EditorAssetLibrary.duplicate_asset(source,COMBAT_INPUT)
    swap=unreal.load_asset('/Game/Variant_Shooter/Input/Actions/IA_SwapWeapon')
    shift=unreal.Key();shift.set_editor_property('key_name','LeftShift')
    q=unreal.Key();q.set_editor_property('key_name','Q')
    context.unmap_key(swap,shift)
    context.unmap_key(swap,q)
    context.map_key(swap,q)
    assert unreal.EditorAssetLibrary.save_asset(COMBAT_INPUT,only_if_is_dirty=False)
    for asset,base in [(CP,cls(SHOOTER)),(CPC,cls(SHOOTER_PC)),(CGM,'/Script/Engine.GameModeBase'),(CHUD,'/Script/Engine.HUD')]:
        run('create',asset,parent=base)
    for name in ['GodMode','CombatStarted','CombatEnded']:var(CP,name,'bool','false')
    var(CP,'Director','object','None',ACT)
    for fn in ['InitializeCombat','ToggleGodMode','EndCombat']:signature(CP,fn)
    signature(CPC,'RestartCombat')
    signature(CPC,'ConfigureCombatInput')
    defaults(CGM,DefaultPawnClass=cls(CP),PlayerControllerClass=cls(CPC),HUDClass=cls(CHUD))
    setup_economy()

def player():
    g=Graph(CP);g.event('ReceiveBeginPlay');parent(g,SHOOTER,'ReceiveBeginPlay')
    g.do(PRIM,'SetCollisionResponseToChannel',self=g.get('CapsuleComponent',owner=CHAR),Channel='ECC_Visibility',NewResponse='ECR_Block')
    timer(g,'InitializeCombat',0.1,True)
    # Filter test invulnerability before invoking the original damage handler.
    damage=g.event('ReceiveAnyDamage')
    def hurt():
        parent(g,SHOOTER,'ReceiveAnyDamage',Damage=damage.out('Damage'),DamageType=damage.out('DamageType'),InstigatedBy=damage.out('InstigatedBy'),DamageCauser=damage.out('DamageCauser'))
    g.if_(not_(g,g.get('GodMode')),hurt)
    g.event('Die',cls(SHOOTER));g.call('EndCombat');parent(g,SHOOTER,'Die')
    g.build()

    g=Graph(CP,'InitializeCombat')
    def ready():
        clear_timer(g,'InitializeCombat');g.set('CombatStarted',True)
        g.set('Director',getactor(g,D))
        # Rifle is acquired through Group C's purchase transaction.
        for kind in ['Pistol']:
            g.do(cls(HOLDER),'Add Weapon Class',self=g.self,**{'Weapon Class':cls(WEAPONS+'/BP_ShooterWeapon_'+kind)})
        g.if_(g.valid(g.get('Director')),lambda:g.call('StartRun',g.cast(g.get('Director'),cls(D)),cls(D),TargetPlayer=g.self))
    def controlled():
        pc=g.cast(g.pure(PAWN,'GetController'),cls(CPC))
        g.if_(g.get('EconomyReady',pc,cls(CPC)),ready)
    g.if_(and_(g,not_(g,g.get('CombatStarted')),g.valid(g.pure(PAWN,'GetController'))),controlled);g.build()

    g=Graph(CP,'ToggleGodMode')
    g.if_(not_(g,g.get('CombatEnded')),lambda:g.set('GodMode',not_(g,g.get('GodMode'))));g.build()
    g=Graph(CP,'EndCombat')
    def end():
        g.set('CombatEnded',True);clear_timer(g,'InitializeCombat')
        weapon=g.get('Current Weapon',owner=cls(SHOOTER))
        g.if_(g.valid(weapon),lambda:g.call('Stop Firing',weapon,cls(WEAPON)))
        g.if_(g.valid(g.get('Director')),lambda:g.call('StopRun',g.cast(g.get('Director'),cls(D)),cls(D)))
    g.if_(not_(g,g.get('CombatEnded')),end);g.build()

def controller():
    g=Graph(CPC)
    g.event('ReceiveBeginPlay');parent(g,SHOOTER_PC,'ReceiveBeginPlay')
    # Parent BeginPlay contains DelayUntilNextTick before adding its context.
    # Replace it after that latent initialization, not immediately after parent call.
    timer(g,'ConfigureCombatInput',0.2)
    timer(g,'InitializeEconomy',0.1,True)
    # Deliberately replace only OnPossess; parent BeginPlay retains mappings/UI.
    ev=g.event('ReceivePossess',CTRL)
    possessed=g.cast(ev.out('PossessedPawn'),cls(CP))
    g.do(cls('/Game/Variant_Shooter/Blueprints/BPI_Teammate'),'Set Team',self=possessed,**{'Team Byte':0})
    g.key('Enter');g.call('RestartCombat')
    g.key('I')
    pawn=g.pure(CTRL,'K2_GetPawn')
    g.if_(g.valid(pawn),lambda:g.call('ToggleGodMode',g.cast(pawn,cls(CP)),cls(CP)))
    economy_events(g)
    g.build()
    g=Graph(CPC,'ConfigureCombatInput')
    sub=g.pure('/Script/Engine.SubsystemBlueprintLibrary','GetLocalPlayerSubSystemFromPlayerController',PlayerController=g.self,Class='/Script/EnhancedInput.EnhancedInputLocalPlayerSubsystem')
    sub=g.cast(sub,'/Script/EnhancedInput.EnhancedInputLocalPlayerSubsystem')
    api='/Script/EnhancedInput.EnhancedInputSubsystemInterface'
    g.do(api,'RemoveMappingContext',self=sub,MappingContext='/Game/Variant_Shooter/Input/IMC_Weapons')
    g.do(api,'AddMappingContext',self=sub,MappingContext=COMBAT_INPUT,Priority=0)
    g.do(api,'AddMappingContext',self=sub,MappingContext='/Game/GroupC/Input/IMC_ShopTerminal',Priority=0)
    g.build()
    g=Graph(CPC,'RestartCombat');director=getactor(g,D)
    g.if_(g.valid(g.get('Wallet')),lambda:g.call('ResetWallet',g.get('Wallet'),cls(WALLET)))
    g.set('EconomyReady',False)
    g.if_(g.valid(director),lambda:g.call('ResetRun',g.cast(director,cls(D)),cls(D)))
    g.do(GAME,'OpenLevel',LevelName='L_GroupB_CombatRing',bAbsolute=True);g.build()
    economy_functions()

def hud():
    g=Graph(CHUD);ev=g.event('ReceiveDrawHUD','/Script/Engine.HUD')
    def draw(text,y,color='(R=0.85,G=0.92,B=1,A=1)',size=1.1):
        x=g.op('Subtract_DoubleDouble',ev.out('SizeX'),520)
        g.do('/Script/Engine.HUD','DrawText',Text=text,TextColor=color,ScreenX=x,ScreenY=y,Scale=size)
    def val(prefix,value):return g.pure(STR,'BuildString_Int',AppendTo='',Prefix=prefix,InInt=value,Suffix='')
    draw('COMBAT RING | 100m',22,size=1.4)
    draw('WASD move | LMB fire | Space jump | Shift dash',52)
    draw('Q swap weapon | I test invincibility | Enter restart',76,size=1)
    director=getactor(g,D)
    def stats():
        d=g.cast(director,cls(D))
        draw(val('WAVE  ',g.get('WaveIndex',d,cls(D))),110)
        draw(val('ALIVE  ',length(g,g.get('ActiveEnemies',d,cls(D)))),135)
        draw(val('PENDING  ',g.get('PendingSpawns',d,cls(D))),160)
        draw(g.pure(STR,'BuildString_Double',AppendTo='',Prefix='BREAK  ',InDouble=g.get('BreakRemaining',d,cls(D)),Suffix=' s'),185)
        g.if_(g.get('AnyNavigationFailure',d,cls(D)),lambda:draw('NAVIGATION FAILURE: inspect enemy route',235,'(R=1,G=0.2,B=0.1,A=1)'))
        g.if_(not_(g,g.get('Running',d,cls(D))),lambda:draw('RUN OVER — Enter to restart',275,'(R=1,G=0.35,B=0.15,A=1)',1.5))
    g.if_(g.valid(director),stats)
    pawn=g.pure(GAME,'GetPlayerPawn',PlayerIndex=0)
    def flags():
        p=g.cast(pawn,cls(CP))
        g.if_(g.get('GodMode',p,cls(CP)),lambda:draw('TEST INVINCIBILITY ON',210,'(R=0.2,G=1,B=0.3,A=1)'))
    g.if_(g.valid(pawn),flags)
    economy_hud(g,draw,val)
    g.build()

def make_ring():
    level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    generated_tag='GroupB.CombatRing.Generated'
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        assert level.load_level(MAP)
        # Rebuild only explicitly tagged generator-owned actors, never all actors
        # of a class. Untagged hand-placed actors remain untouched.
        for a in actors.get_all_level_actors():
            if generated_tag in [str(t) for t in a.tags] and not isinstance(a,unreal.RecastNavMesh):
                actors.destroy_actor(a)
    else:
        assert level.new_level(MAP)
    existing_names={a.get_name() for a in actors.get_all_level_actors()}
    cube=unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
    cylinder=unreal.load_asset('/Engine/BasicShapes/Cylinder.Cylinder')
    floor_mat=unreal.load_asset(BASE+'/Testing/Materials/M_LabFloor')
    wall_mat=unreal.load_asset(BASE+'/Testing/Materials/M_LabWall')
    def shape(name,mesh,xyz,scale,mat,yaw=0):
        a=actors.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(*xyz),unreal.Rotator(pitch=0,yaw=yaw,roll=0))
        a.set_actor_label(name);a.static_mesh_component.set_static_mesh(mesh)
        a.static_mesh_component.set_collision_profile_name('BlockAll')
        a.set_actor_scale3d(unreal.Vector(*scale));a.static_mesh_component.set_material(0,mat)
        return a
    # Radius 50m floor; 10m central radius. Walls sit outside the usable ring.
    # Extend the floor beneath the perimeter wall to cover the mesh's polygonal edge.
    shape('Ring_Floor_100m',cylinder,(0,0,-25),(104,104,0.5),floor_mat)
    shape('Ring_Center_20m',cylinder,(0,0,250),(20,20,5),wall_mat)
    for i in range(64):
        angle=math.tau*i/64;r=5040
        shape(f'Ring_Wall_{i:02d}',cube,(r*math.cos(angle),r*math.sin(angle),250),
              (2*r*math.tan(math.pi/64)/100+0.12,0.8,5),wall_mat,math.degrees(angle)+90)
    # Four two-piece clusters. Both radial sides retain broad bypass routes.
    for i in range(4):
        angle=math.pi/4+i*math.pi/2
        for j,offset in enumerate([-500,500]):
            r=3000;x=r*math.cos(angle)-offset*math.sin(angle);y=r*math.sin(angle)+offset*math.cos(angle)
            shape(f'Cover_{i}_{j}',cube,(x,y,150),(5,2,3),wall_mat,math.degrees(angle)+90)
    start=actors.spawn_actor_from_class(unreal.PlayerStart,unreal.Vector(3000,0,100),unreal.Rotator(pitch=0,yaw=90,roll=0))
    start.set_actor_label('Combat_PlayerStart')
    for i in range(16):
        angle=math.tau*(i+0.5)/16
        a=actors.spawn_actor_from_class(unreal.load_class(None,cls(SP)),unreal.Vector(4400*math.cos(angle),4400*math.sin(angle),50))
        a.set_actor_label(f'Combat_Spawn_{i+1:02d}')
    d=actors.spawn_actor_from_class(unreal.load_class(None,cls(D)),unreal.Vector(3000,400,100))
    d.set_actor_label('Combat_WaveDirector');d.set_editor_property('AutoStart',False)
    place_terminal()
    light=actors.spawn_actor_from_class(unreal.DirectionalLight,unreal.Vector(0,0,1500),unreal.Rotator(pitch=-55,yaw=-30,roll=0))
    light.light_component.set_editor_property('intensity',4);light.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky=actors.spawn_actor_from_class(unreal.SkyLight,unreal.Vector(0,0,1000))
    sky.light_component.set_editor_property('intensity',1);sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere,unreal.Vector(0,0,0))
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property('default_game_mode',unreal.load_class(None,cls(CGM)))
    run('nav',width=10400,depth=10400,height=1200,z=250)
    for a in actors.get_all_level_actors():
        if a.get_name() not in existing_names and not isinstance(a,unreal.RecastNavMesh):
            a.tags=list(a.tags)+[unreal.Name(generated_tag)]
    run('view',x=9000,y=-11000,z=11500,pitch=-42,yaw=130)
    assert level.save_current_level()
    # Recast builds tiles asynchronously. Save again only after the bake is
    # finished; otherwise PIE can work while a cold load has no saved nav data.
    ready=ROOT/'Saved/GroupB/combat-nav-ready.json';ready.unlink(missing_ok=True)
    started=time.monotonic()
    bake={'requested':False}
    def save_baked_navigation(dt):
        if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):
            if time.monotonic()-started>90:
                unreal.unregister_slate_post_tick_callback(NAV_SAVE_HANDLE)
                ready.write_text('{"saved":false,"error":"navigation build timed out"}')
            return
        if not bake['requested']:
            # load_level keeps an AsyncLoadLock until the following editor ticks.
            # A Build issued in the generator's frame can therefore be ignored.
            unreal.SystemLibrary.execute_console_command(world,'RebuildNavigation')
            bake['requested']=True
            return
        unreal.unregister_slate_post_tick_callback(NAV_SAVE_HANDLE)
        navs=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.RecastNavMesh)
        d.set_editor_property('StandardNav',next(n for n in navs if abs(n.get_editor_property('agent_radius')-34)<.1))
        d.set_editor_property('TankNav',next(n for n in navs if abs(n.get_editor_property('agent_radius')-68)<.1))
        d.set_editor_property('UseVariantSizes',True)
        success=level.save_current_level()
        ready.write_text(json.dumps({'saved':success,'seconds':time.monotonic()-started}))
    global NAV_SAVE_HANDLE
    NAV_SAVE_HANDLE=unreal.register_slate_post_tick_callback(save_baked_navigation)

exec((ROOT/'Tools/GroupB/economy_graphs.py').read_text())
if not globals().get('COMBAT_DEFINITIONS_ONLY',False):
    for folder in ['Content/GroupB/Testing','Content/GroupC']:
        for path in (ROOT/folder).rglob('*'):
            if path.suffix in ['.uasset','.umap']:path.chmod(path.stat().st_mode|0o200)
    setup_combat();player();controller();hud();harden_wallet()
    for asset in [CP,CPC,CGM,CHUD,WALLET,TERMINAL]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)
    REVISION_STAGE='all'
    exec((ROOT/'Tools/GroupB/build_combat_revision.py').read_text())
    make_ring()
    unreal.log('GROUPB_COMBAT_RING_BUILT')

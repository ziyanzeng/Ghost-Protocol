"""Incremental four-role observation mode on Group C's map and HUD.
No ordinary wave defaults or team startup map are changed.
"""
import pathlib,unreal,math,time,json
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_tactical_demo'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
exec((ROOT/'Tools/GroupB/revise_tactics.py').read_text())
OBS=BASE+'/Testing/BP_ObservationSpawn'
TACTICAL_MAP='/Game/GroupC/Testing/L_ShopTest'
GHUD='/Game/GroupC/UI/WBP_GameplayHUD'
WALLET='/Game/GroupC/Blueprints/BP_PlayerState_Economy'
# Resolve the actual shared wallet asset, not a second demo wallet.
exec((ROOT/'Tools/GroupB/economy_graphs.py').read_text())

def observation_graphs():
    run('create',OBS,parent=cls(SP));var(OBS,'EnemyKind','int',0)
    var(D,'ObservationReady','bool','false');var(D,'ObservationPoints','object','',ACT,'array')
    for fn in ['ObservationSpawn','ObservationPulse']:signature(D,fn)
    signature(D,'ObservationStartRun',[param('TargetPlayer','object',ACT)])
    signature(GHUD,'RefreshObservation')
    g=Graph(D,'ObservationStartRun');g.call('ResetRun');g.set('Player',g.inp('TargetPlayer'));g.set('ObservationReady',False)
    def start():
        g.set('RunId',g.op('Add_IntInt',g.get('RunId'),1));g.set('RandomStream',g.pure(MATH,'MakeRandomStream',InitialSeed=g.get('RandomSeed')))
        g.set('Running',True);g.set('WaveIndex',1);g.set('Phase',3);g.set('PendingSpawns',4);g.set('NextSpawnAt',g.now());g.set('FailureReason','')
        g.notify('OnWaveStarted',WaveNumber=g.get('WaveIndex'))
        player=g.cast(g.get('Player'),cls(CP));g.set('GodMode',True,player,cls(CP))
        pc=g.cast(g.pure(PAWN,'GetController',self=player),cls(CPC));wallet=g.get('Wallet',pc,cls(CPC))
        g.if_(g.valid(wallet),lambda:g.call('AddCurrency',wallet,cls(WALLET),Amount=150))
        timer(g,'Pulse',.1,True)
    g.if_(g.valid(g.get('Player')),start);g.build()
    g=Graph(D,'ObservationSpawn');g.set('NextSpawnAt',add(g,g.now(),.5));g.set('BatchFailed',False)
    g.set('ObservationPoints',g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(OBS)).out('OutActors'))
    g.do(ARRAY,'Array_Clear',TargetArray=g.get('ReservedPositions'));g.do(ARRAY,'Array_Clear',TargetArray=g.get('WaveKinds'))
    def prepare(a,i):
        sp=g.cast(a,cls(OBS));kind=g.get('EnemyKind',sp,cls(OBS));g.set('SpawnRadius',34);g.set('SpawnHalfHeight',88);g.set('SelectedNav',g.get('StandardNav'))
        for k,r,h in [(1,22.7,58.7),(2,68,176),(3,27.2,88)]:g.if_(eq(g,kind,k),lambda r=r,h=h:(g.set('SpawnRadius',r),g.set('SpawnHalfHeight',h)))
        g.if_(eq(g,kind,2),lambda:g.set('SelectedNav',g.get('TankNav')))
        v=g.call('ValidateCandidate',sp,cls(SP),Player=g.get('Player'),MinDistance=1000,Candidate=g.loc(sp),Radius=g.get('SpawnRadius'),HalfHeight=g.get('SpawnHalfHeight'),NavData=g.get('SelectedNav'))
        def valid():
            g.if_(g.pure(ARRAY,'Array_Contains',TargetArray=g.get('WaveKinds'),ItemToFind=kind),lambda:g.set('BatchFailed',True))
            g.do(ARRAY,'Array_Add',TargetArray=g.get('ReservedPositions'),NewItem=v.out('Projected'));g.do(ARRAY,'Array_Add',TargetArray=g.get('WaveKinds'),NewItem=kind)
        g.if_(v.out('Valid'),valid,lambda:(g.set('BatchFailed',True),g.set('FailureReason',g.get('InvalidReason',sp,cls(SP)))))
    g.each(g.get('ObservationPoints'),prepare)
    g.if_(not_(g,eq(g,length(g,g.get('WaveKinds')),4)),lambda:g.set('BatchFailed',True))
    def commit():
        g.set('BatchInProgress',True)
        def one(kind,i):
            pos=g.pure(ARRAY,'Array_Get',TargetArray=g.get('ReservedPositions'),Index=i).out('Item')
            actor=g.call('SpawnKind',KindToSpawn=kind,Location=pos).out('Spawned')
            g.if_(g.valid(actor),lambda:g.call('TacticalInitialize',g.cast(actor,cls(E)),cls(E)),lambda:g.set('BatchFailed',True))
        g.each(g.get('WaveKinds'),one)
        def rollback():
            g.each(g.get('ActiveEnemies'),lambda a,i:g.if_(g.valid(a),lambda:g.do(ACT,'K2_DestroyActor',self=a)));g.do(ARRAY,'Array_Clear',TargetArray=g.get('ActiveEnemies'))
            g.set('FailureReason','Observation batch rolled back: spawn failed')
        def activate():
            g.set('PendingSpawns',0);g.set('Phase',1);g.set('ObservationReady',True);g.set('FailureReason','')
            g.each(g.get('ActiveEnemies'),lambda a,i:g.call('ActivateEnemy',g.cast(a,cls(E)),cls(E)))
        g.if_(g.get('BatchFailed'),rollback,activate);g.set('BatchInProgress',False)
    g.if_(not_(g,g.get('BatchFailed')),commit);g.build()
    g=Graph(D,'ObservationPulse')
    def pulse():
        def spawn():g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextSpawnAt')),lambda:g.call('ObservationSpawn'))
        g.if_(not_(g,g.get('ObservationReady')),spawn,lambda:g.call('ReconcileEnemies'))
    g.if_(g.get('Running'),pulse);g.build()
    g=Graph(GHUD,'RefreshObservation');d=g.get('Director')
    def refresh_hud():
        def text(name,s):g.do('/Script/UMG.TextBlock','SetText',self=g.get(name),InText=s)
        text('WaveText','TACTICAL LAB | 4 ROLES')
        text('BreakText','No waves / respawns. Enter resets the four enemies.')
        text('PromptText','E shop | 150 demo tokens | I invincibility | Esc settings')
        g.if_(and_(g,g.get('ObservationReady',d,cls(D)),eq(g,length(g,g.get('ActiveEnemies',d,cls(D))),0)),lambda:text('RunOverText','All four cleared. Enter to observe again.'))
    g.if_(g.valid(d),lambda:g.if_(g.get('ObservationMode',d,cls(D)),refresh_hud));g.build()
    graph=next(x for x in run('inspect',GHUD)['graphs'] if x['name']=='RefreshStatus')
    if not any(n.get('function')=='RefreshObservation' for n in graph['nodes']):
        g=Graph(GHUD,'RefreshStatus');g.tail=[]
        for n in graph['nodes']:
            if any(p['name']=='then' and p.get('direction')=='out' for p in n['pins']) and not any(e['pin']=='then' and e['direction']=='out' for e in n['edges']):g.tail.append(Pin(n['id'],'then'))
        assert g.tail,'Expected existing HUD function terminal execution pins'
        g.call('RefreshObservation');g.build(clear=False)
    for asset in [D,OBS,GHUD]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

def observation_map():
    level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mapfile=ROOT/'Content/GroupC/Testing/L_ShopTest.umap';mapfile.chmod(mapfile.stat().st_mode|0o200)
    assert level.load_level(TACTICAL_MAP);tag='GroupB.TacticalDemo.Generated'
    for a in actors.get_all_level_actors():
        if tag in [str(t) for t in a.tags]:actors.destroy_actor(a)
    def spawn(type_,name,xyz,rot=None):
        a=actors.spawn_actor_from_class(type_,unreal.Vector(*xyz),rot or unreal.Rotator());a.set_actor_label(name);a.tags=[unreal.Name(tag)];return a
    cube=unreal.load_asset('/Engine/BasicShapes/Cube');mat=unreal.load_asset(BASE+'/Testing/Materials/M_LabWall')
    def box(name,xyz,size,rot=None):
        a=spawn(unreal.StaticMeshActor,name,xyz,rot);a.static_mesh_component.set_static_mesh(cube);a.static_mesh_component.set_material(0,mat);a.static_mesh_component.set_collision_profile_name('BlockAll');a.set_actor_scale3d(unreal.Vector(*(s/100 for s in size)));return a
    # Preserve Matthew's map and HUD. Add a reachable high point inside its east side.
    box('Tactical_SniperPlatform',(3100,2900,300),(1200,1000,600))
    # 18-degree ramp: top aligns with platform south edge; wide enough for both nav agents.
    box('Tactical_HighPointRamp',(3100,1460,290),(600,1980,55),unreal.Rotator(pitch=0,yaw=0,roll=-18))
    # Ramp rolls around X, therefore negative roll raises +Y in Unreal.
    box('Tactical_HighParapet',(3420,3050,720),(160,500,240))
    for i,(x,y,sx,sy) in enumerate([(1850,700,400,160),(4100,900,160,450),(1600,-650,400,160),(4000,-700,160,400)]):
        box('Tactical_Cover_'+str(i),(x,y,150),(sx,sy,300))
        for j,(dx,dy) in enumerate([(sx/2+130,0),(-sx/2-130,0),(0,sy/2+130),(0,-sy/2-130)]):
            spawn(unreal.load_class(None,cls(COVER)),f'Tactical_CoverPoint_{i}_{j}',(x+dx,y+dy,15))
    # Include teammate-authored cover in selection without changing its geometry.
    for a in list(actors.get_all_level_actors()):
        if a.get_actor_label().startswith('Cover_'):
            loc=a.get_actor_location();right=a.get_actor_right_vector()
            for side in [-1,1]:
                pos=loc+right*(side*235);spawn(unreal.load_class(None,cls(COVER)),a.get_actor_label()+'_TacticalPoint_'+str(side),(pos.x,pos.y,15))
    for i,xyz in enumerate([(3610,3050,615),(3230,3050,615),(3100,2700,615)]):
        a=spawn(unreal.load_class(None,cls(COVER)),f'Tactical_HighCover_{i}',xyz);a.set_editor_property('HighPoint',True)
    for kind,xyz in enumerate([(1600,1300,20),(4200,1500,20),(2600,1500,20),(2900,2520,615)]):
        a=spawn(unreal.load_class(None,cls(OBS)),f'Tactical_Spawn_{kind}',xyz);a.set_editor_property('EnemyKind',kind)
    directors=[a for a in actors.get_all_level_actors() if a.get_class()==unreal.load_class(None,cls(D))];assert len(directors)==1
    d=directors[0];d.set_editor_property('ObservationMode',True);d.set_editor_property('AutoStart',False)
    assert level.save_current_level()
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world();started=time.monotonic();state={'requested':False}
    ready=ROOT/'Saved/GroupB/tactical-nav.json';ready.unlink(missing_ok=True)
    def bake(dt):
        if time.monotonic()-started<1:return
        if not state['requested']:unreal.SystemLibrary.execute_console_command(world,'RebuildNavigation');state['requested']=True;return
        if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(world):return
        navs=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.RecastNavMesh)
        d.set_editor_property('StandardNav',next(n for n in navs if abs(n.get_editor_property('agent_radius')-34)<.1));d.set_editor_property('TankNav',next(n for n in navs if abs(n.get_editor_property('agent_radius')-68)<.1));d.set_editor_property('UseVariantSizes',True)
        ready.write_text(json.dumps({'saved':level.save_current_level(),'seconds':time.monotonic()-started}));unreal.unregister_slate_post_tick_callback(TACTICAL_NAV_HANDLE)
    global TACTICAL_NAV_HANDLE
    TACTICAL_NAV_HANDLE=unreal.register_slate_post_tick_callback(bake)

if not globals().get('TACTICAL_DEFINITIONS_ONLY',False):
    for folder in ['Content/GroupB/Enemies','Content/GroupB/AI','Content/GroupB/Waves','Content/GroupB/Testing','Content/GroupC/UI']:
        for p in (ROOT/folder).glob('*.uasset'):p.chmod(p.stat().st_mode|0o200)
    observation_graphs();observation_map()

"""Three query-only hit zones, size-aware capsules and navigation profiles."""
HIT_INTERFACE=BASE+'/Enemies/BPI_HitZones'
PROJECTILE='/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase'

def hitzone_revision():
    run('create',HIT_INTERFACE,parent='/Script/CoreUObject.Interface')
    signature(HIT_INTERFACE,'GetHitMultiplier',[param('HitComponent','object',PRIM)],[param('Multiplier')])
    run('implement_interface',E,interface=cls(HIT_INTERFACE))
    for n,v in [('HeadMultiplier',2),('TorsoMultiplier',1),('LegMultiplier',.6),('VisualWidthScale',1),('VisualHeightScale',1),('CorpseDrop',62)]:var(E,n,default=v)
    for fn in ['ConfigureHitZones']:signature(E,fn)
    assets=unreal.AssetToolsHelpers.get_asset_tools()
    for name,rgb in [('M_HitHead',(1,.7,.05)),('M_HitLegs',(.09,.11,.14))]:
        path=BASE+'/Testing/Materials/'+name
        if not unreal.load_asset(path):
            m=assets.create_asset(name,BASE+'/Testing/Materials',unreal.Material,unreal.MaterialFactoryNew())
            c=unreal.MaterialEditingLibrary.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-300,0);c.set_editor_property('constant',unreal.LinearColor(*rgb,1))
            unreal.MaterialEditingLibrary.connect_material_property(c,'',unreal.MaterialProperty.MP_BASE_COLOR);unreal.MaterialEditingLibrary.recompile_material(m);assert unreal.EditorAssetLibrary.save_asset(path)
    for name,z,extent,scale in [('Head',65,(18,16.5,19),(.36,.33,.38)),('Torso',14,(22,18,32),(.44,.36,.64)),('Legs',-51,(20,17,33),(.40,.34,.66))]:
        component(E,name+'Visual','/Script/Engine.StaticMeshComponent',parent='Proxy',StaticMesh='/Engine/BasicShapes/Cube.Cube',RelativeLocation=f'(X=0,Y=0,Z={z})',RelativeScale3D=f'(X={scale[0]},Y={scale[1]},Z={scale[2]})',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false')
        component(E,name+'Hit','/Script/Engine.BoxComponent',parent='Proxy',RelativeLocation=f'(X=0,Y=0,Z={z})',BoxExtent=f'(X={extent[0]},Y={extent[1]},Z={extent[2]})',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=QueryOnly)',bCanEverAffectNavigation='false')
    defaults(E,'Proxy',RelativeScale3D='(X=1,Y=1,Z=1)',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false')
    g=Graph(E,'GetHitMultiplier')
    result=g.pure(MATH,'SelectFloat',A=g.get('HeadMultiplier'),B=g.pure(MATH,'SelectFloat',A=g.get('LegMultiplier'),B=g.get('TorsoMultiplier'),bPickA=g.op('EqualEqual_ObjectObject',g.inp('HitComponent'),g.get('LegsHit'))),bPickA=g.op('EqualEqual_ObjectObject',g.inp('HitComponent'),g.get('HeadHit')))
    g.ret(Multiplier=result);g.build()
    g=Graph(E,'ConfigureHitZones')
    capsule=g.get('CapsuleComponent',owner=CHAR)
    for channel in ['ECC_Visibility','ECC_GameTraceChannel1']:g.do(PRIM,'SetCollisionResponseToChannel',self=capsule,Channel=channel,NewResponse='ECR_Ignore')
    g.do('/Script/Engine.StaticMeshComponent','SetStaticMesh',self=g.get('Proxy'),NewMesh='None')
    g.do(PRIM,'SetCollisionEnabled',self=g.get('Proxy'),NewType='NoCollision')
    g.do(SCENE,'SetRelativeScale3D',self=g.get('Proxy'),NewScale3D=g.pure(MATH,'MakeVector',X=g.get('VisualWidthScale'),Y=g.get('VisualWidthScale'),Z=g.get('VisualHeightScale')))
    for name in ['Head','Torso','Legs']:
        hit=g.get(name+'Hit');g.do(PRIM,'SetCollisionEnabled',self=hit,NewType='QueryOnly');g.do(PRIM,'SetCollisionResponseToAllChannels',self=hit,NewResponse='ECR_Ignore')
        for channel in ['ECC_Visibility','ECC_GameTraceChannel1']:g.do(PRIM,'SetCollisionResponseToChannel',self=hit,Channel=channel,NewResponse='ECR_Block')
    for part,material in [('Head','M_HitHead'),('Legs','M_HitLegs')]:g.do(PRIM,'SetMaterial',self=g.get(part+'Visual'),ElementIndex=0,Material=BASE+'/Testing/Materials/'+material)
    for k,name in enumerate(['Basic','Fast','Tank','Shooter']):g.if_(eq(g,g.get('Kind'),k),lambda name=name:g.do(PRIM,'SetMaterial',self=g.get('TorsoVisual'),ElementIndex=0,Material=BASE+'/Testing/Materials/M_'+name))
    g.build()
    # Append setup to the existing BeginPlay branch without touching damage/tick events.
    g=Graph(E,'UpdateCorpse')
    a=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('DeathStartedAt')),0.15),Min=0,Max=1)
    g.do(SCENE,'K2_SetRelativeRotation',self=g.get('Proxy'),NewRotation=g.pure(MATH,'MakeRotator',Roll=mul(g,a,90)),bSweep=False,bTeleport=True)
    g.do(SCENE,'K2_SetRelativeLocation',self=g.get('Proxy'),NewLocation=g.pure(MATH,'MakeVector',Z=mul(g,a,g.op('Subtract_DoubleDouble',0,g.get('CorpseDrop')))),bSweep=False,bTeleport=True);g.build()
    for name,r,h,sx,sz in [('Basic',34,88,1,1),('Fast',22.7,58.7,2/3,2/3),('Tank',68,176,2,2),('Shooter',27.2,88,.8,1)]:
        bp=BASE+'/Enemies/BP_Enemy'+name
        defaults(bp,VisualWidthScale=sx,VisualHeightScale=sz,CorpseDrop=h-22*sx-4)
        defaults(bp,'CapsuleComponent',CapsuleRadius=r,CapsuleHalfHeight=h)
        defaults(bp,'CharacterMovement',NavAgentProps=f'(AgentRadius={68 if name=="Tank" else 34},AgentHeight={352 if name=="Tank" else 176})',NavMovementProperties='(bUpdateNavAgentWithOwnersCollision=false)',AvoidanceConsiderationRadius=500 if name=='Tank' else 350)
        assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)
    defaults(D,UseVariantSizes=True)
    # Point-hit path retains the projectile's original DoOnce, impulse, owner and explosion guards.
    signature(PROJECTILE,'ApplyLocalizedHit',[param('Victim','object',ACT),param('HitComponent','object',PRIM),param('Impact','struct',VECTOR),param('Direction','struct',VECTOR)])
    var(PROJECTILE,'ResolvedMultiplier',default=1)
    var(PROJECTILE,'DebugCombatTrace','bool','false');var(PROJECTILE,'LastImpactPoint','struct','(X=0,Y=0,Z=0)',VECTOR)
    g=Graph(PROJECTILE,'ApplyLocalizedHit');g.set('ResolvedMultiplier',1);g.set('LastImpactPoint',g.inp('Impact'))
    text=g.pure(STR,'BuildString_Vector',AppendTo='',Prefix='Projectile actual impact=',InVector=g.get('LastImpactPoint'),Suffix='')
    g.if_(g.get('DebugCombatTrace'),lambda:g.do(SYS,'PrintString',InString=text,bPrintToScreen=False,bPrintToLog=True))
    implements=g.pure(SYS,'DoesImplementInterface',TestObject=g.inp('Victim'),Interface=cls(HIT_INTERFACE))
    def multiplier():
        value=g.do(cls(HIT_INTERFACE),'GetHitMultiplier',self=g.cast(g.inp('Victim'),cls(HIT_INTERFACE)),HitComponent=g.inp('HitComponent')).out('Multiplier');g.set('ResolvedMultiplier',value)
    g.if_(and_(g,implements,not_(g,g.get('Explode on Hit'))),multiplier)
    hit=g.pure(GAME,'MakeHitResult',bBlockingHit=True,HitActor=g.inp('Victim'),HitComponent=g.inp('HitComponent'),Location=g.inp('Impact'),ImpactPoint=g.inp('Impact'))
    g.do(GAME,'ApplyPointDamage',DamagedActor=g.inp('Victim'),BaseDamage=mul(g,g.get('Damage'),g.get('ResolvedMultiplier')),HitFromDirection=g.inp('Direction'),HitInfo=hit,EventInstigator=g.pure(ACT,'GetInstigatorController'),DamageCauser=g.self,DamageTypeClass=g.get('Damage Type'));g.build()
    data=run('inspect',PROJECTILE);graph=next(x for x in data['graphs'] if x['name']=='EventGraph')
    damage=next((n for n in graph['nodes'] if n.get('function')=='ApplyDamage'),None)
    if damage:
        # The Process Hit event has component/position/direction pins already wired to the effects path.
        event=next(n for n in graph['nodes'] if n['title'].startswith('Process Hit\nCustom'))
        pin_names={p['name'] for p in event['pins']}
        (OUT/'projectile-hit-pins.json').write_text(json.dumps(sorted(pin_names)))
        g=Graph(PROJECTILE)
        callnode=g.pure(cls(PROJECTILE),'ApplyLocalizedHit')
        incoming={e['pin']:Pin(e['node'],e['other_pin']) for e in damage['edges'] if e['direction']=='in'}
        g.bind(callnode,{'Victim':incoming['DamagedActor'],'HitComponent':Pin(event['id'],'Hit Component'),'Impact':Pin(event['id'],'Hit Location'),'Direction':Pin(event['id'],'Hit Direction')})
        for e in damage['edges']:
            if e['pin']=='execute' and e['direction']=='in':g.links.append([e['node'],e['other_pin'],callnode.node,'execute'])
            if e['pin']=='then' and e['direction']=='out':g.links.append([callnode.node,'then',e['node'],e['other_pin']])
        g.build(clear=False,remove_guids=[damage['id']])
    for asset in [E,D,HIT_INTERFACE,PROJECTILE]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

def append_to_event(bp,event_name,function):
    graph=next(x for x in run('inspect',bp)['graphs'] if x['name']=='EventGraph')
    nodes={n['id']:n for n in graph['nodes']}
    event=next(n for n in nodes.values() if n['node_class']=='K2Node_Event' and (n['title'].replace(' ','').split('\n')[0].lower() in [('Event'+event_name.removeprefix('Receive')).lower()] or n.get('function')==event_name))
    # Insert immediately after event; a rerun replaces the prior injected call.
    g=Graph(bp);g.tail=[Pin(event['id'],'then')];call=g.call(function)
    for e in event['edges']:
        if e['direction']=='out' and e['pin']=='then':g.links.append([call.node,'then',e['node'],e['other_pin']])
    g.build(clear=False)

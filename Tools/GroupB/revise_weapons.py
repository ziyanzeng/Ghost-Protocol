"""Blueprint weapon state machine. Existing inventory/mesh/interface entry points remain."""
WEAPON='/Game/Variant_Shooter/Blueprints/Pickups/BP_ShooterWeaponBase'
HOLDER='/Game/Variant_Shooter/Blueprints/Pickups/BPI_WeaponHolder'
WEAPONS='/Game/Variant_Shooter/Blueprints/Pickups/Weapons'
SHOOTER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
CP=BASE+'/Testing/BP_CombatPlayer';CPC=BASE+'/Testing/BP_CombatController';CHUD=BASE+'/Testing/BP_CombatHUD'
PCAPI='/Script/Engine.PlayerController'

def event_nodes(bp):return next(g for g in run('inspect',bp)['graphs'] if g['name']=='EventGraph')['nodes']
def prefix_event(bp,title,fn):
    event=next(n for n in event_nodes(bp) if n['title']==title)
    if any(e['direction']=='out' and e['pin']=='then' and any(n['id']==e['node'] and n.get('function')==fn for n in event_nodes(bp)) for e in event['edges']):return
    g=Graph(bp);g.tail=[Pin(event['id'],'then')];call=g.call(fn)
    for e in event['edges']:
        if e['direction']=='out' and e['pin']=='then':g.links.append([call.node,'then',e['node'],e['other_pin']])
    g.build(clear=False)
def alias_event(bp,name,fn):
    old=next(n for n in event_nodes(bp) if n['title']==name+'\nCustom Event')
    g=Graph(bp);event=g.node('custom',name=name);g.tail=[event.out('then')];g.call(fn);g.build(clear=False,remove_guids=[old['id']])

def weapon_revision():
    for n,v in [('WeaponActive',False),('Reloading',False),('TriggerHeld',False),('RequireRelease',False),('SupportsFireModes',False),('InputBlockedByMenu',False)]:var(WEAPON,n,'bool',str(v).lower())
    for n,v in [('FireMode',0),('BurstRemaining',0),('FiredShotCount',0),('ReloadGeneration',0),('ScheduledReloadGeneration',0)]:var(WEAPON,n,'int',v)
    for n,v in [('ReloadSeconds',2),('ReloadEndsAt',0),('NextAllowedShot',0),('SemiInterval',.25),('BurstInterval',.12),('BurstCooldown',.30),('AutoInterval',.15)]:var(WEAPON,n,default=v)
    for fn in ['PressTrigger','ReleaseTrigger','AbortFiring','BeginReload','CompleteReload','FireScheduled','FireOne','PrepareEquip','SuspendWeapon','CycleFireMode','RefreshWeaponHUD']:signature(WEAPON,fn)
    for n,v in [('Pistol',18),('Rifle',40)]:
        bp=WEAPONS+'/BP_ShooterWeapon_'+n;defaults(bp,**{'Mag Size':v,'Current Bullets':v,'Refire Rate':.15 if n=='Rifle' else .25,'ReloadSeconds':2,'FireMode':2 if n=='Rifle' else 0,'SupportsFireModes':n=='Rifle'})
    def owner(g):return g.pure(ACT,'GetOwner')
    def equipped(g):return and_(g,g.get('WeaponActive'),g.valid(owner(g)))
    def ready(g):return and_(g,and_(g,equipped(g),not_(g,g.get('Reloading'))),g.op('Greater_IntInt',g.get('Current Bullets'),0))
    g=Graph(WEAPON,'RefreshWeaponHUD');g.do(cls(HOLDER),'Update Weapon HUD',self=g.cast(owner(g),cls(HOLDER)),**{'Current Bullets':g.get('Current Bullets'),'Magazine Size':g.get('Mag Size')});g.build()
    g=Graph(WEAPON,'AbortFiring');g.set('Is Firing',False);g.set('BurstRemaining',0);clear_timer(g,'FireScheduled');g.do(SYS,'K2_ClearAndInvalidateTimerHandle',Handle=g.get('Refire Timer'));g.set('RequireRelease',g.get('TriggerHeld'));g.build()
    g=Graph(WEAPON,'ReleaseTrigger');g.set('TriggerHeld',False);g.set('RequireRelease',False)
    g.if_(not_(g,eq(g,g.get('FireMode'),1)),lambda:g.call('AbortFiring'));g.build()
    press_trigger_revision()
    g=Graph(WEAPON,'PrepareEquip');g.set('WeaponActive',True);g.set('TriggerHeld',False);g.set('RequireRelease',False)
    g.if_(g.op('LessEqual_IntInt',g.get('Current Bullets'),0),lambda:g.call('BeginReload'));g.build()
    g=Graph(WEAPON,'SuspendWeapon');g.set('WeaponActive',False);g.call('AbortFiring');clear_timer(g,'CompleteReload');g.set('Reloading',False);g.set('ReloadGeneration',g.op('Add_IntInt',g.get('ReloadGeneration'),1));g.build()
    g=Graph(WEAPON,'BeginReload')
    def begin():
        g.call('AbortFiring');g.set('Reloading',True);g.set('RequireRelease',g.get('TriggerHeld'))
        g.set('ReloadGeneration',g.op('Add_IntInt',g.get('ReloadGeneration'),1));g.set('ScheduledReloadGeneration',g.get('ReloadGeneration'))
        g.set('ReloadEndsAt',add(g,g.now(),g.get('ReloadSeconds')));timer(g,'CompleteReload',g.get('ReloadSeconds'));g.call('RefreshWeaponHUD')
    allowed=and_(g,and_(g,equipped(g),not_(g,g.get('Reloading'))),g.op('Less_IntInt',g.get('Current Bullets'),g.get('Mag Size')))
    g.if_(allowed,begin);g.build()
    g=Graph(WEAPON,'CompleteReload')
    def finish():g.set('Current Bullets',g.get('Mag Size'));g.set('Reloading',False);g.call('RefreshWeaponHUD')
    g.if_(and_(g,and_(g,equipped(g),g.get('Reloading')),and_(g,g.op('GreaterEqual_DoubleDouble',g.now(),g.get('ReloadEndsAt')),eq(g,g.get('ReloadGeneration'),g.get('ScheduledReloadGeneration')))),finish);g.build()
    g=Graph(WEAPON,'CycleFireMode')
    def change():g.call('AbortFiring');g.set('RequireRelease',g.get('TriggerHeld'));g.set('FireMode',g.op('Percent_IntInt',g.op('Add_IntInt',g.get('FireMode'),1),3));g.call('RefreshWeaponHUD')
    g.if_(and_(g,g.get('WeaponActive'),g.get('SupportsFireModes')),change);g.build()
    g=Graph(WEAPON,'FireScheduled')
    def fire():
        g.call('FireOne')
        def burst():
            g.set('BurstRemaining',g.op('Max',g.op('Subtract_IntInt',g.get('BurstRemaining'),1),0))
            def next_shot():g.set('NextAllowedShot',add(g,g.now(),g.get('BurstInterval')));timer(g,'FireScheduled',g.get('BurstInterval'))
            def done():g.set('NextAllowedShot',add(g,g.now(),g.get('BurstCooldown')));g.set('Is Firing',False)
            g.if_(g.op('Greater_IntInt',g.get('BurstRemaining'),0),next_shot,done)
        def automatic():
            g.set('NextAllowedShot',add(g,g.now(),g.get('AutoInterval')))
            g.if_(g.get('TriggerHeld'),lambda:timer(g,'FireScheduled',g.get('AutoInterval')),lambda:g.set('Is Firing',False))
        def single():g.set('NextAllowedShot',add(g,g.now(),g.get('SemiInterval')));g.set('Is Firing',False)
        g.if_(ready(g),lambda:g.if_(eq(g,g.get('FireMode'),1),burst,lambda:g.if_(eq(g,g.get('FireMode'),2),automatic,single)))
    g.if_(and_(g,ready(g),g.get('Is Firing')),fire);g.build()
    g=Graph(WEAPON,'FireOne')
    def one():
        target=g.do(cls(HOLDER),'Get Weapon Target Location',self=g.cast(owner(g),cls(HOLDER))).out('Target')
        g.call('Fire Bullet',**{'Target Position':target})
    g.if_(ready(g),one);g.build()
    # Preserve the mesh and projectile spawn path; replace instant refill with timed reload.
    g=Graph(WEAPON,'Fire Bullet')
    transform=g.pure(cls(WEAPON),'Calculate Bullet Spawn Transform',**{'Target Position':g.inp('Target Position')}).out('NewParam')
    spawned=g.exec(g.bind(g.node('spawn'),{'Class':g.get('Bullet Class'),'SpawnTransform':transform,'Owner':owner(g),'Instigator':g.get('Pawn Owner'),'CollisionHandlingOverride':'AlwaysSpawn'}))
    def fired():
        g.set('Current Bullets',g.op('Subtract_IntInt',g.get('Current Bullets'),1));g.set('FiredShotCount',g.op('Add_IntInt',g.get('FiredShotCount'),1));g.set('Time of Last Shot',g.now())
        g.do(cls(HOLDER),'Play Firing Montage',self=g.cast(owner(g),cls(HOLDER)),Montage=g.get('Firing Montage'))
        g.do(cls(HOLDER),'Add Weapon Recoil',self=g.cast(owner(g),cls(HOLDER)),Recoil=g.get('Firing Recoil'))
        g.call('RefreshWeaponHUD');g.if_(g.op('LessEqual_IntInt',g.get('Current Bullets'),0),lambda:g.call('BeginReload'))
    g.if_(g.valid(spawned),fired);g.build()
    alias_event(WEAPON,'Start Firing','PressTrigger');alias_event(WEAPON,'Stop Firing','ReleaseTrigger');alias_event(WEAPON,'Fire','FireScheduled')
    prefix_event(WEAPON,'Activate Weapon\nCustom Event','PrepareEquip');prefix_event(WEAPON,'Deactivate Weapon\nCustom Event','SuspendWeapon')
    g=Graph(WEAPON);g.event('ReceiveEndPlay');g.call('SuspendWeapon');g.build(clear=False,remove_guids=[n['id'] for n in event_nodes(WEAPON) if n['title'].startswith('Event End Play') or n['title'].startswith('Event EndPlay')])
    for asset in [WEAPON,WEAPONS+'/BP_ShooterWeapon_Pistol',WEAPONS+'/BP_ShooterWeapon_Rifle']:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

def press_trigger_revision():
    def owner(g):return g.pure(ACT,'GetOwner')
    def equipped(g):return and_(g,g.get('WeaponActive'),g.valid(owner(g)))
    g=Graph(WEAPON,'PressTrigger')
    def press():
        g.set('TriggerHeld',True)
        def fire():
            g.set('Is Firing',True)
            g.if_(eq(g,g.get('FireMode'),1),lambda:g.set('BurstRemaining',2))
            g.call('FireScheduled')
        can=and_(g,not_(g,g.get('InputBlockedByMenu')),and_(g,and_(g,equipped(g),not_(g,or_(g,g.get('Is Firing'),or_(g,g.get('Reloading'),g.get('RequireRelease'))))),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextAllowedShot'))))
        g.if_(can,lambda:g.if_(g.op('Greater_IntInt',g.get('Current Bullets'),0),fire,lambda:g.call('BeginReload')))
    g.if_(not_(g,g.get('TriggerHeld')),press);g.build()

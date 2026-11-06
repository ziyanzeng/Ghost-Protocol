"""PIE integration checks against real Blueprint actors, navigation and timers.

Writes Saved/GroupB/runtime-checks.json. Uses no substitute gameplay simulation.
"""
import time
import traceback
WORLD=unreal.EditorLevelLibrary.get_game_world()
PLAYER=unreal.GameplayStatics.get_player_character(WORLD,0)
PC=unreal.GameplayStatics.get_player_controller(WORLD,0)
DIRECTOR=unreal.GameplayStatics.get_actor_of_class(WORLD,unreal.load_class(None,cls(D)))
RESULTS=[]
STARTED=time.time()

def prop(actor,name):return actor.get_editor_property(name)
def put(actor,name,value):actor.set_editor_property(name,value)
def call(actor,name,*args):return actor.call_method(name,args)
def enemies():return list(prop(DIRECTOR,'ActiveEnemies'))
def record(name,ok,**details):
    RESULTS.append(dict(test=name,passed=bool(ok),**details))
    (QUEUE/'runtime-checks-progress.json').write_text(json.dumps(RESULTS,indent=2,default=str))
def damage(actor,amount=10000):return unreal.GameplayStatics.apply_damage(actor,amount,PC,PLAYER,None)
def reset(auto=False):
    put(PLAYER,'Dead',False);put(PLAYER,'Health',100.0);put(PLAYER,'GodMode',True)
    PLAYER.character_movement.set_movement_mode(unreal.MovementMode.MOVE_WALKING)
    PLAYER.set_actor_location(unreal.Vector(1100,0,96),False,False)
    put(DIRECTOR,'BaseCount',5);put(DIRECTOR,'CountIncrement',3);put(DIRECTOR,'MaxAlive',20)
    put(DIRECTOR,'SpawnInterval',0.75);put(DIRECTOR,'BreakSeconds',10.0)
    call(DIRECTOR,'StartRun',PLAYER)
    if not auto:unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')
def spawn(kind,xyz):return call(DIRECTOR,'SpawnKind',kind,unreal.Vector(*xyz))
def note_enemy(e):
    return {'location':str(e.get_actor_location()),'health':prop(e,'Health'),'kind':prop(e,'Kind'),'state':prop(e,'DebugState'),'can_attack':prop(e,'CanAttackNow'),'nav_failure':prop(e,'NavigationFailure')}
def advance_gate(south_closed=True,north_closed=False):
    gates=unreal.GameplayStatics.get_all_actors_of_class(WORLD,unreal.load_class(None,cls(GATE)))
    for gate in gates:call(gate,'SetClosed',south_closed if gate.get_actor_location().y<0 else north_closed)

def checks():
    reset();advance_gate();yield 1.0
    record('PIE fixture uses test player and director',PLAYER is not None and DIRECTOR is not None)
    # Single-enemy navigation must go around the center wall through the open north route.
    e=spawn(0,(-1100,0,96));start=e.get_actor_location();yield 1.5
    record('basic enemy moves on NavMesh',e.get_actor_location().distance(start)>100,enemy=note_enemy(e))
    yield 11.0
    record('enemy routes around wall and reaches melee range',e.get_actor_location().distance(PLAYER.get_actor_location())<=190,enemy=note_enemy(e))
    # Exercise the actual damage path, cooldown and single-death dispatcher contract.
    put(PLAYER,'GodMode',False);put(PLAYER,'Health',100.0);put(PLAYER,'InvulnerableUntil',0.0)
    put(e,'NextAttackAt',0.0);call(e,'TryAttack');hp=prop(PLAYER,'Health')
    call(e,'TryAttack');record('melee applies once during cooldown',hp==90 and prop(PLAYER,'Health')==90,hp=prop(PLAYER,'Health'))
    # Cooldown is 1 s; allow the 0.2 s BT service / task scheduling cadence.
    yield 1.5
    record('melee repeats after cooldown',prop(PLAYER,'Health')<90,hp=prop(PLAYER,'Health'))
    put(PLAYER,'GodMode',True);before=prop(DIRECTOR,'DeathNotifications');damage(e);damage(e)
    record('duplicate lethal hits emit one event',prop(DIRECTOR,'DeathNotifications')==before+1 and len(enemies())==0,events=prop(DIRECTOR,'DeathNotifications'))
    hp=prop(PLAYER,'Health');call(e,'TryAttack');yield 0.3
    record('dead enemy cannot attack',prop(PLAYER,'Health')==hp and prop(e,'Dead'))
    # Walls block both melee and ranged attacks.
    reset();PLAYER.set_actor_location(unreal.Vector(110,0,96),False,False)
    e=spawn(0,(-110,0,96));put(e,'AttackRange',400.0);put(PLAYER,'GodMode',False);yield 0.25
    hp=prop(PLAYER,'Health');call(e,'TryAttack');record('melee cannot damage through wall',prop(PLAYER,'Health')==hp and not prop(e,'CanAttackNow'))
    reset();PLAYER.set_actor_location(unreal.Vector(1100,0,96),False,False)
    e=spawn(3,(1100,900,96));put(PLAYER,'GodMode',False);yield 0.8
    record('shooter windup and hitscan damage',prop(PLAYER,'Health')<100,enemy=note_enemy(e),hp=prop(PLAYER,'Health'))
    reset();PLAYER.set_actor_location(unreal.Vector(400,0,96),False,False)
    e=spawn(3,(-400,0,96));put(PLAYER,'GodMode',False);yield 0.8
    record('shooter cannot damage through wall',prop(PLAYER,'Health')==100,enemy=note_enemy(e))
    # Collision, distance, disabled points and unreachable paths must reject a spawn.
    reset();points=unreal.GameplayStatics.get_all_actors_of_class(WORLD,unreal.load_class(None,cls(SP)))
    p=points[0];old=p.get_actor_location()
    p.set_actor_location(PLAYER.get_actor_location(),False,False)
    record('spawn distance check rejects player proximity',not call(p,'ValidateSpawn',PLAYER,1000.0))
    p.set_actor_location(unreal.Vector(0,0,50),False,False)
    record('spawn collision or off-nav check rejects wall',not call(p,'ValidateSpawn',PLAYER,0.0))
    p.set_actor_location(old,False,False);put(p,'Enabled',False)
    record('disabled spawn point rejected',not call(p,'ValidateSpawn',PLAYER,0.0));put(p,'Enabled',True)
    for p in points:put(p,'Enabled',False)
    pending=prop(DIRECTOR,'PendingSpawns');call(DIRECTOR,'TrySpawn')
    record('failed spawn does not consume pending count',prop(DIRECTOR,'PendingSpawns')==pending and len(enemies())==0)
    for p in points:put(p,'Enabled',True)
    # No living enemies does not clear a wave with outstanding spawn budget.
    call(DIRECTOR,'Pulse');record('pending enemies prevent premature wave clear',prop(DIRECTOR,'Phase')==1)
    # Explicit destruction is reconciled, never rewarded as a kill.
    e=spawn(0,(1400,1200,96));pending=prop(DIRECTOR,'PendingSpawns');e.destroy_actor();yield 0.2
    call(DIRECTOR,'ReconcileEnemies');record('unexpected destruction requeues without reward',prop(DIRECTOR,'PendingSpawns')==pending+1 and prop(DIRECTOR,'DeathNotifications')==0)
    # Gate closure must swap routes; complete closure must be observable, not silently fixed.
    reset();advance_gate(True,False);e=spawn(0,(-1100,0,96));yield 0.5
    advance_gate(False,True);yield 12.0
    record('gate change preserves alternate-route pursuit',e.get_actor_location().distance(PLAYER.get_actor_location())<200,enemy=note_enemy(e))
    reset();advance_gate(True,True);e=spawn(0,(-1100,0,96));yield 6.5
    record('complete obstruction raises navigation diagnostic',prop(e,'NavigationFailure'),enemy=note_enemy(e))
    advance_gate();yield 1
    # Player's real raycast gun (four 25-damage shots), including camera aiming.
    reset();e=spawn(0,(1300,1000,96));e.character_movement.disable_movement();yield 0.3
    for _ in range(4):
        camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0)
        aim=unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),e.get_actor_location())
        PC.set_control_rotation(aim);yield 0.05
        call(PLAYER,'FireDebugShot');yield 0.2
    record('debug gun raycasts kill enemy',prop(e,'Dead') and prop(DIRECTOR,'DeathNotifications')==1,health=prop(e,'Health'))
    # Ten real waves, with short delays only to keep this regression practical.
    reset();put(DIRECTOR,'SpawnInterval',0.06);put(DIRECTOR,'BreakSeconds',0.2);put(DIRECTOR,'MaxAlive',6)
    unreal.SystemLibrary.set_timer(DIRECTOR,'Pulse',0.05,True)
    kinds=[];seen=set();max_alive=0;deadline=time.time()+120;last_wave=0;wave_counts={}
    while prop(DIRECTOR,'WaveIndex')<=10 and time.time()<deadline:
        live=enemies();max_alive=max(max_alive,len(live));wave=prop(DIRECTOR,'WaveIndex')
        for actor in live:
            number=prop(actor,'EnemyId')
            if number not in seen:
                kinds.append(prop(actor,'Kind'));seen.add(number);wave_counts[wave]=wave_counts.get(wave,0)+1
            damage(actor)
        yield 0.1
    completed=prop(DIRECTOR,'WaveIndex')>=11
    record('ten waves clear with correct per-wave counts',completed and all(wave_counts.get(w)==5+3*(w-1) for w in range(1,11)),wave_counts=wave_counts)
    record('simultaneous enemy cap respected',max_alive<=6,max_alive=max_alive)
    record('mixed waves exercise all enemy variants',set(kinds)=={0,1,2,3},counts={k:kinds.count(k) for k in range(4)})
    record('count and reward event totals agree',prop(DIRECTOR,'DeathNotifications')==len(seen),events=prop(DIRECTOR,'DeathNotifications'),spawned=len(seen))
    reset();put(DIRECTOR,'MaxAlive',3)
    for xyz in [(-1500,-1600,96),(-1500,1600,96),(1500,1600,96)]:spawn(0,xyz)
    pending=prop(DIRECTOR,'PendingSpawns');extra=spawn(0,(1500,-1600,96));call(DIRECTOR,'TrySpawn')
    record('cap saturation rejects both direct and scheduled spawns',len(enemies())==3 and extra is None and prop(DIRECTOR,'PendingSpawns')==pending)
    e=enemies()[0];call(DIRECTOR,'ReportEnemyDeath',e,PC,prop(DIRECTOR,'RunId'),prop(e,'EnemyId'),prop(e,'Kind'))
    record('live enemy cannot forge a death notification',len(enemies())==3 and prop(DIRECTOR,'DeathNotifications')==0)
    sequences=[]
    for _ in range(2):
        reset();put(DIRECTOR,'WaveIndex',4);put(DIRECTOR,'PendingSpawns',14);sequence=[]
        for i in range(12):
            call(DIRECTOR,'TrySpawn');live=enemies()
            if live:sequence.append(prop(live[0],'Kind'));damage(live[0])
            yield 0.05
        sequences.append(sequence)
    record('fixed random seed reproduces composition',len(sequences[0])==12 and sequences[0]==sequences[1],sequence=sequences[0])
    reset();put(DIRECTOR,'WaveIndex',4)
    for key,value in [('BasicWeight',0),('FastWeight',0),('TankWeight',0),('ShooterWeight',1)]:put(DIRECTOR,key,value)
    call(DIRECTOR,'TrySpawn');record('configurable composition weights select shooter',len(enemies())==1 and prop(enemies()[0],'Kind')==3)
    for key,value in [('BasicWeight',55),('FastWeight',25),('TankWeight',12),('ShooterWeight',8)]:put(DIRECTOR,key,value)
    # Reset while combat/spawning/break state is active, including an outstanding shooter timer.
    for phase in [1,2]:
        reset();put(DIRECTOR,'Phase',phase);e=spawn(3,(1100,900,96));call(e,'TryAttack');oldrun=prop(DIRECTOR,'RunId')
        call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')
        call(DIRECTOR,'ReportEnemyDeath',e,PC,oldrun,1,3);yield 0.7
        record('reset clears actors/timers and stale events in phase '+str(phase),len(enemies())==0 and prop(DIRECTOR,'DeathNotifications')==0 and prop(DIRECTOR,'WaveIndex')==1 and prop(PLAYER,'Health')==100)
    reset();e=spawn(3,(1100,900,96));call(e,'TryAttack');put(PLAYER,'GodMode',False);put(PLAYER,'InvulnerableUntil',0.0)
    damage(PLAYER);yield 0.7
    record('player death stops run and outstanding enemy attack',prop(PLAYER,'Dead') and not prop(DIRECTOR,'Running') and prop(e,'Stopped') and not prop(e,'WindingUp'))
    # Restore a playable default run after checks.
    reset(auto=True);put(PLAYER,'GodMode',True);advance_gate()

TEST_ITER=checks()
TEST_DUE=0.0
def test_tick(dt):
    global TEST_DUE
    now=unreal.GameplayStatics.get_time_seconds(WORLD)
    if now<TEST_DUE:return
    try:
        delay=next(TEST_ITER);TEST_DUE=now+delay
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(TEST_HANDLE)
        report={'passed':all(r['passed'] for r in RESULTS),'duration_seconds':time.time()-STARTED,'checks':RESULTS}
        (QUEUE/'runtime-checks.json').write_text(json.dumps(report,indent=2,default=str))
    except Exception:
        unreal.unregister_slate_post_tick_callback(TEST_HANDLE)
        (QUEUE/'runtime-checks-error.txt').write_text(traceback.format_exc())

TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

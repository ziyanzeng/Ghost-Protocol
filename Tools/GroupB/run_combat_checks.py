"""Real PIE regression for the Shooter integration and static 100m ring.

Run in the editor with GroupBEditor and Python enabled. Input checks inject
actual keys; weapon checks spawn template projectiles. No gate tests run.
Results: Saved/GroupB/combat-checks.json. No content assets are modified.
"""
import json
import math
import pathlib
import time
import traceback
import unreal

ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
QUEUE=ROOT/'Saved/GroupB';QUEUE.mkdir(parents=True,exist_ok=True)
__name__='groupb_combat_checks'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
CP='/Game/GroupB/Testing/BP_CombatPlayer'
MAP='/Game/GroupB/Testing/L_GroupB_CombatRing'
FP='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
SUITE=globals().get('CHECK_SUITE','combat')
RESULTS=[];STARTED=time.monotonic()
for filename in [f'{SUITE}-checks.json',f'{SUITE}-checks-error.txt',f'{SUITE}-checks-progress.json']:(QUEUE/filename).unlink(missing_ok=True)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def prop(actor,name):return actor.get_editor_property(name)
def put(actor,name,value):actor.set_editor_property(name,value)
def call(actor,name,*args):return actor.call_method(name,args)
def refresh():
    global WORLD,PLAYER,PC,DIRECTOR
    WORLD=unreal.EditorLevelLibrary.get_game_world()
    PLAYER=unreal.GameplayStatics.get_player_character(WORLD,0) if WORLD else None
    PC=unreal.GameplayStatics.get_player_controller(WORLD,0) if WORLD else None
    DIRECTOR=unreal.GameplayStatics.get_actor_of_class(WORLD,unreal.load_class(None,cls(D))) if WORLD else None
def record(name,ok,**details):
    RESULTS.append(dict(test=name,passed=bool(ok),**details))
    (QUEUE/f'{SUITE}-checks-progress.json').write_text(json.dumps(RESULTS,indent=2,default=str))
def live():return list(prop(DIRECTOR,'ActiveEnemies'))
def actors(asset):return list(unreal.GameplayStatics.get_all_actors_of_class(WORLD,unreal.load_class(None,cls(asset))))
def hit(actor,amount=10000):return unreal.GameplayStatics.apply_damage(actor,amount,PC,PLAYER,None)
def key(name,pressed=True):return run('test_input',key=name,event='press' if pressed else 'release')
def move_player(xyz=(3000,0,100)):
    PLAYER.character_movement.stop_movement_immediately()
    PLAYER.set_actor_location(unreal.Vector(*xyz),False,False)
    PLAYER.character_movement.set_movement_mode(unreal.MovementMode.MOVE_WALKING)
def reset(auto=False):
    move_player();put(PLAYER,'GodMode',True)
    for w in prop(PLAYER,'Owned Weapons'):call(w,'Stop Firing')
    for projectile in actors('/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase'):projectile.destroy_actor()
    for k,v in [('BaseCount',5),('CountIncrement',3),('MaxWaveEnemies',40),('SpawnInterval',0.75),('BreakSeconds',10.0)]:put(DIRECTOR,k,v)
    call(DIRECTOR,'StartRun',PLAYER)
    if not auto:unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')
def spawn(kind,xyz):
    # Fixtures must place the complete variant capsule above the floor.
    radius,half_height=[(34,88),(22.7,58.7),(68,176),(27.2,88)][kind]
    return call(DIRECTOR,'SpawnKind',kind,unreal.Vector(xyz[0],xyz[1],max(xyz[2],half_height+8)))
def aim(e):
    camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0)
    PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),e.get_actor_location()))
def note(e):return dict(location=str(e.get_actor_location()),health=prop(e,'Health'),state=prop(e,'DebugState'),nav_failure=prop(e,'NavigationFailure'))

def checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield 0.2
    record('fresh run uses Shooter child, one pistol and zero wallet',PLAYER.get_class().get_name()=='BP_CombatPlayer_C' and len(prop(PLAYER,'Owned Weapons'))==1 and 'Pistol' in prop(PLAYER,'Current Weapon').get_class().get_name() and prop(DIRECTOR,'RunId')==1 and prop(prop(PC,'Wallet'),'Balance')==0)
    # Transaction fixture for the two-weapon regression; end-to-end playthrough
    # earns currency exclusively through real projectile kills.
    call(prop(PC,'Wallet'),'AddCurrency',150);key('E');yield 0.1;key('E',False);yield 0.2
    record('E purchases the rifle before two-weapon regression',len(prop(PLAYER,'Owned Weapons'))==2 and prop(prop(PC,'Wallet'),'Balance')==0)
    fixture_counts={p:len(actors(p)) for p in [D,SP,GATE,'/Game/Variant_Shooter/Blueprints/AI/BP_ShooterNPCSpawner']}
    record('map has one director, sixteen spawn points and no gates/template spawners',list(fixture_counts.values())==[1,16,0,0],counts=fixture_counts)
    reset();yield 0.4
    # Check actual input mappings: Q swaps, Shift only dashes, I toggles.
    old=prop(PLAYER,'Current Weapon');key('Q');yield 0.1;key('Q',False);yield 0.1
    record('Q input switches equipped weapon',prop(PLAYER,'Current Weapon')!=old)
    old=prop(PLAYER,'Current Weapon');call(PLAYER,'ResetDashCharges')
    PC.set_control_rotation(unreal.Rotator(pitch=0,yaw=90,roll=0))
    key('LeftShift');yield 0.08;key('LeftShift',False)
    record('Shift dashes without switching weapons',prop(PLAYER,'DashesUsed')==1 and prop(PLAYER,'Current Weapon')==old and 0<math.hypot(PLAYER.get_velocity().x,PLAYER.get_velocity().y)<=1801,dashes=prop(PLAYER,'DashesUsed'),velocity=str(PLAYER.get_velocity()),same_weapon=prop(PLAYER,'Current Weapon')==old)
    key('I');yield 0.1;key('I',False)
    record('I toggles test invulnerability',not prop(PLAYER,'GodMode'));put(PLAYER,'GodMode',True)
    # Stationary and airborne dash, with no multiplicative velocity growth.
    move_player((3000,0,500));PLAYER.character_movement.set_movement_mode(unreal.MovementMode.MOVE_FALLING)
    PLAYER.character_movement.velocity=unreal.Vector(0,0,150)
    call(PLAYER,'ResetDashCharges');call(PLAYER,'AttemptDash');yield 0.05
    v1=PLAYER.get_velocity();call(PLAYER,'AttemptDash');yield 0.05;v2=PLAYER.get_velocity()
    call(PLAYER,'AttemptDash');yield 0.05;v3=PLAYER.get_velocity()
    speed=lambda v:math.hypot(v.x,v.y)
    record('airborne dash is bounded, preserves vertical motion and blocks third charge',max(speed(v1),speed(v2),speed(v3))<=1801 and min(speed(v1),speed(v2))>1000 and v2.z<=v1.z and prop(PLAYER,'DashesUsed')==2,velocities=[str(v) for v in [v1,v2,v3]])
    yield 2.1;record('dash charges refill after two seconds',prop(PLAYER,'DashesUsed')==0)
    move_player((4800,0,100));PC.set_control_rotation(unreal.Rotator(pitch=0,yaw=0,roll=0));call(PLAYER,'AttemptDash');yield 0.6
    record('dash respects perimeter collision',PLAYER.get_actor_location().x<5000 and PLAYER.get_actor_location().z>50)
    # Actual template fire path, through projectile hit -> ApplyDamage -> enemy death.
    for weapon in list(prop(PLAYER,'Owned Weapons')):
        for kind in range(4):
            reset()
            if prop(PLAYER,'Current Weapon')!=weapon:
                key('Q');yield .1;key('Q',False);yield .1
            assert prop(PLAYER,'Current Weapon')==weapon
            e=spawn(kind,(3000,900,96));e.character_movement.disable_movement()
            yield 0.3
            initial=prop(e,'Health');before=prop(DIRECTOR,'DeathNotifications');shots=0
            deadline=time.monotonic()+25
            while not prop(e,'Dead') and time.monotonic()<deadline:
                aim(e);yield 0.05
                call(weapon,'Start Firing');yield 0.15;call(weapon,'Stop Firing');shots+=1
                yield max(0.1,float(prop(weapon,'Refire Rate')))
            record('real '+weapon.get_class().get_name()+' kills variant '+str(kind),prop(e,'Dead') and len(live())==0 and prop(DIRECTOR,'DeathNotifications')==before+1,shots=shots,initial_hp=initial,remaining_hp=prop(e,'Health'))
    # Real LMB input must route to the weapon (not just direct function calls).
    reset();weapon=prop(PLAYER,'Current Weapon');call(weapon,'BeginReload');yield 2.1
    e=spawn(0,(3000,900,96));e.character_movement.disable_movement();aim(e);yield 0.2
    key('LeftMouseButton');yield 0.2;key('LeftMouseButton',False);yield 0.4
    record('LMB input produces projectile damage',prop(e,'Health')<100,health=prop(e,'Health'))
    # Solid center must block shots; raise attack range only to isolate occlusion.
    reset();move_player((1200,0,100));e=spawn(3,(-1200,0,96));e.character_movement.disable_movement();put(e,'AttackRange',4000.0)
    put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');yield 0.9
    record('central obstacle blocks enemy ranged damage',prop(PLAYER,'Current HP')==hp and not prop(e,'CanAttackNow'))
    aim(e);call(prop(PLAYER,'Current Weapon'),'Start Firing');yield 0.5;call(prop(PLAYER,'Current Weapon'),'Stop Firing');yield 0.3
    record('central obstacle blocks player projectiles',prop(e,'Health')==80)
    reset();e=spawn(0,(3000,140,96));yield 0.2
    e.character_movement.disable_movement();put(PLAYER,'GodMode',False);put(e,'NextAttackAt',0.0)
    hp=prop(PLAYER,'Current HP');call(e,'TryAttack');yield .45;after=prop(PLAYER,'Current HP');call(e,'TryAttack')
    record('melee deals ten damage once per cooldown',after==hp-10 and prop(PLAYER,'Current HP')==after)
    yield 1.5;record('melee resumes after cooldown',prop(PLAYER,'Current HP')<after)
    reset();e=spawn(3,(3000,900,96));put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');yield 0.3
    record('shooter telegraphs before damage',prop(e,'WindingUp') and prop(PLAYER,'Current HP')==hp)
    yield 1.4;record('shooter hits formal player after windup',prop(PLAYER,'Current HP')<hp)
    # Check complete paths and actual motion around the central obstacle both ways.
    for side in [-1,1]:
        reset();move_player((1200,side*800,100));e=spawn(0,(-1200,side*-800,96));start=e.get_actor_location()
        deadline=time.monotonic()+20;min_radius=100000
        while e.get_actor_location().distance(PLAYER.get_actor_location())>190 and time.monotonic()<deadline:
            pos=e.get_actor_location();min_radius=min(min_radius,math.hypot(pos.x,pos.y));yield 0.25
        record('enemy routes around center direction '+str(side),e.get_actor_location().distance(PLAYER.get_actor_location())<=190 and min_radius>950 and not prop(e,'NavigationFailure'),enemy=note(e),minimum_radius=min_radius)
    # Spawn validation and pending budget.
    reset();points=actors(SP)
    record('all sixteen ring spawn points have complete paths',all(call(p,'ValidateSpawn',PLAYER,1000.0) for p in points))
    p=points[0];old=p.get_actor_location();p.set_actor_location(PLAYER.get_actor_location(),False,False)
    record('spawn too close to player rejected',not call(p,'ValidateSpawn',PLAYER,1000.0))
    p.set_actor_location(unreal.Vector(0,0,50),False,False)
    record('central obstacle spawn rejected',not call(p,'ValidateSpawn',PLAYER,0.0));p.set_actor_location(old,False,False)
    for p in points:put(p,'Enabled',False)
    pending=prop(DIRECTOR,'PendingSpawns');call(DIRECTOR,'TrySpawn');call(DIRECTOR,'Pulse')
    record('invalid spawn keeps budget and cannot clear wave',prop(DIRECTOR,'PendingSpawns')==pending and not live() and prop(DIRECTOR,'Phase')==3)
    for p in points:put(p,'Enabled',True)
    reset();e=spawn(0,(3000,900,96));hit(e);hit(e)
    record('duplicate lethal damage reports once',prop(DIRECTOR,'DeathNotifications')==1 and not live())
    # Ten accelerated waves validate state/counting, not human combat balance.
    reset();put(DIRECTOR,'BreakSeconds',0.2);put(DIRECTOR,'MaxWaveEnemies',40)
    unreal.SystemLibrary.set_timer(DIRECTOR,'Pulse',0.05,True)
    seen=set();counts={};kinds=set();maximum=0;expected_tokens=0;deadline=time.monotonic()+100
    while prop(DIRECTOR,'WaveIndex')<=10 and time.monotonic()<deadline:
        wave=prop(DIRECTOR,'WaveIndex');maximum=max(maximum,len(live()))
        for e in live():
            ident=prop(e,'EnemyId')
            if ident not in seen:
                seen.add(ident);counts[wave]=counts.get(wave,0)+1;kinds.add(prop(e,'Kind'));expected_tokens+=[10,15,30,20][prop(e,'Kind')]
            hit(e)
        yield 0.1
    record('ten waves spawn and clear exactly 185 enemies',prop(DIRECTOR,'WaveIndex')==11 and all(counts.get(w)==5+3*(w-1) for w in range(1,11)) and prop(DIRECTOR,'DeathNotifications')==185,counts=counts)
    record('mixed waves and concurrent cap',kinds=={0,1,2,3} and maximum==32,kinds=sorted(kinds),maximum=maximum)
    record('ten-wave wallet equals the 185-enemy reward ledger',prop(prop(PC,'Wallet'),'Balance')==expected_tokens and prop(PC,'TokensEarned')==expected_tokens and len(prop(PC,'RewardedEnemyIds'))==185,expected=expected_tokens,balance=prop(prop(PC,'Wallet'),'Balance'))
    # Restart through the controller's actual Enter input across three phases.
    for phase in ['spawning','combat','break']:
        reset(auto=True)
        if phase=='combat':yield 4.4
        if phase=='break':
            call(DIRECTOR,'TrySpawn')
            for e in live():hit(e)
            call(DIRECTOR,'Pulse')
        old_player=PLAYER.get_path_name();key('Enter');yield 0.1;key('Enter',False);yield 1.0
        refresh()
        record('Enter reloads clean run during '+phase,PLAYER is not None and prop(PLAYER,'Current HP')==prop(PLAYER,'Max HP') and len(prop(PLAYER,'Owned Weapons'))==1 and prop(prop(PC,'Wallet'),'Balance')==0 and not prop(prop(PC,'Wallet'),'OwnedItemsIds') and prop(DIRECTOR,'WaveIndex')==1 and prop(DIRECTOR,'RunId')==1 and prop(DIRECTOR,'DeathNotifications')==0 and len(actors('/Game/Variant_Shooter/Blueprints/Pickups/BP_ShooterWeaponBase'))==1 and len(actors(D))==1)
    reset();e=spawn(3,(3000,900,96));call(e,'TryAttack');put(PLAYER,'GodMode',False);hit(PLAYER)
    yield 0.2
    record('death stops run, weapon and pending shooter attack',prop(PLAYER,'CombatEnded') and not prop(DIRECTOR,'Running') and prop(e,'Stopped') and not prop(e,'WindingUp') and not prop(prop(PLAYER,'Current Weapon'),'Is Firing'))
    yield 6.0;refresh()
    record('dead player is not automatically respawned',PLAYER is None and not prop(DIRECTOR,'Running'))
    key('Enter');yield 0.1;key('Enter',False);yield 1.0;refresh()
    record('Enter still restarts after pawn destruction',PLAYER is not None and prop(DIRECTOR,'Running') and prop(PLAYER,'Current HP')==prop(PLAYER,'Max HP'))

TEST_ITER=checks();TEST_DUE=0
def test_tick(dt):
    global TEST_DUE
    if time.monotonic()<TEST_DUE:return
    try:
        if time.monotonic()-STARTED>480:raise TimeoutError('Combat checks exceeded eight minutes')
        TEST_DUE=time.monotonic()+next(TEST_ITER)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(TEST_HANDLE)
        (QUEUE/f'{SUITE}-checks.json').write_text(json.dumps(dict(passed=all(r['passed'] for r in RESULTS),duration_seconds=time.monotonic()-STARTED,checks=RESULTS),indent=2,default=str))
    except Exception:
        unreal.unregister_slate_post_tick_callback(TEST_HANDLE)
        (QUEUE/f'{SUITE}-checks-error.txt').write_text(traceback.format_exc())

if globals().get('COMBAT_CHECKS_AUTORUN',True):
    if unreal.EditorLevelLibrary.get_game_world() is None:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

"""PIE checks for the playtest revision; fixtures never save assets."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
CHECK_SUITE='revision';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())

def fixture(count=5):
    refresh();move_player();put(PLAYER,'GodMode',True)
    call(DIRECTOR,'ResetRun');put(DIRECTOR,'BaseCount',count);put(DIRECTOR,'CountIncrement',0);put(DIRECTOR,'MaxWaveEnemies',40)
    call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')

def snapshot_vector(v):return unreal.Vector(v.x,v.y,v.z)

def revision_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield .2
    fixture();put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP')
    e=spawn(0,(3000,140,96));yield .20
    record('melee windup does not damage on contact',prop(PLAYER,'Current HP')==hp and prop(e,'AttackState')==1,state=prop(e,'AttackState'))
    move_player((3500,0,100));yield .45
    record('melee misses a player who dodges and enters stationary recovery',prop(PLAYER,'Current HP')==hp and prop(e,'AttackState')==4 and e.get_velocity().length()<1,state=prop(e,'AttackState'))
    yield 1.1
    record('melee resumes pursuit after recovery',prop(e,'AttackState')==0)
    fixture();put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');e=spawn(0,(3000,140,96));yield .65
    record('standing in melee range receives one ten-damage strike',prop(PLAYER,'Current HP')==hp-10,hp=prop(PLAYER,'Current HP'),before=hp)
    yield .55;record('recovery prevents immediate second strike',prop(PLAYER,'Current HP')==hp-10)
    fixture();put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');e=spawn(3,(3000,900,96));yield .15
    direction=snapshot_vector(prop(e,'ShotDirection'));move_player((3100,0,100));yield .20
    record('shooter tracking direction updates with player motion',prop(e,'AttackState')==2 and (prop(e,'ShotDirection')-direction).length()>.03,state=prop(e,'AttackState'),before=str(direction),after=str(prop(e,'ShotDirection')))
    yield .25;locked=snapshot_vector(prop(e,'ShotDirection'));origin=snapshot_vector(prop(e,'ShotOrigin'));move_player((2600,0,100));yield .35
    record('shooter lock keeps its direction and origin',prop(e,'AttackState')==3 and (prop(e,'ShotDirection')-locked).length()<.0001 and (prop(e,'ShotOrigin')-origin).length()<.01)
    yield .8
    record('locked shooter can be dodged',prop(PLAYER,'Current HP')==hp and prop(e,'AttackState')==4,hp=prop(PLAYER,'Current HP'),before=hp,state=prop(e,'AttackState'))
    fixture();e=spawn(0,(3000,800,96));before=prop(DIRECTOR,'DeathNotifications');hit(e);hit(e);yield .2
    record('death stops movement, removes collision and topples corpse once',prop(e,'Dead') and not e.get_actor_enable_collision() and e.get_velocity().length()<1 and abs(prop(e,'Proxy').get_editor_property('relative_rotation').roll)>80 and prop(DIRECTOR,'DeathNotifications')==before+1)
    for count in [18,20,21,40]:
        fixture(count);started=time.monotonic();call(DIRECTOR,'TrySpawn');elapsed=time.monotonic()-started
        record('atomic wave '+str(count),len(live())==count and prop(DIRECTOR,'PendingSpawns')==0 and all(prop(e,'CombatActive') for e in live()),alive=len(live()),pending=prop(DIRECTOR,'PendingSpawns'),spawn_seconds=elapsed)
        yield .1
    fixture(21);points=actors(SP)
    for p in points:put(p,'Enabled',False)
    call(DIRECTOR,'TrySpawn');call(DIRECTOR,'Pulse')
    record('invalid complete batch keeps budget and cannot clear',len(live())==0 and prop(DIRECTOR,'PendingSpawns')==21 and prop(DIRECTOR,'Phase')==3)
    for p in points:put(p,'Enabled',True)
    call(DIRECTOR,'TrySpawn');record('batch recovers without losing enemies',len(live())==21 and prop(DIRECTOR,'PendingSpawns')==0)
    fixture(18);put(DIRECTOR,'MaxWaveEnemies',8)
    before=prop(prop(PC,'Wallet'),'Balance');call(DIRECTOR,'TrySpawn')
    record('partial commit rolls back all eight inactive spawns without rewards',prop(DIRECTOR,'NextEnemyId')==8 and len(live())==0 and prop(DIRECTOR,'PendingSpawns')==18 and prop(DIRECTOR,'DeathNotifications')==0 and prop(prop(PC,'Wallet'),'Balance')==before,issue=prop(DIRECTOR,'LastBatchIssue'))
    put(DIRECTOR,'MaxWaveEnemies',40);call(DIRECTOR,'TrySpawn')
    record('retry after partial commit restores the complete eighteen-enemy batch',len(live())==18 and prop(DIRECTOR,'PendingSpawns')==0)
    fixture();put(DIRECTOR,'CountIncrement',3)
    earned=0;deaths=0;balance=prop(prop(PC,'Wallet'),'Balance');ledger=[]
    for wave in range(1,16):
        if wave>1:call(DIRECTOR,'StartNextWave')
        call(DIRECTOR,'TrySpawn');enemies=live();budget=min(5+3*(wave-1),40)
        value=sum([10,15,30,20][prop(e,'Kind')] for e in enemies);earned+=value;deaths+=budget
        ledger.append(dict(wave=wave,budget=budget,spawned=len(enemies),reward=value))
        for e in enemies:hit(e);hit(e)
        call(DIRECTOR,'Pulse')
        record('wave '+str(wave)+' budget death dedup and rewards',len(enemies)==budget and not live() and prop(DIRECTOR,'PendingSpawns')==0 and prop(DIRECTOR,'Phase')==2 and prop(DIRECTOR,'DeathNotifications')==deaths and prop(prop(PC,'Wallet'),'Balance')==balance+earned)
        if wave==10:record('fixed-seed first ten waves account for 185 deaths',deaths==185,ledger=ledger.copy())
        yield .04
    record('waves thirteen to fifteen retain forty-enemy cap',all(row['budget']==40 and row['spawned']==40 for row in ledger[12:]),ledger=ledger[12:])
    fixture(1);call(DIRECTOR,'TrySpawn');live()[0].destroy_actor();yield .1;call(DIRECTOR,'Pulse')
    record('unexpected removal fails run without kill or false clear',not prop(DIRECTOR,'Running') and prop(DIRECTOR,'DeathNotifications')==0 and bool(prop(DIRECTOR,'FailureReason')))
    fixture();e=spawn(3,(3000,900,96));yield .6;call(DIRECTOR,'StopRun');yield 1.2
    record('stop cancels locked attack and movement',prop(e,'Stopped') and prop(e,'AttackState')==0 and e.get_velocity().length()<1)
    for fps in [30,60,120]:
        unreal.SystemLibrary.execute_console_command(WORLD,'t.MaxFPS '+str(fps));yield .2
        fixture();put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');e=spawn(0,(3000,140,96));yield .25
        before=prop(PLAYER,'Current HP');yield .4
        record('melee windup and single strike at '+str(fps)+' FPS',before==hp and prop(PLAYER,'Current HP')==hp-10 and prop(e,'AttackState')==4)
        yield .5;record('melee recovery remains stationary at '+str(fps)+' FPS',prop(e,'AttackState')==4 and e.get_velocity().length()<1 and prop(PLAYER,'Current HP')==hp-10)
        fixture();put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');e=spawn(3,(3000,900,96));yield .65
        remaining=prop(e,'StateEndsAt')-unreal.GameplayStatics.get_time_seconds(WORLD);move_player((3500,0,100));yield .4
        record('shooter holds locked aim for a full second at '+str(fps)+' FPS',.75<remaining<=1.01 and prop(e,'AttackState')==3 and prop(PLAYER,'Current HP')==hp)
        yield .65;record('locked shooter misses lateral dodge at '+str(fps)+' FPS',prop(e,'AttackState')==4 and prop(PLAYER,'Current HP')==hp)
    unreal.SystemLibrary.execute_console_command(WORLD,'t.MaxFPS 60')
    call(DIRECTOR,'ResetRun')

TEST_ITER=revision_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

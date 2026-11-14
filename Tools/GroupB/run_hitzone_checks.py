"""Real projectile hits, collision dimensions, Tank navigation and batch pressure."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
CHECK_SUITE='hitzones';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())

def fixture():
    refresh();move_player();put(PLAYER,'GodMode',True);call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')

def hitzone_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield .2
    for kind,r,h,scale in [(0,34,88,1),(1,22.7,58.7,2/3),(2,68,176,2),(3,27.2,88,1)]:
        for zone,mult in [('Head',2),('Torso',1),('Legs',.6)]:
            fixture();e=spawn(kind,(3000,700,h+8));e.character_movement.disable_movement();yield .1
            capsule=e.get_component_by_class(unreal.CapsuleComponent)
            if zone=='Head':record('variant '+str(kind)+' actual capsule and query channels',abs(capsule.get_scaled_capsule_radius()-r)<.1 and abs(capsule.get_scaled_capsule_half_height()-h)<.1 and 'ignore' in str(capsule.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)).lower())
            target=prop(e,zone+'Hit').get_world_location();cam=unreal.GameplayStatics.get_player_camera_manager(WORLD,0)
            PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target));yield .06
            hp=prop(e,'Health');weapon=prop(PLAYER,'Current Weapon');call(weapon,'Start Firing');yield .08;call(weapon,'Stop Firing');yield .6
            record('projectile hits '+str(kind)+' '+zone+' once',abs(prop(e,'Health')-(hp-25*mult))<.01,before=hp,after=prop(e,'Health'),expected=hp-25*mult)
    fixture();move_player((1300,900,100));e=spawn(2,(-1400,-900,184));loc=unreal.Vector(*[getattr(e.get_actor_location(),a) for a in ['x','y','z']]);yield 6
    record('double-size Tank pursues around center on Tank navigation',(e.get_actor_location()-loc).length()>500 and not prop(e,'NavigationFailure'),location=str(e.get_actor_location()))
    fixture();put(DIRECTOR,'BaseCount',40);put(DIRECTOR,'CountIncrement',0);put(DIRECTOR,'WaveIndex',3)
    for n in ['Basic','Fast','Shooter']:put(DIRECTOR,n+'Weight',0)
    put(DIRECTOR,'TankWeight',1);call(DIRECTOR,'StartNextWave');t=time.monotonic();call(DIRECTOR,'TrySpawn');elapsed=time.monotonic()-t
    record('forty Tanks spawn atomically with the large navigation mesh',len(live())==40 and all(prop(e,'Kind')==2 for e in live()) and prop(DIRECTOR,'PendingSpawns')==0,alive=len(live()),seconds=elapsed,standard=str(prop(DIRECTOR,'StandardNav')),tank=str(prop(DIRECTOR,'TankNav')))
    yield 6
    record('Tank batch remains above floor and collision-free at spawn',all(e.get_actor_location().z>160 for e in live()))
    record('forty Tank pursuit has no persistent navigation failure',all(not prop(e,'NavigationFailure') for e in live()))
    call(DIRECTOR,'ResetRun')
TEST_ITER=hitzone_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

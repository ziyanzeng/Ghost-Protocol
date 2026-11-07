"""Automated aim/fire playthrough of three waves at untouched demo settings.

Uses real template rifle projectiles, default player HP, spawn timing, breaks
and difficulty. No direct ApplyDamage, invulnerability, teleports or time scale.
This proves the playable combat loop, not human aim/movement or game balance.
Requires only Unreal's built-in Python/editor scripting plugins.
"""
import json
import pathlib
import time
import traceback
import unreal

ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
QUEUE=ROOT/'Saved/GroupB';QUEUE.mkdir(parents=True,exist_ok=True)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
START=time.monotonic();INITIALIZED=False;DONE=False
MIN_HP=100000;PROJECTILES=set();WAVES={};NAV_FAILURE=False
def get(obj,name):return obj.get_editor_property(name)
def invoke(obj,name,*args):return obj.call_method(name,args)
def bp(path):return unreal.load_class(None,path+'.'+path.rsplit('/',1)[-1]+'_C')
DIRECTOR_CLASS=bp('/Game/GroupB/Waves/BP_WaveDirector')
BULLET_CLASS=bp('/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase')
def finish(passed,reason):
    global DONE
    DONE=True
    if INITIALIZED:invoke(RIFLE,'Stop Firing')
    report=dict(passed=passed,reason=reason,automated_aim=True,human_playtest=False,
                invulnerability=False,direct_damage_calls=False,default_timings=True,
                elapsed_seconds=time.monotonic()-START,min_player_hp=MIN_HP,
                spawned_projectiles=len(PROJECTILES),wave_entry_seconds=WAVES,
                deaths=get(DIRECTOR,'DeathNotifications') if INITIALIZED else 0,
                navigation_failure=NAV_FAILURE)
    (QUEUE/'combat-three-wave-playthrough.json').write_text(json.dumps(report,indent=2))
    if INITIALIZED:
        unreal.SystemLibrary.execute_console_command(WORLD,'Shot showui filename='+str(QUEUE/'combat-three-wave.png')+' -nosuffix')
    unreal.unregister_slate_post_tick_callback(PLAYTHROUGH_HANDLE)

def tick(dt):
    global INITIALIZED,WORLD,PLAYER,PC,DIRECTOR,RIFLE,MIN_HP,NAV_FAILURE
    try:
        if time.monotonic()-START>240:finish(False,'Three-wave playthrough exceeded four minutes');return
        WORLD=unreal.EditorLevelLibrary.get_game_world()
        if WORLD is None:return
        if not INITIALIZED:
            PLAYER=unreal.GameplayStatics.get_player_character(WORLD,0)
            DIRECTOR=unreal.GameplayStatics.get_actor_of_class(WORLD,DIRECTOR_CLASS)
            if not PLAYER or not DIRECTOR or not get(PLAYER,'CombatStarted'):return
            PC=unreal.GameplayStatics.get_player_controller(WORLD,0)
            assert not get(PLAYER,'GodMode')
            assert get(DIRECTOR,'SpawnInterval')==0.75 and get(DIRECTOR,'BreakSeconds')==10
            RIFLE=next(w for w in get(PLAYER,'Owned Weapons') if 'Rifle' in w.get_class().get_name())
            invoke(get(PLAYER,'Current Weapon'),'Deactivate Weapon')
            invoke(RIFLE,'Activate Weapon',get(PLAYER,'Player Tag'))
            INITIALIZED=True
        hp=get(PLAYER,'Current HP');MIN_HP=min(MIN_HP,hp)
        if hp<=0:finish(False,'Player died');return
        wave=get(DIRECTOR,'WaveIndex');WAVES.setdefault(wave,round(time.monotonic()-START,2))
        for p in unreal.GameplayStatics.get_all_actors_of_class(WORLD,BULLET_CLASS):PROJECTILES.add(p.get_name())
        NAV_FAILURE=NAV_FAILURE or get(DIRECTOR,'AnyNavigationFailure')
        if wave>=4:
            finish(get(DIRECTOR,'DeathNotifications')==24 and not NAV_FAILURE,'Three default waves completed through rifle projectiles');return
        targets=[e for e in get(DIRECTOR,'ActiveEnemies') if PC.line_of_sight_to(e,unreal.Vector(0,0,0),False)]
        if not targets:invoke(RIFLE,'Stop Firing');return
        target=min(targets,key=lambda e:e.get_actor_location().distance(PLAYER.get_actor_location()))
        camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0)
        PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),target.get_actor_location()))
        if not get(RIFLE,'Is Firing'):invoke(RIFLE,'Start Firing')
    except Exception:
        (QUEUE/'combat-playthrough-error.txt').write_text(traceback.format_exc())
        unreal.unregister_slate_post_tick_callback(PLAYTHROUGH_HANDLE)

if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/GroupB/Testing/L_GroupB_CombatRing')
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
PLAYTHROUGH_HANDLE=unreal.register_slate_post_tick_callback(tick)

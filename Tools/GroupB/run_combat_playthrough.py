"""Default three-wave pistol -> earned tokens -> terminal rifle playthrough.

Automated aim, real projectiles, default HP/timings. No fixture currency,
direct damage, invulnerability or teleporting. Only built-in editor plugins.
"""
import json
import pathlib
import time
import traceback
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
QUEUE=ROOT/'Saved/GroupB';QUEUE.mkdir(parents=True,exist_ok=True)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
for filename in ['combat-three-wave-playthrough.json','combat-playthrough-error.txt']:
    (QUEUE/filename).unlink(missing_ok=True)
START=time.monotonic();INITIALIZED=False
MIN_HP=100000;PROJECTILES=set();WAVES={};NAV_FAILURE=False
RELOAD_SECONDS=0
NEXT_SHOT=0;STOP_SHOT=0;FIRING=None;PURCHASE=None;PISTOL_SHOTS=0;RIFLE_SHOTS=0

def get(obj,name):return obj.get_editor_property(name)
def invoke(obj,name,*args):return obj.call_method(name,args)
def bp(path):return unreal.load_class(None,path+'.'+path.rsplit('/',1)[-1]+'_C')
DIRECTOR_CLASS=bp('/Game/GroupB/Waves/BP_WaveDirector')
BULLET_CLASS=bp('/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase')

def finish(passed,reason):
    if FIRING:invoke(FIRING,'Stop Firing')
    report=dict(passed=passed,reason=reason,automated_aim=True,human_playtest=False,
                invulnerability=False,direct_damage_calls=False,fixture_currency=False,
                teleports=False,default_timings=True,initial_weapon='Pistol',purchase=PURCHASE,
                elapsed_seconds=time.monotonic()-START,min_player_hp=MIN_HP,
                spawned_projectiles=len(PROJECTILES),pistol_trigger_presses=PISTOL_SHOTS,
                rifle_trigger_presses=RIFLE_SHOTS,wave_entry_seconds=WAVES,
                reload_exposure_seconds=RELOAD_SECONDS,
                successful_shots={w.get_class().get_name():get(w,'FiredShotCount') for w in get(PLAYER,'Owned Weapons')} if INITIALIZED else {},
                deaths=get(DIRECTOR,'DeathNotifications') if INITIALIZED else 0,
                tokens_earned=get(PC,'TokensEarned') if INITIALIZED else 0,
                final_balance=get(WALLET,'Balance') if INITIALIZED else 0,
                navigation_failure=NAV_FAILURE)
    (QUEUE/'combat-three-wave-playthrough.json').write_text(json.dumps(report,indent=2))
    if INITIALIZED:unreal.SystemLibrary.execute_console_command(WORLD,'Shot showui filename='+str(QUEUE/'combat-three-wave.png')+' -nosuffix')
    unreal.unregister_slate_post_tick_callback(PLAYTHROUGH_HANDLE)

def tick(dt):
    global INITIALIZED,WORLD,PLAYER,PC,DIRECTOR,WALLET,MIN_HP,NAV_FAILURE
    global NEXT_SHOT,STOP_SHOT,FIRING,PURCHASE,PISTOL_SHOTS,RIFLE_SHOTS,RELOAD_SECONDS
    try:
        now=time.monotonic()
        if now-START>300:finish(False,'Three-wave playthrough exceeded five minutes');return
        WORLD=unreal.EditorLevelLibrary.get_game_world()
        if WORLD is None:return
        if not INITIALIZED:
            PLAYER=unreal.GameplayStatics.get_player_character(WORLD,0)
            DIRECTOR=unreal.GameplayStatics.get_actor_of_class(WORLD,DIRECTOR_CLASS)
            if not PLAYER or not DIRECTOR or not get(PLAYER,'CombatStarted'):return
            PC=unreal.GameplayStatics.get_player_controller(WORLD,0);WALLET=get(PC,'Wallet')
            assert not get(PLAYER,'GodMode') and get(WALLET,'Balance')==0
            assert get(DIRECTOR,'MaxWaveEnemies')==40 and get(DIRECTOR,'BreakSeconds')==10
            assert len(get(PLAYER,'Owned Weapons'))==1 and 'Pistol' in get(PLAYER,'Current Weapon').get_class().get_name()
            INITIALIZED=True
        hp=get(PLAYER,'Current HP');MIN_HP=min(MIN_HP,hp)
        if get(get(PLAYER,'Current Weapon'),'Reloading'):RELOAD_SECONDS+=dt
        if hp<=0:finish(False,'Player died');return
        wave=get(DIRECTOR,'WaveIndex');WAVES.setdefault(wave,round(now-START,2))
        for p in unreal.GameplayStatics.get_all_actors_of_class(WORLD,BULLET_CLASS):PROJECTILES.add(p.get_name())
        NAV_FAILURE=NAV_FAILURE or get(DIRECTOR,'AnyNavigationFailure')
        if FIRING and now>=STOP_SHOT:invoke(FIRING,'Stop Firing');FIRING=None
        if PURCHASE is None and get(WALLET,'Balance')>=150 and invoke(PC,'CanUseShop'):
            if FIRING:invoke(FIRING,'Stop Firing');FIRING=None
            before=get(WALLET,'Balance');invoke(PC,'TryPurchaseRifle')
            assert len(get(PLAYER,'Owned Weapons'))==2 and get(WALLET,'Balance')==before-150
            assert 'Rifle' in get(PLAYER,'Current Weapon').get_class().get_name()
            PURCHASE=dict(seconds=round(now-START,2),wave=wave,balance_before=before,cost=150,via='validated controller terminal interaction')
        if wave>=4:
            ok=get(DIRECTOR,'DeathNotifications')==24 and not NAV_FAILURE and PURCHASE is not None and RIFLE_SHOTS>0
            finish(ok,'Three default waves: pistol kills, earned currency and purchased rifle');return
        targets=[e for e in get(DIRECTOR,'ActiveEnemies') if PC.line_of_sight_to(e,unreal.Vector(0,0,0),False)]
        if not targets:return
        target=min(targets,key=lambda e:e.get_actor_location().distance(PLAYER.get_actor_location()))
        camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0)
        PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),target.get_actor_location()))
        if FIRING is None and now>=NEXT_SHOT:
            weapon=get(PLAYER,'Current Weapon');invoke(weapon,'Start Firing');FIRING=weapon
            NEXT_SHOT=now+float(get(weapon,'SemiInterval') if get(weapon,'FireMode')==0 else get(weapon,'AutoInterval'))+0.02;STOP_SHOT=now+0.04
            if 'Pistol' in weapon.get_class().get_name():PISTOL_SHOTS+=1
            else:RIFLE_SHOTS+=1
    except Exception:
        (QUEUE/'combat-playthrough-error.txt').write_text(traceback.format_exc())
        if FIRING:invoke(FIRING,'Stop Firing')
        unreal.unregister_slate_post_tick_callback(PLAYTHROUGH_HANDLE)

if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/GroupB/Testing/L_GroupB_CombatRing')
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
PLAYTHROUGH_HANDLE=unreal.register_slate_post_tick_callback(tick)

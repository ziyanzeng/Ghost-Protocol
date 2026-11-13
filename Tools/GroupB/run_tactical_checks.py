"""PIE assertions for four-role observation, actual projectiles and menu integration."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='tactical';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
MAP='/Game/GroupC/Testing/L_ShopTest';SHIELD=BASE+'/Enemies/BP_RiotShield';GOAL=BASE+'/AI/BP_TacticalGoal';COVER=BASE+'/AI/BP_TacticalCoverPoint'
def tactical_fixture():
    refresh();move_player();put(PLAYER,'GodMode',True);call(DIRECTOR,'ResetRun');put(DIRECTOR,'Running',True);put(DIRECTOR,'WaveIndex',1);put(DIRECTOR,'Phase',1);put(DIRECTOR,'ObservationReady',True)
    for a in actors('/Game/Variant_Shooter/Blueprints/Pickups/Projectiles/BP_ShooterProjectileBase'):a.destroy_actor()
    for w in prop(PLAYER,'Owned Weapons'):call(w,'AbortFiring');call(w,'ReleaseTrigger');unreal.SystemLibrary.clear_timer(w,'CompleteReload');put(w,'Reloading',False)
def tactical_spawn(kind,xyz):
    e=spawn(kind,xyz);assert e,'Fixture spawn blocked: '+str((kind,xyz));call(e,'TacticalInitialize');call(e,'ActivateEnemy');return e
def freeze(e):
    e.get_controller().brain_component.stop_logic('deterministic projectile fixture');e.character_movement.disable_movement();e.set_actor_tick_enabled(False);put(e,'NextReactionAt',100000)
def fire_at(position):
    camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0);PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),position))
    w=prop(PLAYER,'Current Weapon');call(w,'ReleaseTrigger');call(w,'PressTrigger');return w

def tactical_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(DIRECTOR,'ObservationReady'):break
        if time.monotonic()-STARTED>15:raise AssertionError('Observation batch not ready')
        yield .2
    enemies={prop(e,'Kind'):e for e in live()};initial={k:e.get_actor_location() for k,e in enemies.items()}
    record('exactly one of each role; no pending wave budget',set(enemies)=={0,1,2,3} and len(live())==4 and prop(DIRECTOR,'PendingSpawns')==0)
    record('teammate HUD and observation title active',prop(PC,'GameplayHUD').is_in_viewport() and 'TACTICAL' in str(prop(prop(PC,'GameplayHUD'),'WaveText').get_text()))
    record('demo starts invulnerable with one pistol and 150 test tokens',prop(PLAYER,'GodMode') and len(prop(PLAYER,'Owned Weapons'))==1 and prop(prop(PC,'Wallet'),'Balance')==150)
    key('I');yield .05;key('I',False);record('I can disable observation invulnerability',not prop(PLAYER,'GodMode'));put(PLAYER,'GodMode',True)
    yield 9
    record('Basic fires rifle bursts',prop(enemies[0],'ShotCount')>=3,shots=prop(enemies[0],'ShotCount'))
    record('Fast moves behind the original player heading',(enemies[1].get_actor_location()-PLAYER.get_actor_location()).dot(PLAYER.get_actor_forward_vector())<0,location=str(enemies[1].get_actor_location()),state=prop(enemies[1],'DebugState'))
    record('Sniper remains elevated and fires from the high point',enemies[3].get_actor_location().z>600 and prop(enemies[3],'ShotCount')>0,shots=prop(enemies[3],'ShotCount'),state=prop(enemies[3],'DebugState'))
    record('four-role demo does not advance waves or add enemies',len(live())==4 and prop(DIRECTOR,'WaveIndex')==1)
    # Tank: independently test normal speed, detection deployment and bounded shield mode.
    tactical_fixture();move_player((4500,0,100));e=tactical_spawn(2,(4500,800,184));record('Tank normal speed matches Basic',prop(e,'MoveSpeed')==300 and prop(e,'Health')==300)
    yield .3;shield=prop(e,'ShieldActor');record('visible player deploys separate 150 HP shield and slows Tank',bool(shield) and prop(shield,'ShieldHealth')==150 and e.character_movement.max_walk_speed==140)
    freeze(e);e.set_actor_rotation(unreal.Rotator(pitch=0,yaw=-90,roll=0),False);yield .1
    body=prop(e,'Health');shealth=prop(shield,'ShieldHealth');w=fire_at(shield.get_actor_location());yield .4;call(w,'ReleaseTrigger')
    record('real front projectile damages shield only',prop(shield,'ShieldHealth')==shealth-25 and prop(e,'Health')==body,shield=prop(shield,'ShieldHealth'),body=prop(e,'Health'))
    move_player((4500,1500,100));yield .15;w=fire_at(prop(e,'TorsoHit').get_world_location());yield .4;call(w,'ReleaseTrigger')
    record('real rear projectile bypasses shield and damages Tank body',prop(e,'Health')==body-25 and prop(shield,'ShieldHealth')==shealth-25,shield=prop(shield,'ShieldHealth'),body=prop(e,'Health'))
    hit(shield,200);yield .05;record('shield breaks without killing Tank',prop(shield,'Broken') and prop(e,'ShieldBroken') and prop(e,'Health')>0 and not shield.get_actor_enable_collision())
    hit(e);yield .05;record('Tank death removes shield and goal collision immediately',prop(e,'Dead') and not e.get_actor_enable_collision() and len(actors(SHIELD))==0 and len(actors(GOAL))==0)
    # Knife windup permits a dodge; pistol used outside knife range.
    tactical_fixture();e=tactical_spawn(1,(3000,140,68));put(e,'NextPlanAt',100000);put(e,'TacticalMoving',False);put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP');yield .2
    record('Fast chooses knife without contact damage',prop(e,'TacticalMelee') and prop(e,'AttackState')==1 and prop(PLAYER,'Current HP')==hp)
    move_player((3500,0,100));yield .45;record('knife misses dodge and remains in recovery',prop(PLAYER,'Current HP')==hp and prop(e,'AttackState')==4 and e.get_velocity().length()<1)
    yield 1.25;record('Fast switches to pistol outside point blank',not prop(e,'TacticalMelee') and prop(e,'AttackState') in [2,3,4],state=prop(e,'AttackState'));put(PLAYER,'GodMode',True)
    # Locked sniper ray must not follow lateral movement.
    tactical_fixture();e=tactical_spawn(3,(3000,-1800,96));put(PLAYER,'GodMode',False);hp=prop(PLAYER,'Current HP')
    for _ in range(30):
        if prop(e,'AttackState')==3:break
        yield .05
    origin=prop(e,'ShotOrigin');direction=prop(e,'ShotDirection');move_player((3500,0,100));yield .35
    record('sniper lock vector remains unchanged while player dodges',prop(e,'AttackState')==3 and (prop(e,'ShotDirection')-direction).length()<1e-6)
    yield .8;record('locked sniper shot misses lateral dodge',prop(e,'ShotCount')==1 and prop(PLAYER,'Current HP')==hp);put(PLAYER,'GodMode',True)
    # Forced policies validate each branch; production chooses once per cooldown.
    tactical_fixture();e=tactical_spawn(0,(1900,1100,96));put(e,'ReactionPolicy',1);yield .1;hit(e,1);yield .1
    record('hurt cover policy finds reachable occluded waypoint',prop(e,'LastReaction')=='SEEK COVER' and prop(e,'ChosenCover') is not None and prop(e,'TacticalMoving'),reaction=prop(e,'LastReaction'),goal=str(prop(e,'MoveGoal')))
    before=e.get_actor_location();yield 1;record('cover decision results in actual movement',(e.get_actor_location()-before).length()>50)
    put(e,'ReactionPolicy',0);put(e,'NextReactionAt',0);hit(e,1);yield .1;record('hurt return-fire policy interrupts cover move',prop(e,'LastReaction')=='RETURN FIRE' and not prop(e,'TacticalMoving'))
    # Kill ledger and no automatic replacement, plus Enter resets all helper actors.
    call(DIRECTOR,'StartRun',PLAYER);yield .8
    wallet=prop(PC,'Wallet');start_balance=prop(wallet,'Balance');before=prop(DIRECTOR,'DeathNotifications')
    for e in list(live()):hit(e);hit(e)
    yield 2
    record('four deaths pay each reward once and do not respawn',len(live())==0 and prop(DIRECTOR,'DeathNotifications')==before+4 and prop(wallet,'Balance')==start_balance+75 and prop(DIRECTOR,'WaveIndex')==1 and prop(DIRECTOR,'PendingSpawns')==0)
    record('all helper actors cleaned after four deaths',len(actors(SHIELD))==0 and len(actors(GOAL))==0)
    key('Enter');yield .1;key('Enter',False);yield 1;refresh()
    record('Enter restores exactly four roles, fresh wallet, one pistol and invulnerability',len(live())==4 and prop(prop(PC,'Wallet'),'Balance')==150 and len(prop(PLAYER,'Owned Weapons'))==1 and prop(PLAYER,'GodMode') and len(actors(GOAL))==4)
    # Actual shop / Settings input coexist with observation gameplay.
    key('E');yield .1;key('E',False);yield .1;menu=prop(PC,'ActiveShopMenu');record('E opens teammate shop in observation mode',bool(menu) and menu.is_in_viewport())
    row=next(x for x in prop(menu,'ItemList').get_all_children() if str(prop(x,'ItemId'))=='Rifle');prop(prop(row,'BuyButton'),'on_clicked').broadcast();yield .1
    w=prop(PLAYER,'Current Weapon');record('demo tokens buy and equip rifle through shop transaction','Rifle' in w.get_class().get_name() and prop(prop(PC,'Wallet'),'Balance')==0)
    before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .3;key('LeftMouseButton',False);record('shop blocks firing newly purchased rifle',prop(w,'FiredShotCount')==before)
    call(PC,'ToggleSettings');yield .1;call(PC,'ToggleSettings');yield .1;record('shop to Settings resumes correct cursor/look ownership',not prop(PC,'ActiveShopMenu') and not PC.is_look_input_ignored() and not prop(PC,'bShowMouseCursor'))
    put(PLAYER,'GodMode',False);hit(PLAYER);yield .2;record('player death stops every tactical attacker and clears shields/goals',not prop(DIRECTOR,'Running') and all(prop(e,'Stopped') for e in live()) and len(actors(SHIELD))==0 and len(actors(GOAL))==0)
TEST_ITER=tactical_checks();TEST_DUE=0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

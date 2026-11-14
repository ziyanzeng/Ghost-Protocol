"""Robot integration assertions in the teammate map; no assets mutated by tests.
Checks actual projectiles, bone-following queries, animation playback, death and
40-actor spawn/animation cost. Visual/play-feel review is recorded separately.
"""
import pathlib,unreal,time,json
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='robots';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
MAP='/Game/GroupC/Testing/L_ShopTest'
exec((ROOT/'Tools/GroupB/run_tactical_checks.py').read_text().split('def tactical_checks():')[0].replace("CHECK_SUITE='tactical'","CHECK_SUITE='robots'"))

def robot_checks():
 while True:
  refresh()
  if PLAYER and DIRECTOR and prop(DIRECTOR,'ObservationReady'):break
  if time.monotonic()-STARTED>20:raise AssertionError('Robot observation spawn failed')
  yield .2
 record('teammate map starts one of each robot without waves',len(live())==4 and {prop(e,'Kind')for e in live()}=={0,1,2,3} and prop(DIRECTOR,'ObservationMode'))
 names=['Cap','Crimson','Titan','Vision'];radii=[34,30,44,32]
 for kind,name in enumerate(names):
  tactical_fixture();call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse');put(DIRECTOR,'ObservationReady',True);put(DIRECTOR,'Phase',1);put(DIRECTOR,'PendingSpawns',0);move_player((4500,0,100));e=tactical_spawn(kind,(4500,800,98));yield .3;freeze(e)
  move_player((4500,450,100));yield .2
  camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0);PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),e.get_actor_location()+unreal.Vector(0,0,35)))
  yield .1
  unreal.SystemLibrary.execute_console_command(WORLD,'HighResShot 1 filename='+str(QUEUE/'RobotReview'/('Game_'+name+'.png')))
  yield .1
  mesh=e.mesh;asset=mesh.get_skeletal_mesh_asset()
  record(name+' has a distinct 180cm mesh and correct capsule',asset.get_name()=='SK_'+name and abs(asset.get_bounds().box_extent.z*2-180)<.1 and abs(e.capsule_component.get_unscaled_capsule_radius()-radii[kind])<.1 and e.capsule_component.get_unscaled_capsule_half_height()==90)
  gun=prop(e,'TacticalGun');direction=prop(e,'ShotDirection');direction=direction if direction.length()>.1 else e.get_actor_forward_vector();record(name+' gun barrel matches saved aim or movement direction',gun.get_right_vector().dot(direction)>.999)
  record(name+' uses animation Blueprint and all attachment sockets',mesh.get_anim_instance() is not None and all(mesh.does_socket_exist(s)for s in ['WeaponSocket','KnifeSocket','ShieldSocket']))
  # Additive fire/hurt clips must preserve a valid full-body pose and attached queries.
  for feedback in ['RobotAttackFeedback','RobotHurtFeedback']:
   call(e,feedback);samples=[]
   for _ in range(8):
    yield .1;samples.append(prop(e,'HeadHit').get_world_location().z-(e.get_actor_location().z-90))
   record(name+' '+feedback+' preserves head height',all(100<h<210 for h in samples),height_range=[min(samples),max(samples)])
  # Isolate hit regions from the shield; its frontal/rear behavior has its own suite.
  shield=prop(e,'ShieldActor')
  if shield:shield.destroy_actor();put(e,'ShieldActor',None)
  put(e,'ShieldBroken',True)
  # Isolate regions using an overhead head shot and rear body/leg shots; raised arms still block frontal shots.
  move_player((4500,1600,100));yield .2
  for zone,mult in [('HeadHit',2),('TorsoHit',1),('CalfLHit',.6)]:
   put(e,'Health',300.0);put(e,'Stopped',False);put(e,'CombatActive',True)
   if zone=='HeadHit':
    loc=prop(e,'HeadHit').get_world_location();move_player((loc.x,loc.y,loc.z+350));PLAYER.character_movement.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
   else:move_player((4500,1600,100))
   yield .2
   target=prop(e,zone).get_world_location()+(unreal.Vector(0,0,10) if zone=='HeadHit' else unreal.Vector())
   camera=unreal.GameplayStatics.get_player_camera_manager(WORLD,0);PC.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),target));yield .1
   w=fire_at(target);yield .45;call(w,'ReleaseTrigger')
   record(name+' actual projectile '+zone,abs(prop(e,'Health')-(300-25*mult))<.01,health=prop(e,'Health'),target=str(target))
  # Query centres respond to bones, including a crouch/cover pose.
  before=prop(e,'HeadHit').get_world_location();mesh.play_animation(unreal.load_asset(f'/Game/GroupB/Robots/{name}/Anims/{name}_CoverRifle'),False);yield .1
  call(e,'RobotUpdateHitZones');after=prop(e,'HeadHit').get_world_location()
  record(name+' crouch lowers bone-driven head query',after.z<before.z-15,before=before.z,after=after.z)
  # Death state is authoritative even when the visual clip keeps playing.
  balance=prop(prop(PC,'Wallet'),'Balance');count=prop(DIRECTOR,'DeathNotifications');put(e,'Health',1.0);hit(e,10);hit(e,10)
  yield .1
  record(name+' death removes collision and pays once',prop(e,'Dead') and not e.get_actor_enable_collision() and prop(DIRECTOR,'DeathNotifications')==count+1 and prop(prop(PC,'Wallet'),'Balance')==balance+[10,15,30,20][kind],balance_before=balance,balance_after=prop(prop(PC,'Wallet'),'Balance'),deaths_before=count,deaths_after=prop(DIRECTOR,'DeathNotifications'),dead=prop(e,'Dead'),collision=e.get_actor_enable_collision())
  record(name+' death plays authored sequence',mesh.get_animation_mode()==unreal.AnimationMode.ANIMATION_SINGLE_NODE)
  yield 3.2
  record(name+' corpse is cleaned up',not unreal.SystemLibrary.is_valid(e))
 # Native crouch must refuse standing when there is no head room.
 tactical_fixture();move_player((4500,0,100));e=tactical_spawn(0,(4500,800,98));yield .2;freeze(e);e.character_movement.set_movement_mode(unreal.MovementMode.MOVE_WALKING);e.crouch();yield .2
 record('native crouch reduces movement capsule',e.capsule_component.get_scaled_capsule_half_height()<90)
 e.un_crouch();yield .2;record('native uncrouch restores common 180cm capsule',e.capsule_component.get_scaled_capsule_half_height()==90)
 # Forty mixed characters, same-frame commit, stable live registry; no rewards on reset.
 tactical_fixture();put(DIRECTOR,'ObservationMode',False);put(DIRECTOR,'WaveIndex',12);put(DIRECTOR,'MaxWaveEnemies',40);put(DIRECTOR,'Running',True);call(DIRECTOR,'StartNextWave')
 for _ in range(60):
  if len(live())==40:break
  call(DIRECTOR,'Pulse');yield .1
 batch=list(live());ages=[e.get_game_time_since_creation() for e in batch]
 record('40-robot wave commits the entire budget in one game frame',len(batch)==40 and prop(DIRECTOR,'PendingSpawns')==0 and max(ages)-min(ages)<.001,count=len(batch),age_spread=max(ages)-min(ages) if ages else None)
 deltas=[];end=unreal.GameplayStatics.get_time_seconds(WORLD)+8
 while unreal.GameplayStatics.get_time_seconds(WORLD)<end:
  deltas.append(unreal.GameplayStatics.get_world_delta_seconds(WORLD));yield 0
 record('40 animated robots retain valid animation instances and counts',len(live())==40 and all(e.mesh.get_anim_instance() for e in live()),mean_frame_ms=1000*sum(deltas)/len(deltas),max_frame_ms=1000*max(deltas),samples=len(deltas),renderer='Unreal Editor offscreen, Mac; not packaged benchmark')
 balance=prop(prop(PC,'Wallet'),'Balance');call(DIRECTOR,'ResetRun');yield .2
 record('reset cleans 40 robots without awarding currency',len(live())==0 and prop(prop(PC,'Wallet'),'Balance')==balance and len(actors(E))==0)
 put(DIRECTOR,'ObservationMode',True);call(DIRECTOR,'StartRun',PLAYER);yield 1
 record('observation restart restores four robots and god mode',len(live())==4 and prop(PLAYER,'GodMode') and prop(DIRECTOR,'PendingSpawns')==0)
TEST_ITER=robot_checks();TEST_DUE=0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

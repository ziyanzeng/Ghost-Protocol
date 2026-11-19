"""Tank navigation and animation load with the revised common-height capsules."""
import pathlib,unreal,time
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='robot-stress';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
def stress_checks():
 while True:
  refresh()
  if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
  yield .2
 reset();put(DIRECTOR,'BaseCount',40);put(DIRECTOR,'CountIncrement',0);put(DIRECTOR,'WaveIndex',3)
 for role in ['Basic','Fast','Shooter']:put(DIRECTOR,role+'Weight',0)
 put(DIRECTOR,'TankWeight',1);call(DIRECTOR,'StartNextWave');start=time.monotonic();call(DIRECTOR,'TrySpawn');spawn_ms=1000*(time.monotonic()-start)
 batch=list(live());positions=[e.get_actor_location() for e in batch]
 record('forty Titan robots commit together with matching navigation data',len(batch)==40 and all(prop(e,'Kind')==2 for e in batch) and prop(DIRECTOR,'PendingSpawns')==0 and prop(prop(DIRECTOR,'TankNav'),'agent_radius')==44,spawn_ms=spawn_ms)
 radii=[e.capsule_component.get_scaled_capsule_radius() for e in batch]
 clear=all((positions[i]-positions[j]).length()>=radii[i]+radii[j] for i in range(len(batch)) for j in range(i))
 record('all Tank spawn capsules have pairwise clearance',clear)
 frames=[];end=unreal.GameplayStatics.get_time_seconds(WORLD)+8
 while unreal.GameplayStatics.get_time_seconds(WORLD)<end:
  frames.append(unreal.GameplayStatics.get_world_delta_seconds(WORLD));yield 0
 record('forty Tanks preserve animation and live registry',len(live())==40 and all(e.mesh.get_anim_instance() for e in batch),mean_frame_ms=1000*sum(frames)/len(frames),max_frame_ms=1000*max(frames),samples=len(frames),renderer='Mac Unreal Editor offscreen, not packaged benchmark')
 record('Tank navigation has no persistent failure or floor penetration',all(not prop(e,'NavigationFailure') and e.get_actor_location().z>80 for e in batch))
 record('Tank movement uses navigation and actually advances',any((e.get_actor_location()-positions[i]).length()>100 for i,e in enumerate(batch)))
 call(DIRECTOR,'ResetRun');yield .2
 record('stress reset removes every Tank and helper actor',not live() and not actors(E) and not actors(BASE+'/Enemies/BP_RiotShield') and not actors(BASE+'/AI/BP_TacticalGoal'))
TEST_ITER=stress_checks();TEST_DUE=0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

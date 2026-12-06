"""Real map navigation and atomic 40+40 / 40+40+40 lifecycle fixture.

Uses baked map navigation and actual spawning. Enemies are frozen after spawn
and cleared with explicit test damage. This is not normal combat acceptance.
"""
import json,time,traceback
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/team-navigation-checks.json';OUT.unlink(missing_ok=True)
class TeamNavigationCheck:
 def __init__(self):
  self.started=time.monotonic();self.results=[];self.actions=None;self.due=1
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
  assert self.levels.load_level('/Game/FirstPerson/Lvl_AlphaPrototype')
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def prop(self,name):return self.director.get_editor_property(name)
 def put(self,name,value):self.director.set_editor_property(name,value)
 def live(self):return list(self.prop('ActiveEnemies'))
 def ammo(self):return [self.weapon.get_editor_property('Magazine Ammo'),self.weapon.get_editor_property('Reserve Ammo')]
 def freeze(self,enemy):
  enemy.set_actor_tick_enabled(False);enemy.character_movement.disable_movement()
  controller=enemy.get_controller()
  if controller and controller.brain_component:controller.brain_component.stop_logic('Navigation fixture freezes movement after actual spawn')
 def path(self,nav,start,end):
  result=unreal.NavigationSystemV1.find_path_to_location_synchronously(self.world,start,end,nav)
  return bool(result and result.is_valid() and not result.is_partial())
 def cases(self):
  self.player.call_method('InitializeAlphaRun')
  self.wallet=self.controller.player_state
  pistol=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C')
  self.player.call_method('GrantComponentWeapon',(pistol,));self.weapon=self.player.get_editor_property('Active Weapon Component')
  standard=self.prop('StandardNav');tank=self.prop('TankNav')
  self.check('saved map binds distinct Standard and Tank navigation',standard is not None and tank is not None and standard!=tank and standard.get_editor_property('agent_radius')==34 and tank.get_editor_property('agent_radius')==44,dict(standard=str(standard),tank=str(tank),navs=[dict(name=n.get_name(),radius=n.get_editor_property('agent_radius')) for n in unreal.GameplayStatics.get_all_actors_of_class(self.world,unreal.RecastNavMesh)]))
  for nav,label in [(standard,'Standard'),(tank,'Tank')]:
   center=unreal.NavigationSystemV1.project_point_to_navigation(self.world,unreal.Vector(0,0,210),nav,None,unreal.Vector(100,100,400))
   self.check(f'{label} central source platform is navigable',center is not None,str(center))
   for x,y in [(1350,1350),(-1350,1350),(-1350,-1350),(1350,-1350)]:
    target=unreal.NavigationSystemV1.project_point_to_navigation(self.world,unreal.Vector(x,y,210),nav,None,unreal.Vector(100,100,400))
    valid=target is not None and self.path(nav,center,target) and self.path(nav,target,center)
    self.check(f'{label} routes connect center and room {x},{y} in both directions',valid,str(target))
  # Drive real batch preparation/spawn, retaining normal six-second warnings.
  for stage,batches in [(8,2),(12,3)]:
   self.director.call_method('ResetRun');self.wallet.call_method('ResetWallet');self.player.call_method('InitializeAlphaRun')
   self.player.set_editor_property('DamageLevel',2);self.player.call_method('RecalculateAlphaAttributes')
   self.put('Player',self.player);self.put('AlphaWallet',self.wallet);self.put('RunId',stage);self.put('RewardRunId',stage)
   self.put('Running',True);self.put('WaveIndex',stage-1);self.put('Phase',2)
   self.director.call_method('StartNextWave');previous=None
   for batch in range(1,batches+1):
    deadline=time.monotonic()+15
    while self.prop('Phase')!=1:
     self.director.call_method('Pulse')
     if self.prop('Phase')==1:break
     if not self.prop('Running') or time.monotonic()>deadline:
      raise AssertionError(f'Stage {stage}.{batch} failed to spawn: phase={self.prop("Phase")} issue={self.prop("LastBatchIssue")} failure={self.prop("FailureReason")}')
     yield .1
    enemies=self.live()
    for enemy in enemies:self.freeze(enemy)
    self.check(f'actual batch {stage}.{batch} commits exactly forty living enemies',len(enemies)==40 and self.prop('PendingSpawns')==0 and self.prop('BatchIndex')==batch,dict(alive=len(enemies),batch=self.prop('BatchIndex'),pending=self.prop('PendingSpawns')))
    self.check(f'actual batch {stage}.{batch} uses complete matching-agent paths',all(self.path(tank if e.get_editor_property('Kind')==2 else standard,e.get_actor_location(),self.player.get_actor_location()) for e in enemies))
    if previous:
     current=[self.wallet.get_editor_property('Balance'),self.ammo(),self.player.get_editor_property('DamageLevel'),self.player.get_editor_property('Current HP')]
     self.check(f'batch {stage}.{batch} preserves currency ammunition growth and health',current==previous,current)
    self.check(f'capacity remains capped in batch {stage}.{batch}',len(enemies)<=40 and self.prop('MaxWaveEnemies')==40,len(enemies))
    before=self.ammo();balance=self.wallet.get_editor_property('Balance');reward=sum([30,35,60,45][e.get_editor_property('Kind')] for e in enemies)
    for enemy in enemies:unreal.GameplayStatics.apply_damage(enemy,999999,self.controller,self.player,None)
    self.director.call_method('Pulse')
    self.check(f'forty confirmed deaths settle once in batch {stage}.{batch}',self.ammo()==[before[0],before[1]+400] and self.wallet.get_editor_property('Balance')==balance+reward,[self.ammo(),self.wallet.get_editor_property('Balance')-balance])
    previous=[self.wallet.get_editor_property('Balance'),self.ammo(),self.player.get_editor_property('DamageLevel'),self.player.get_editor_property('Current HP')]
    if batch<batches:
     self.check(f'actual batch {stage}.{batch} does not clear its stage',self.prop('Phase')==4 and self.prop('StageClearEvents')==0 and self.prop('WaveIndex')==stage,[self.prop('Phase'),self.prop('StageClearEvents')])
     warning_started=time.monotonic();yield 5.5;self.director.call_method('Pulse')
     self.check(f'actual warning {stage}.{batch} persists before six seconds',self.prop('Phase')==4,self.prop('BatchWarningRemaining'))
     yield .6;self.director.call_method('Pulse')
     self.check(f'actual warning {stage}.{batch} advances after six seconds',self.prop('BatchIndex')==batch+1 and self.prop('Phase') in [3,1],time.monotonic()-warning_started)
    else:
     self.check(f'actual stage {stage} clears only after all {batches} batches',self.prop('Phase')==2 and self.prop('StageClearEvents')==1 and self.prop('BatchClearEvents')==batches,[self.prop('Phase'),self.prop('StageClearEvents'),self.prop('BatchClearEvents')])
   self.director.call_method('StopRun')
  OUT.write_text(json.dumps(dict(passed=True,fixture='Actual Alpha map, baked navigation, real atomic batches and wall-clock warnings; movement frozen after spawn and explicit test damage; not normal combat or economy acceptance',results=self.results),indent=2));self.cleanup()
 def cleanup(self):self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>90:raise TimeoutError('Team navigation fixture timed out')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world or unreal.GameplayStatics.get_time_seconds(world)<self.due:return
   if self.actions is None:
    self.world=world;self.player=unreal.GameplayStatics.get_player_pawn(world,0);self.controller=unreal.GameplayStatics.get_player_controller(world,0)
    self.director=unreal.GameplayStatics.get_actor_of_class(world,unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'))
    self.actions=self.cases()
   try:self.due=unreal.GameplayStatics.get_time_seconds(world)+next(self.actions)
   except StopIteration:pass
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()
team_navigation_check=TeamNavigationCheck()

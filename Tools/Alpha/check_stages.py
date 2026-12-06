"""PIE stage-rule and state-machine fixture, not a normal-input playthrough.

Roster/state tests explicitly drive clear conditions and elapsed game time.
Health checks use actual spawned Lyra enemies. No claim of 40-enemy navigation,
normal economy, real combat completion or player play-feel follows from this.
"""
import json
from pathlib import Path
import sys,time,traceback
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from rules import roster,batches,health
OUT=ROOT/'Saved/Alpha/stage-checks.json';OUT.unlink(missing_ok=True)
class StageCheck:
 def __init__(self):
  self.started=time.time();self.phase=0;self.results=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);self.actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.kind=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
  self.fixture=self.actors.spawn_actor_from_class(self.kind,unreal.Vector())
  self.fixture.set_actor_label('TemporaryAlphaStageFixture')
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,name,ok,actual):
  self.results.append(dict(check=name,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{name}: {actual}')
 def get(self,name):return self.director.get_editor_property(name)
 def set(self,name,value):self.director.set_editor_property(name,value)
 def pulse(self,elapsed):
  self.set('AlphaLastPulse',unreal.GameplayStatics.get_time_seconds(self.world)-elapsed);self.director.call_method('Pulse')
 def cleanup(self):
  self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
  self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
 def finish_cleanup(self,dt):
  if unreal.EditorLevelLibrary.get_game_world():return
  self.actors.destroy_actor(self.fixture);unreal.unregister_slate_post_tick_callback(self.cleanup_handle)
 def tick(self,dt):
  try:
   if time.time()-self.started>60:raise TimeoutError('Stage fixture timed out')
   self.world=unreal.EditorLevelLibrary.get_game_world()
   if not self.world or unreal.GameplayStatics.get_time_seconds(self.world)<1:return
   self.director=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(self.world,self.kind) if a.get_name()==self.fixture.get_name())
   player=unreal.GameplayStatics.get_player_pawn(self.world,0)
   self.set('Player',player);self.set('Running',True);self.set('RunId',123)
   self.check('Alpha child enables new lifecycle and forty cap',self.get('AlphaStages') and self.get('MaxWaveEnemies')==40,[self.get('AlphaStages'),self.get('MaxWaveEnemies')])
   for stage in range(1,31):
    for batch in range(1,batches(stage)+1):
     old=[self.get(n) for n in ['WaveIndex','BatchIndex','BatchCount','StageTheme','BatchTheme','BatchSize']]
     result=self.director.call_method('BuildAlphaRoster',(stage,batch))
     expected=roster(stage,batch)
     self.check(f'roster {stage}.{batch}',tuple(result[:4])==expected and result[4]==sum(expected) and result[6]==batches(stage),list(result))
     self.check(f'preview leaves live stage state {stage}.{batch}',old==[self.get(n) for n in ['WaveIndex','BatchIndex','BatchCount','StageTheme','BatchTheme','BatchSize']],old)
   # Real spawned enemies test fixed-point HP and base-derived damage/speed.
   for stage in [1,5,10,20,30]:
    self.set('WaveIndex',stage)
    enemies=[]
    for kind,x in enumerate([-540,-180,180,540]):
     enemy=self.director.call_method('SpawnKind',(kind,unreal.Vector(x,950,110)));assert enemy,(stage,kind)
     get=enemy.get_editor_property
     self.check(f'health stage {stage} role {kind}',get('Health')==health(kind,stage),get('Health'))
     damage=get('BaseDamage')*(1+.04*(stage-1));speed=get('BaseSpeed')*(1+.01*min(stage-1,20))
     self.check(f'damage and speed stage {stage} role {kind}',abs(get('Damage')-damage)<.01 and abs(get('MoveSpeed')-speed*(.9 if kind==2 else 1))<.01,[get('Damage'),get('MoveSpeed')])
     self.check(f'designed Alpha combat policy stage {stage} role {kind}',get('TacticalMode')==[False,False,True,True][kind] and get('AttackRange')==[160,160,180,10000][kind],[get('TacticalMode'),get('AttackRange')])
     goal=get('GoalActor');self.director.call_method('ApplyAlphaEnemyScaling',(enemy,))
     self.check(f'rescaling does not recreate tactical state stage {stage} role {kind}',get('GoalActor')==goal and get('Health')==health(kind,stage),str(goal))
     if kind==2:
      self.check(f'shield movement stage {stage}',abs(get('ShieldSpeed')-126*(1+.01*min(stage-1,20)))<.01,get('ShieldSpeed'))
      expected=150*(1+.08*min(stage-1,9)+.10*max(stage-10,0))
      enemy.call_method('TacticalDeployShield')
      shield=get('ShieldActor');actual=shield.get_editor_property('ShieldHealth') if shield else None
      self.check(f'actual Tank shield stage {stage}',actual is not None and abs(actual-expected)<.01,actual)
     enemy.call_method('StopEnemy');enemies.append(enemy)
    self.set('ActiveEnemies',[])
    for enemy in enemies:enemy.destroy_actor()
   self.check('fixture cleanup does not create death rewards',self.get('DeathNotifications')==0,self.get('DeathNotifications'))
   # Explicitly simulated batch completion; no combat or real forty-enemy claim.
   for stage in [1,8,12]:
    self.director.call_method('ResetRun');self.set('Running',True);self.set('Player',player);self.set('WaveIndex',stage-1);self.set('Phase',2)
    self.director.call_method('StartNextWave')
    self.check(f'stage {stage} begins exactly once',self.get('WaveIndex')==stage and self.get('StageStartEvents')==1,[self.get('WaveIndex'),self.get('StageStartEvents')])
    self.director.call_method('StartNextWave')
    self.check(f'repeated start rejected stage {stage}',self.get('StageStartEvents')==1,self.get('StageStartEvents'))
    for batch in range(1,batches(stage)+1):
     kinds=list(self.get('WaveKinds'));expected=roster(stage,batch)
     self.check(f'prepared batch {stage}.{batch}',len(kinds)==sum(expected) and tuple(kinds.count(k) for k in range(4))==expected and self.get('BatchIndex')==batch,[len(kinds),[kinds.count(k) for k in range(4)]])
     self.set('Phase',1);self.set('PendingSpawns',1);self.pulse(.1)
     self.check(f'pending enemy prevents clear {stage}.{batch}',self.get('Phase')==1,self.get('Phase'))
     self.set('PendingSpawns',0);self.pulse(.1)
     if batch<batches(stage):
      self.check(f'batch {stage}.{batch} warns without stage clear',self.get('Phase')==4 and self.get('StageClearEvents')==0 and abs(self.get('BatchWarningRemaining')-6)<.001,[self.get('Phase'),self.get('StageClearEvents'),self.get('BatchWarningRemaining')])
      self.pulse(5.8);self.check(f'warning has not expired {stage}.{batch}',self.get('Phase')==4,self.get('BatchWarningRemaining'))
      self.pulse(.3)
     else:self.check(f'stage {stage} clears only after final batch',self.get('Phase')==2 and self.get('StageClearEvents')==1 and self.get('BatchClearEvents')==batches(stage),[self.get('Phase'),self.get('StageClearEvents'),self.get('BatchClearEvents')])
    self.set('AlphaShopOpen',True);self.pulse(10)
    self.check(f'shop preserves player-controlled break stage {stage}',self.get('Phase')==2 and self.get('WaveIndex')==stage,[self.get('Phase'),self.get('WaveIndex')])
    self.director.call_method('RequestNextStage')
    self.check(f'open shop rejects next-stage request {stage}',self.get('WaveIndex')==stage,self.get('WaveIndex'))
    self.set('AlphaShopOpen',False);self.pulse(120)
    self.check(f'closed shop waits for confirmation beyond old deadline stage {stage}',self.get('Phase')==2 and self.get('WaveIndex')==stage,[self.get('Phase'),self.get('WaveIndex')])
    self.director.call_method('RequestNextStage')
    self.check(f'early next-stage request {stage}',self.get('WaveIndex')==stage+1 and self.get('StageStartEvents')==2,[self.get('WaveIndex'),self.get('StageStartEvents')])
   OUT.write_text(json.dumps(dict(fixture='Explicit roster queries and simulated clear/time state; real spawned scaling/shields; not combat or navigation acceptance',passed=True,results=self.results),indent=2));self.cleanup()
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()
stage_check=StageCheck()

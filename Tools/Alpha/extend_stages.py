"""One-time additive stage extension of the existing atomic wave director.

Preserves original nodes and legacy behavior behind AlphaStages. Runtime uses
ordinary Blueprint functions, source spawn reservation and death validation.
"""
import json
from pathlib import Path
import sys
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,param,signature,ACT,CHAR,SYS,GAME,MATH,ARRAY
from rules import roster
D='/Game/GroupB/Waves/BP_WaveDirector';AD='/Game/GroupB/Waves/BP_AlphaWaveDirector'
E='/Game/GroupB/Enemies/BP_EnemyBase';SHIELD='/Game/GroupB/Enemies/BP_RiotShield'
MOVE='/Script/Engine.CharacterMovementComponent'

def var(bp,name,typ='int',value=0,subtype='',container=''):
 run('var',bp,name=name,type=typ,default=str(value),subtype=subtype,container=container,category='Alpha | Stages')
def graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def add(g,a,b):return g.op('Add_IntInt',a,b)
def sub(g,a,b):return g.op('Subtract_IntInt',a,b)
def mul(g,a,b):return g.op('Multiply_IntInt',a,b)
def count(g,a):return g.pure(ARRAY,'Array_Length',TargetArray=a)
def item(g,a,i):return g.pure(ARRAY,'Array_Get',TargetArray=a,Index=i).out('Item')
def literal(g,v):return g.pure(SYS,'MakeLiteralInt',Value=v)
def loop(g,last,fn):
 p=g.bind(g.node('macro',name='ForLoop'),{'FirstIndex':0,'LastIndex':last});g.exec(p,inp='execute',out='LoopBody');fn(p.out('Index'));g.tail=[p.out('Completed')]
def save(bp):
 p=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');p.chmod(p.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False),bp

def prepend(bp,name,fn,flag=''):
 current=graph(bp,name);entry=next(n for n in current['nodes'] if n['node_class']=='K2Node_FunctionEntry')
 edge=next(e for e in entry['edges'] if e['pin']=='then' and e['direction']=='out')
 nodes=[dict(id='Alpha stage extension',kind='call',function=fn,x=-450,y=-250)]
 links=[[entry['id'],'then','Alpha stage extension','execute']]
 if flag:
  nodes.extend([dict(id='Use Alpha stages',kind='get',name=flag,x=-1100,y=-500),dict(id='Alpha or original lifecycle',kind='branch',x=-800,y=-300)])
  links=[[entry['id'],'then','Alpha or original lifecycle','execute'],['Use Alpha stages',flag,'Alpha or original lifecycle','Condition'],['Alpha or original lifecycle','then','Alpha stage extension','execute'],['Alpha or original lifecycle','else',edge['node'],edge['other_pin']]]
 else:links.append(['Alpha stage extension','then',edge['node'],edge['other_pin']])
 run('graph',bp,graph=name,clear=False,nodes=nodes,links=links)

def main():
 before=run('inspect',D);enemy_before=run('inspect',E)
 assert 'StartAlphaStage' not in [g['name'] for g in before['graphs']], 'Already migrated; preserve subsequent edits.'
 for n in ['BatchIndex','BatchCount','StageTheme','BatchTheme','BatchSize','RosterRow','StageStartEvents','StageClearEvents','BatchStartEvents','BatchClearEvents','RosterBatchCount','RosterStageTheme','RosterBatchTheme','RosterSize']:var(D,n)
 for n in ['AlphaStages','AlphaShopOpen']:var(D,n,'bool','false')
 for n,v in [('BatchWarningSeconds',6),('StageBreakSeconds',30),('AlphaLastPulse',0),('AlphaPulseDelta',0),('BatchWarningRemaining',0)]:var(D,n,'float',v)
 # Eleven documented rows: stages 1..7, then four themes with forty enemies.
 rows=[roster(s,1) for s in range(1,8)]+[roster(s,1) for s in range(8,12)]
 for i,n in enumerate(['Basic','Fast','Tank','Sniper']):var(D,'Roster'+n,'int','('+','.join(str(r[i]) for r in rows)+')',container='array')
 for n in ['StartAlphaStage','PrepareAlphaBatch','PulseAlphaStage','ResetAlphaStages','ClearAlphaBatch','RequestNextStage']:signature(D,n)
 signature(D,'BuildAlphaRoster',[param('Stage','int'),param('Batch','int')],[param(n,'int') for n in ['Basic','Fast','Tank','Sniper','Count','Theme','Batches']])
 signature(D,'ApplyAlphaEnemyScaling',[param('Enemy','object',cls(E))])
 for event in ['OnBatchStarted','OnBatchCleared']:signature(D,event,[param('Stage','int'),param('Batch','int'),param('Batches','int')],delegate=True)
 for n,v in [('AlphaBaseRangedDamage',6),('AlphaShieldHealth',150)]:var(E,n,'float',v)
 signature(E,'ApplyAlphaShieldHealth')
 for role,base in [('Basic',6),('Fast',8),('Tank',20),('Sniper',18)]:
  bp='/Game/GroupB/Enemies/Alpha/BP_AlphaEnemy'+role
  run('defaults',bp,props={'AlphaBaseRangedDamage':str(base)});save(bp)

 g=Graph(D,'BuildAlphaRoster')
 g.set('RosterBatchCount',g.pure(MATH,'SelectInt',A=1,B=g.pure(MATH,'SelectInt',A=2,B=3,bPickA=g.op('Less_IntInt',g.inp('Stage'),12)),bPickA=g.op('Less_IntInt',g.inp('Stage'),8)))
 g.set('RosterStageTheme',g.op('Percent_IntInt',g.op('Max',sub(g,g.inp('Stage'),4),0),4));g.set('RosterBatchTheme',g.get('RosterStageTheme'))
 g.if_(eq(g,g.op('Percent_IntInt',g.inp('Batch'),2),0),lambda:g.set('RosterBatchTheme',g.pure(MATH,'SelectInt',A=0,B=3,bPickA=eq(g,g.get('RosterStageTheme'),3))))
 g.set('RosterRow',g.pure(MATH,'SelectInt',A=sub(g,g.inp('Stage'),1),B=add(g,7,g.get('RosterBatchTheme')),bPickA=g.op('LessEqual_IntInt',g.inp('Stage'),7)))
 values={n:item(g,g.get('Roster'+n),g.get('RosterRow')) for n in ['Basic','Fast','Tank','Sniper']}
 total=add(g,add(g,values['Basic'],values['Fast']),add(g,values['Tank'],values['Sniper']))
 g.set('RosterSize',total);g.ret(**values,Count=g.get('RosterSize'),Theme=g.get('RosterBatchTheme'),Batches=g.get('RosterBatchCount'));g.build()

 g=Graph(D,'ResetAlphaStages')
 for n in ['BatchIndex','BatchCount','StageStartEvents','StageClearEvents','BatchStartEvents','BatchClearEvents']:g.set(n,0)
 g.set('AlphaShopOpen',False);g.set('BatchWarningRemaining',0);g.set('AlphaLastPulse',g.now());g.build()
 g=Graph(D,'StartAlphaStage')
 allowed=both(g,g.get('Running'),both(g,eq(g,count(g,g.get('ActiveEnemies')),0),g.op('BooleanOR',eq(g,g.get('WaveIndex'),0),eq(g,g.get('Phase'),2))))
 def start():
  g.set('AlphaShopOpen',False);g.set('WaveIndex',add(g,g.get('WaveIndex'),1));g.set('BatchIndex',1)
  g.set('StageStartEvents',add(g,g.get('StageStartEvents'),1));g.notify('OnWaveStarted',WaveNumber=g.get('WaveIndex'));g.call('PrepareAlphaBatch')
 g.if_(allowed,start);g.build()
 g=Graph(D,'PrepareAlphaBatch');g.call('BuildAlphaRoster',Stage=g.get('WaveIndex'),Batch=g.get('BatchIndex'))
 g.set('BatchCount',g.get('RosterBatchCount'));g.set('StageTheme',g.get('RosterStageTheme'));g.set('BatchTheme',g.get('RosterBatchTheme'));g.set('BatchSize',g.get('RosterSize'))
 g.do(ARRAY,'Array_Clear',TargetArray=g.get('WaveKinds'))
 for k,n in enumerate(['Basic','Fast','Tank','Sniper']):
  amount=item(g,g.get('Roster'+n),g.get('RosterRow'))
  g.if_(g.op('Greater_IntInt',amount,0),lambda amount=amount,k=k:loop(g,sub(g,amount,1),lambda i,k=k:g.do(ARRAY,'Array_Add',TargetArray=g.get('WaveKinds'),NewItem=literal(g,k))))
 g.set('PendingSpawns',count(g,g.get('WaveKinds')));g.set('Phase',3);g.set('FailureReason','');g.set('BreakRemaining',0)
 g.set('PrepareStartedAt',g.now());g.set('NextSpawnAt',g.now());g.set('BatchWarningRemaining',0);g.set('AlphaLastPulse',g.now())
 g.set('BatchStartEvents',add(g,g.get('BatchStartEvents'),1));g.notify('OnBatchStarted',Stage=g.get('WaveIndex'),Batch=g.get('BatchIndex'),Batches=g.get('BatchCount'));g.build()
 g=Graph(D,'ClearAlphaBatch')
 g.set('BatchClearEvents',add(g,g.get('BatchClearEvents'),1));g.notify('OnBatchCleared',Stage=g.get('WaveIndex'),Batch=g.get('BatchIndex'),Batches=g.get('BatchCount'))
 def warning():g.set('Phase',4);g.set('BatchWarningRemaining',g.get('BatchWarningSeconds'))
 def clear():
  g.set('Phase',2);g.set('BreakRemaining',g.get('StageBreakSeconds'));g.set('BreakEndsAt',g.op('Add_DoubleDouble',g.now(),g.get('StageBreakSeconds')))
  g.set('StageClearEvents',add(g,g.get('StageClearEvents'),1));g.notify('OnWaveCleared',WaveNumber=g.get('WaveIndex'))
 g.if_(g.op('Less_IntInt',g.get('BatchIndex'),g.get('BatchCount')),warning,clear);g.build()
 g=Graph(D,'PulseAlphaStage')
 g.set('AlphaPulseDelta',g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaLastPulse')),B=0));g.set('AlphaLastPulse',g.now())
 def pulse():
  def combat():
   g.call('ReconcileEnemies')
   g.if_(both(g,g.get('Running'),both(g,eq(g,g.get('PendingSpawns'),0),eq(g,count(g,g.get('ActiveEnemies')),0))),lambda:g.call('ClearAlphaBatch'))
  def prepare():g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextSpawnAt')),lambda:g.call('TrySpawn'))
  def countdown(field,fn):
   g.set(field,g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.get(field),g.get('AlphaPulseDelta')),B=0))
   g.if_(g.op('LessEqual_DoubleDouble',g.get(field),0),fn)
  def next_batch():g.set('BatchIndex',add(g,g.get('BatchIndex'),1));g.call('PrepareAlphaBatch')
  def rest():g.if_(g.pure(MATH,'Not_PreBool',A=g.get('AlphaShopOpen')),lambda:countdown('BreakRemaining',lambda:g.call('StartNextWave')))
  g.if_(eq(g,g.get('Phase'),1),combat,lambda:g.if_(eq(g,g.get('Phase'),3),prepare,lambda:g.if_(eq(g,g.get('Phase'),4),lambda:countdown('BatchWarningRemaining',next_batch),lambda:g.if_(eq(g,g.get('Phase'),2),rest))))
 g.if_(g.get('Running'),pulse);g.build()
 g=Graph(D,'RequestNextStage');g.if_(both(g,g.get('AlphaStages'),eq(g,g.get('Phase'),2)),lambda:g.call('StartNextWave'));g.build()

 g=Graph(D,'ApplyAlphaEnemyScaling')
 def scale():
  enemy=g.inp('Enemy');stage=g.op('Max',g.get('WaveIndex'),1);d=g.op('Min',sub(g,stage,1),9);late=g.op('Max',sub(g,stage,10),0)
  basis=add(g,add(g,10000,mul(g,1000,d)),add(g,mul(g,50,mul(g,d,d)),mul(g,1600,late)))
  base=g.pure(MATH,'Round',A=g.get('BaseHealth',enemy,cls(E)))
  hp=g.op('Divide_IntInt',add(g,mul(g,base,basis),5000),10000);g.set('Health',hp,enemy,cls(E))
  damage=g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',sub(g,stage,1),.04))
  speed=g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',g.op('Min',sub(g,stage,1),20),.01))
  g.set('Damage',g.op('Multiply_DoubleDouble',g.get('BaseDamage',enemy,cls(E)),damage),enemy,cls(E))
  g.set('RangedDamage',g.op('Multiply_DoubleDouble',g.get('AlphaBaseRangedDamage',enemy,cls(E)),damage),enemy,cls(E))
  g.set('MoveSpeed',g.op('Multiply_DoubleDouble',g.get('BaseSpeed',enemy,cls(E)),speed),enemy,cls(E))
  g.set('MaxWalkSpeed',g.get('MoveSpeed',enemy,cls(E)),g.get('CharacterMovement',enemy,CHAR),MOVE)
  shield=g.op('Add_DoubleDouble',1,g.op('Add_DoubleDouble',g.op('Multiply_DoubleDouble',d,.08),g.op('Multiply_DoubleDouble',late,.10)))
  g.set('AlphaShieldHealth',g.op('Multiply_DoubleDouble',150,shield),enemy,cls(E))
 g.if_(both(g,g.get('AlphaStages'),g.valid(g.inp('Enemy'))),scale);g.build()
 g=Graph(E,'ApplyAlphaShieldHealth')
 def shield():
  actor=g.cast(g.get('ShieldActor'),cls(SHIELD));g.set('ShieldHealth',g.get('AlphaShieldHealth'),actor,cls(SHIELD))
 g.if_(both(g,g.get('LyraPresentation'),g.valid(g.get('ShieldActor'))),shield);g.build()

 prepend(D,'StartNextWave','StartAlphaStage','AlphaStages');prepend(D,'Pulse','PulseAlphaStage','AlphaStages');prepend(D,'ResetRun','ResetAlphaStages')
 current=graph(D,'SpawnKind');init=next(n for n in current['nodes'] if n.get('function')=='InitializeEnemy')
 edge=next(e for e in init['edges'] if e['pin']=='then' and e['direction']=='out');enemy=next(e for e in init['edges'] if e['pin']=='self' and e['direction']=='in')
 run('graph',D,graph='SpawnKind',clear=False,nodes=[dict(id='Apply Alpha stage scaling once',kind='call',function='ApplyAlphaEnemyScaling',x=1500,y=2000)],links=[[init['id'],'then','Apply Alpha stage scaling once','execute'],['Apply Alpha stage scaling once','then',edge['node'],edge['other_pin']],[enemy['node'],enemy['other_pin'],'Apply Alpha stage scaling once','Enemy']])
 current=graph(E,'TacticalDeployShield');ends=[n for n in current['nodes'] if n.get('function')=='K2_SetActorRelativeLocation' and any(p['name']=='then' and p['type']=='exec' and p['links']==0 for p in n['pins'])]
 assert len(ends)==1,[(n['id'],n.get('function'),n['title']) for n in ends]
 run('graph',E,graph='TacticalDeployShield',clear=False,nodes=[dict(id='Use the stage shield health',kind='call',function='ApplyAlphaShieldHealth',x=2200,y=1900)],links=[[ends[0]['id'],'then','Use the stage shield health','execute']])
 run('defaults',AD,props={'AlphaStages':'True','UseVariantSizes':'True','ObservationMode':'False','MaxWaveEnemies':'40','MaxAlive':'40','AutoStart':'False','BreakSeconds':'30'})
 for original,bp in [(before,D),(enemy_before,E)]:
  after=run('inspect',bp)
  for old in original['graphs']:
   new=next(g for g in after['graphs'] if g['name']==old['name'])
   assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in new['nodes']}),(bp,old['name'])
 for bp in [E,D,AD]:save(bp)
 (ROOT/'Saved/Alpha/stage-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,roster_rows=rows,runtime_acceptance='pending'),indent=2))
main()

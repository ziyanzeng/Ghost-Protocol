"""Keep movement bases immutable and clear the kill ledger on ResetRun."""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,signature,ARRAY
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';D='/Game/GroupB/Waves/BP_WaveDirector'
def inspect(bp,fn):return next(g for g in run('inspect',bp)['graphs'] if g['name']==fn)
assert 'AlphaBasesCaptured' not in [v['name'] for v in run('inspect',P)['variables']], 'Already applied; preserve manual edits.'
run('var',P,name='AlphaBasesCaptured',type='bool',default='false',category='Alpha | Run Attributes')
graph=inspect(P,'InitializeAlphaRun');entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry')
first=next(e for e in entry['edges'] if e['pin']=='then' and e['direction']=='out');node=next(n for n in graph['nodes'] if n['id']==first['node'])
next_edge=next(e for e in node['edges'] if e['pin']=='then' and e['direction']=='out')
run('graph',P,graph='InitializeAlphaRun',clear=False,nodes=[dict(id='Movement base was captured',kind='get',name='AlphaBasesCaptured',x=-1000,y=-500),dict(id='Capture source movement base only once',kind='branch',x=-650,y=-350),dict(id='Remember immutable movement base',kind='set',name='AlphaBasesCaptured',defaults={'AlphaBasesCaptured':'true'},x=900,y=-350)],links=[[entry['id'],'then','Capture source movement base only once','execute'],['Movement base was captured','AlphaBasesCaptured','Capture source movement base only once','Condition'],['Capture source movement base only once','else',first['node'],first['other_pin']],['Capture source movement base only once','then',next_edge['node'],next_edge['other_pin']],[first['node'],'then','Remember immutable movement base','execute'],['Remember immutable movement base','then',next_edge['node'],next_edge['other_pin']]])
signature(D,'ClearAlphaRewardLedger');g=Graph(D,'ClearAlphaRewardLedger');g.do(ARRAY,'Array_Clear',TargetArray=g.get('RewardedEnemyIds'));g.set('RewardRunId',0);g.build()
graph=inspect(D,'ResetAlphaStages');entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry');first=next(e for e in entry['edges'] if e['pin']=='then' and e['direction']=='out')
run('graph',D,graph='ResetAlphaStages',clear=False,nodes=[dict(id='Clear old run kill identities',kind='call',function='ClearAlphaRewardLedger',x=-500,y=-350)],links=[[entry['id'],'then','Clear old run kill identities','execute'],['Clear old run kill identities','then',first['node'],first['other_pin']]])
for bp in [P,D]:
 disk=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');disk.chmod(disk.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)

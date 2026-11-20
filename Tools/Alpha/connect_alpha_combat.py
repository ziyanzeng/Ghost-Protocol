"""Connect the merged enemy policy to the team player and Alpha spawn path.

The source tactical policy was opt-in in its original demo. Alpha explicitly
initializes that existing policy before applying stage scaling. The source
player capsule ignores Visibility by default, so Alpha enables target queries
at run initialization without changing legacy class defaults.
"""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,param,signature,CHAR,MATH
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';D='/Game/GroupB/Waves/BP_WaveDirector';E='/Game/GroupB/Enemies/BP_EnemyBase'
def graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def main():
 originals={bp:run('inspect',bp) for bp in [P,D]}
 assert 'ConfigureAlphaTargetCollision' not in [g['name'] for g in originals[P]['graphs']]
 signature(P,'ConfigureAlphaTargetCollision');signature(D,'InitializeAlphaEnemyCombat',[param('Enemy','object',cls(E))])
 run('var',E,name='AlphaBaseShieldSpeed',type='float',default='140',category='Alpha | Stage Scaling')
 g=Graph(P,'ConfigureAlphaTargetCollision')
 g.do('/Script/Engine.PrimitiveComponent','SetCollisionResponseToChannel',self=g.get('CapsuleComponent',owner=CHAR),Channel='ECC_Visibility',NewResponse='ECR_Block')
 g.node('comment',text='The merged enemy sight and hitscan use Visibility. Alpha makes the source player capsule queryable on that channel. Existing movement collision and source class defaults remain unchanged.',x=-400,y=-440,w=2200,h=150);g.build()
 g=Graph(D,'InitializeAlphaEnemyCombat')
 def initialize():
  enemy=g.inp('Enemy');g.call('TacticalInitialize',enemy,cls(E))
  stage_offset=g.pure(MATH,'Clamp',Value=g.op('Subtract_IntInt',g.get('WaveIndex'),1),Min=0,Max=20)
  multiplier=g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',stage_offset,.01))
  g.set('ShieldSpeed',g.op('Multiply_DoubleDouble',g.get('AlphaBaseShieldSpeed',enemy,cls(E)),multiplier),enemy,cls(E))
 g.if_(g.op('BooleanAND',g.get('AlphaStages'),g.valid(g.inp('Enemy'))),initialize)
 g.node('comment',text='Activate the existing opt-in rifle/flanker/tank/sniper policy once per Alpha spawn. Source tactical initialization runs before Alpha stage scaling. Shielded movement scales from its immutable base with the same 20 percent cap.',x=-400,y=-440,w=2400,h=150);g.build()
 for bp,name,function in [(P,'InitializeAlphaRun','ConfigureAlphaTargetCollision'),(D,'SpawnKind','InitializeAlphaEnemyCombat')]:
  current=graph(bp,name)
  if bp==P:
   entry=next(n for n in current['nodes'] if n['node_class']=='K2Node_FunctionEntry')
   first=next(e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then')
   links=[[entry['id'],'then','Initialize Alpha combat compatibility','execute'],['Initialize Alpha combat compatibility','then',first['node'],first['other_pin']]]
  else:
   scaling=next(n for n in current['nodes'] if n.get('function')=='ApplyAlphaEnemyScaling')
   previous=next(e for e in scaling['edges'] if e['direction']=='in' and e['pin']=='execute')
   enemy=next(e for e in scaling['edges'] if e['direction']=='in' and e['pin']=='Enemy')
   links=[[previous['node'],previous['other_pin'],'Initialize Alpha combat compatibility','execute'],['Initialize Alpha combat compatibility','then',scaling['id'],'execute'],[enemy['node'],enemy['other_pin'],'Initialize Alpha combat compatibility','Enemy']]
  run('graph',bp,graph=name,clear=False,nodes=[dict(id='Initialize Alpha combat compatibility',kind='call',function=function,x=-1500,y=-700)],links=links)
 for bp,original in originals.items():
  after=run('inspect',bp)
  for old in original['graphs']:
   current=next(g for g in after['graphs'] if g['name']==old['name'])
   assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in current['nodes']})
 for bp in [P,D,E]:
  file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
  assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)
 (ROOT/'Saved/Alpha/combat-compatibility-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,player_visibility='Block during Alpha run initialization',source_tactical_policy='Initialized before Alpha stage scaling',shield_speed='Base 140; +1 percent per stage; +20 percent maximum',runtime_acceptance='pending'),indent=2))
main()

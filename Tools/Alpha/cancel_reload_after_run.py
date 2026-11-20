"""Close a pre-existing reload timer lifecycle gap exposed by auto reload QA."""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,signature,SYS,MATH
W='/Game/_Project/Props/Weapons/BP_WeaponMaster';P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
before=run('inspect',W);assert 'CancelAlphaReloadAfterRun' not in [g['name'] for g in before['graphs']]
signature(W,'CancelAlphaReloadAfterRun')
g=Graph(W,'CancelAlphaReloadAfterRun');p=g.cast(g.pure('/Script/Engine.ActorComponent','GetOwner'),cls(P))
ended=g.op('BooleanOR',g.pure(MATH,'Not_PreBool',A=g.get('AlphaRunActive',p,cls(P))),g.op('LessEqual_DoubleDouble',g.get('Current HP',p,cls(P)),0))
def stop():
 g.call('StopFiring')
 def cancel():
  g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName='CompleteReload');g.set('Reloading',False)
  g.set('AlphaReloadEndsAt',g.now());g.call('FinishAlphaReloadPresentation')
 g.if_(g.get('Reloading'),cancel)
g.if_(ended,stop)
g.node('comment',text='A dead or ended Alpha run cannot finish a pending ammo transfer. Clear the timer and trigger once; presentation cleanup stops the paired animation/audio. Holstering a living weapon still preserves its existing reload behavior.',x=-400,y=-440,w=2400,h=150);g.build()
original=next(g for g in before['graphs'] if g['name']=='EnsureAlphaAutomaticReload')
entry=next(n for n in original['nodes'] if n['node_class']=='K2Node_FunctionEntry')
edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
g=Graph(W,'EnsureAlphaAutomaticReload');g.tail=[Pin(entry['id'],'then')];g.call('CancelAlphaReloadAfterRun')
g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges];g.build(clear=False)
file=ROOT/'Content'/(W.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset(W,False)
(ROOT/'Saved/Alpha/reload-run-end-authoring.json').write_text(json.dumps(run('compile',W),indent=2))

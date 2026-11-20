"""Allow a fresh fire press to cancel a loaded-magazine reload.

Retain the team component's fire-rate, burst and ammunition authority. An empty
reload remains uninterrupted. Cancellation never invokes the ammo transfer.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,signature,SYS,MATH
W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
COMP='/Script/Engine.ActorComponent'
before=run('inspect',W)
assert 'InterruptAlphaPartialReload' not in [g['name'] for g in before['graphs']], 'Already migrated.'
signature(W,'InterruptAlphaPartialReload')
g=Graph(W,'InterruptAlphaPartialReload')
p=g.cast(g.pure(COMP,'GetOwner'),cls(P))
loaded=g.op('BooleanAND',g.get('Reloading'),g.op('Greater_IntInt',g.get('Magazine Ammo'),0))
active=g.op('BooleanAND',g.get('AlphaRunActive',p,cls(P)),g.op('EqualEqual_ObjectObject',g.self,g.get('Active Weapon Component',p,cls(P))))
allowed=g.op('BooleanAND',g.op('BooleanAND',loaded,active),g.op('Greater_DoubleDouble',g.get('Current HP',p,cls(P)),0))
def interrupt():
    g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName='CompleteReload')
    g.set('Reloading',False);g.set('AlphaReloadEndsAt',g.now())
    g.call('FinishAlphaReloadPresentation')
g.if_(allowed,interrupt)
g.node('comment',text='A fire press cancels only a reload that still has loaded rounds. Clear the pending transfer timer, stop paired animation/audio, then return to the existing StartFiring path. Reserve and magazine counts are untouched here. Empty reloads are never interrupted.',x=-400,y=-440,w=2300,h=150);g.build()
start=next(d for d in before['graphs'] if d['name']=='StartFiring')
entry=next(n for n in start['nodes'] if n['node_class']=='K2Node_FunctionEntry')
edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
g=Graph(W,'StartFiring');g.tail=[Pin(entry['id'],'then')];g.call('InterruptAlphaPartialReload')
g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges];g.build(clear=False)
# A cancelled or stale completion callback must never transfer ammunition.
complete=next(d for d in before['graphs'] if d['name']=='CompleteReload')
entry=next(n for n in complete['nodes'] if n['node_class']=='K2Node_FunctionEntry')
edge=next(e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then')
g=Graph(W,'CompleteReload');g.tail=[Pin(entry['id'],'then')]
branch=g.exec(g.bind(g.node('branch'),{'Condition':g.get('Reloading')}))
g.links.append([branch.node,'then',edge['node'],edge['other_pin']]);g.build(clear=False)
after=run('inspect',W)
for old in before['graphs']:
    current=next(g for g in after['graphs'] if g['name']==old['name'])
    assert {n['id'] for n in old['nodes']} <= {n['id'] for n in current['nodes']},old['name']
compiled=run('compile',W)
f=ROOT/'Content'/(W.removeprefix('/Game/')+'.uasset');f.chmod(f.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset(W,False)
(ROOT/'Saved/Alpha/reload-interrupt-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,compilation=compiled,runtime_acceptance='pending'),indent=2))

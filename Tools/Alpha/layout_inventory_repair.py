"""Lay out INT-002's few nodes without changing existing graph wiring.

This presentation pass is safe only on the recorded repair. It does not auto-
layout or regenerate the teammate's unrelated Event Graph sections.
"""
import json
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
ASSET='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'

def request(action,**kw):
 r=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action=action,asset=ASSET,**kw))))
 assert not r.get('error') and not r.get('errors') and not r.get('compile_errors'),r
 return r

before=request('inspect')
graph=next(g for g in before['graphs'] if g['name']=='EventGraph')
by_comment={n['comment']:n for n in graph['nodes'] if n.get('comment')}
positions={
 'Remember equipped component':(-560,2224),
 'Equipped component for firing':(-1500,1840),
 'Store component in existing inventory map':(1350,2224),
 'Previous equipped component':(-5600,2500),
 'Has previous equipped component':(-5300,2500),
 'Holster only when equipped':(-4900,2160),
 'Hide previous equipped component':(-4500,2060),
 'INT-002: Component inventory wiring repair':(-5900,1880),
}
changes=[dict(id=by_comment[name]['id'],x=xy[0],y=xy[1]) for name,xy in positions.items()]
changes.append(dict(id='730237864200A2142F35CE84F5B9EFC2',x=-5900,y=2160))
for n in graph['nodes']:
 if n.get('comment','').startswith("Michael's _Weapons map"):
  changes.append(dict(id=n['id'],x=-5900,y=3000,w=8000,h=170))
for c in changes:
 if c['id']==by_comment['INT-002: Component inventory wiring repair']['id']:c.update(w=8000,h=120)
request('layout',graph='EventGraph',nodes=changes)
after=request('inspect')
# Presentation coordinates may differ; every node, pin and edge must remain.
def topology(j):
 return [{**g,'nodes':[{k:v for k,v in n.items() if k not in ['x','y']} for n in g['nodes']]} for g in j['graphs']]
assert topology(before)==topology(after)
assert unreal.EditorAssetLibrary.save_asset(ASSET,only_if_is_dirty=False)
(ROOT/'Saved/Alpha/inventory-layout.json').write_text(json.dumps(dict(changed_nodes=len(changes),topology_unchanged=True),indent=2))

"""One-time additive follow-up to the user-tested c2757fb prototype.

Keep the team component, animations and transaction rows. Reload automatically
only for the active living Alpha player's empty weapon with reserve available.
"""
import json, sys
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT/'Tools/GroupB'), str(ROOT/'Tools/Alpha')]
from graph import Graph, Pin, run, cls, signature, MATH
from rules import price
W = '/Game/_Project/Props/Weapons/BP_WeaponMaster'
P = '/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
D = '/Game/GroupB/Waves/BP_WaveDirector'
TABLE = '/Game/GroupC/Data/DT_AlphaShopItems'
before = run('inspect', W)
assert 'EnsureAlphaAutomaticReload' not in [g['name'] for g in before['graphs']], 'Already migrated.'
signature(W, 'EnsureAlphaAutomaticReload')
run('var', W, name='AlphaResumeAutomaticTrigger', type='bool', default='false', category='Alpha | Weapon')
g = Graph(W, 'EnsureAlphaAutomaticReload')
p = g.cast(g.pure('/Script/Engine.ActorComponent', 'GetOwner'), cls(P))
def both(a,b): return g.op('BooleanAND',a,b)
allowed = both(g.get('AlphaRunActive',p,cls(P)), g.op('Greater_DoubleDouble',g.get('Current HP',p,cls(P)),0))
allowed = both(allowed,g.op('EqualEqual_ObjectObject',g.self,g.get('Active Weapon Component',p,cls(P))))
allowed = both(allowed,g.op('EqualEqual_IntInt',g.get('Magazine Ammo'),0))
allowed = both(allowed,g.op('Greater_IntInt',g.get('Reserve Ammo'),0))
allowed = both(allowed,g.pure(MATH,'Not_PreBool',A=g.get('Reloading')))
director = g.get('AlphaDirector',p,cls(P))
def ready():
    def begin():
        g.set('AlphaResumeAutomaticTrigger',both(g.get('Trigger Held'),g.op('EqualEqual_IntInt',g.get('Fire Mode'),2)))
        g.call('BeginReload')
        g.set('Trigger Held',g.get('AlphaResumeAutomaticTrigger'))
    g.if_(g.pure(MATH,'Not_PreBool',A=g.get('AlphaShopOpen',director,cls(D))),begin)
g.if_(both(allowed,g.valid(director)),ready)
g.node('comment',text='Empty + reserve starts the existing reload exactly once. No reload for a holstered/dead/stopped player or an open shop. Preserve a held automatic trigger; release and holster still clear it. Empty reload remains non-interruptible.',x=-400,y=-440,w=2400,h=150)
g.build()

def splice_after(graph_name,node):
    edges=[e for e in node['edges'] if e['direction']=='out' and e['pin']=='then']
    g=Graph(W,graph_name);g.tail=[Pin(node['id'],'then')];g.call('EnsureAlphaAutomaticReload')
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)
for graph_name,function in [('TryFire','PlayAlphaShotFeedback'),('UpdateFiring',None)]:
    graph=next(g for g in before['graphs'] if g['name']==graph_name)
    node=next(n for n in graph['nodes'] if n.get('function')==function) if function else next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry')
    splice_after(graph_name,node)
after=run('inspect',W)
for old in before['graphs']:
    current=next(g for g in after['graphs'] if g['name']==old['name'])
    assert {n['id'] for n in old['nodes']} <= {n['id'] for n in current['nodes']}
table=u.load_asset(TABLE)
rows=json.loads(u.DataTableFunctionLibrary.export_data_table_to_json_string(table))
changes=[]
for row in rows:
    if row['Name'].startswith('Damage_L'):
        old=row['Cost'];row['Cost']=price(120,int(row['Name'].split('_L')[1])-1,'Damage')
        changes.append(dict(item=row['Name'],before=old,after=row['Cost']))
assert len(changes)==10
assert u.DataTableFunctionLibrary.fill_data_table_from_json_string(table,json.dumps(rows),table.get_editor_property('row_struct'))
for asset in [W,TABLE]:
    file=ROOT/'Content'/(asset.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
    assert u.EditorAssetLibrary.save_asset(asset,False)
(ROOT/'Saved/Alpha/automatic-reload-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,compilation=run('compile',W),damage_prices=changes),indent=2))

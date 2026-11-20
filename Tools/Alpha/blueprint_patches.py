"""Small additive Blueprint patches used by the Alpha maintenance scripts."""
import sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run

def inspect_graph(asset,name):
    return next(g for g in run('inspect',asset)['graphs'] if g['name']==name)

def prefix(asset,name,build,gate=None):
    old=inspect_graph(asset,name);entry=next(n for n in old['nodes'] if n['node_class']=='K2Node_FunctionEntry')
    edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
    g=Graph(asset,name);g.tail=[Pin(entry['id'],'then')]
    if gate:
        branch=g.exec(g.bind(g.node('branch'),{'Condition':g.get(gate)}))
        g.tail=[branch.out('then')];build(g);g.tail=[branch.out('else')]
    else:build(g)
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)

def after_node(asset,name,node,build):
    edges=[e for e in node['edges'] if e['direction']=='out' and e['pin']=='then']
    g=Graph(asset,name);g.tail=[Pin(node['id'],'then')];build(g)
    g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)

def append(asset,name,build):
    old=inspect_graph(asset,name)
    ends=[(n,p['name']) for n in old['nodes'] for p in n['pins'] if p['name'] in ['then','else'] and p['type']=='exec' and p['direction']=='out' and p['links']==0]
    assert ends,(asset,name)
    g=Graph(asset,name);g.tail=[Pin(n['id'],pin) for n,pin in ends];build(g);g.build(clear=False)

def save(asset):
    file=ROOT/'Content'/(asset.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
    assert unreal.EditorAssetLibrary.save_asset(asset,False),asset

def preserve(before):
    reports={}
    for asset,old in before.items():
        current=run('inspect',asset)
        for graph in old['graphs']:
            new=next(g for g in current['graphs'] if g['name']==graph['name'])
            assert {n['id'] for n in graph['nodes']} <= {n['id'] for n in new['nodes']},(asset,graph['name'])
        reports[asset]=run('compile',asset);save(asset)
    return reports

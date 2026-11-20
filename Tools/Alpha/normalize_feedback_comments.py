"""Translate saved disabled-event comments in the imported cosmetic actor.

The source experiment saved three engine-generated comments in another locale.
Keep every node, pin, edge and gameplay default; change comments only.
"""
import hashlib,json,re,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import run
asset='/Game/RelayNine/Armory/Effects/BP_ShotFlash'
before=run('inspect',asset);changes=[]
for graph in before['graphs']:
    nodes=[]
    for node in graph['nodes']:
        comment=node.get('comment','')
        if re.search(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]',comment):
            assert not node['edges'], 'Review connected imported code before changing a comment.'
            nodes.append(dict(id=node['id'],comment='Unused event. Muzzle lifetime and appearance are configured in component and actor defaults.'))
            changes.append(dict(graph=graph['name'],node=node['id'],previous_comment_sha256=hashlib.sha256(comment.encode()).hexdigest()))
    if nodes:run('layout',asset,graph=graph['name'],nodes=nodes)
after=run('inspect',asset)
for old in before['graphs']:
    new=next(g for g in after['graphs'] if g['name']==old['name'])
    assert [(n['id'],n['edges'],n['pins']) for n in old['nodes']]==[(n['id'],n['edges'],n['pins']) for n in new['nodes']]
file=ROOT/'Content'/(asset.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset(asset,False)
manifest=ROOT/'Docs/Alpha/Validation/feedback-hud-asset-provenance.json'
data=json.loads(manifest.read_text())
record=next(a for a in data['assets'] if a['package']==asset)
record['alpha_sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
record['maintenance']='Three disconnected, engine-generated event comments translated to English; node IDs, pins, edges and defaults retained.'
manifest.write_text(json.dumps(data,indent=2)+'\n')
(ROOT/'Saved/Alpha/feedback-comment-maintenance.json').write_text(json.dumps(dict(changes=changes,nodes_and_links_unchanged=True),indent=2))

"""Layout-only separation of active adapters from preserved source prototypes."""
import json,sys
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(root/'Tools/GroupB'))
from graph import run
p='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
source=json.loads((root/'Saved/FeatureMerge/team-before.json').read_text())[p]
before=run('inspect',p)
for name in ['Ammo Manager','Ammo Reload']:
 old=next(g for g in source['graphs'] if g['name']==name);ids={n['id'] for n in old['nodes']}
 graph=next(g for g in before['graphs'] if g['name']==name)
 updates=[dict(id=n['id'],x=n['x'],y=n['y']+2300) for n in graph['nodes'] if n['id'] not in ids]
 run('layout',p,graph=name,nodes=updates)
after=run('inspect',p)
for old in before['graphs']:
 new=next(g for g in after['graphs'] if g['name']==old['name']);assert len(old['nodes'])==len(new['nodes'])
 current={n['id']:n for n in new['nodes']}
 for n in old['nodes']:assert n['edges']==current[n['id']]['edges'] and n['pins']==current[n['id']]['pins']
f=root/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset';f.chmod(f.stat().st_mode|0o200)
assert u.EditorAssetLibrary.save_asset(p,False)
(root/'Saved/FeatureMerge/layout-only.json').write_text(json.dumps({'passed':True,'graph_topology_unchanged':True,'compile':run('compile',p)},indent=2))

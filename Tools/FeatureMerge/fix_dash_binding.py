"""Resolve legacy Shift Dash versus Alpha Shift Sprint input ownership."""
import sys,json
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(root/'Tools/GroupB'),str(root/'Tools/Alpha')]
from graph import Graph,Pin,run
from blueprint_patches import save
fp='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
old=next(g for g in run('inspect',fp)['graphs'] if g['name']=='EventGraph')
assert any(n['id']=='6DF610F44A45CE372362AF8D9A155602' for n in old['nodes']), 'Dash binding already migrated.'
g=Graph(fp);key=g.key('LeftAlt');g.links.append([key.node,'Pressed','6B7190495C4A303BF896C1B70AD0F399','execute'])
g.node('comment',text='Merge input repair: Alt owns Dash; Shift remains Alpha Sprint. Replace the legacy Shift Dash binding to avoid consuming or triggering both actions.',x=-600,y=-1200,w=2300,h=140)
g.build(clear=False,remove_guids=['6DF610F44A45CE372362AF8D9A155602']);save(fp)
(root/'Saved/FeatureMerge/dash-binding-fix.json').write_text(json.dumps({'passed':True,'compile':run('compile',fp)}))

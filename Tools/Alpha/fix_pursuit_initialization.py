"""Join the existing-goal branch to the Alpha pursuit initializer.

Tank and Sniper retain TacticalInitialize's goal actor, so the no-new-goal
branch must also enter the new policy. Preserve the original nodes and map.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import run
from blueprint_patches import inspect_graph,preserve
E='/Game/GroupB/Enemies/BP_EnemyBase';before={E:run('inspect',E)}
g=inspect_graph(E,'InitializeAlphaMovement')
branch=next(n for n in g['nodes'] if n['node_class']=='K2Node_IfThenElse')
initializer=next(n for n in g['nodes'] if n.get('function')=='InitializeAlphaPursuit')
assert not any(e['pin']=='else' and e['direction']=='out' for e in branch['edges']),'Already connected.'
run('graph',E,graph='InitializeAlphaMovement',clear=False,nodes=[],links=[[branch['id'],'else',initializer['id'],'execute']])
(ROOT/'Saved/Alpha/pursuit-initialization-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,reason='Join both created-goal and retained-goal paths; Tank and Sniper must initialize the same policy.',compilation=preserve(before)),indent=2))

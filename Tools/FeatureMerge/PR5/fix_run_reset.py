"""Reset PR #5's purchased ability on existing-pawn new-run initialization.

Additive migration: keeps Matthew's input gate, grant and shop implementation.
Run only in the isolated test checkout, with PIE stopped.
"""
import json
import sys
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
assert ROOT.name == 'Ghost-Protocol-Feature-Merge'
assert not unreal.EditorLevelLibrary.get_game_world()
sys.path.insert(0, str(ROOT / 'Tools/Alpha'))
from blueprint_patches import prefix, preserve, run

PLAYER = '/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
PARENT = '/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C'
before = run('inspect', PLAYER)
graph = next(g for g in before['graphs'] if g['name'] == 'InitializeAlphaRun')
already = any(n['node_class'] == 'K2Node_VariableSet' and any(p['name'] == 'DoubleJumpUnlocked' for p in n['pins']) for n in graph['nodes'])
assert not already, 'PR5 reset migration already applied; inspect instead of duplicating.'

def reset(g):
    g.set('DoubleJumpUnlocked', False, owner=PARENT)
    g.set('DoubleJumpUsed', False, owner=PARENT)

prefix(PLAYER, 'InitializeAlphaRun', reset)
report = preserve({PLAYER: before})
(ROOT / 'Saved/FeatureMerge/pr5-reset-repair.json').write_text(json.dumps(dict(passed=True, retained_all_source_nodes=True, compilation=report), indent=2))

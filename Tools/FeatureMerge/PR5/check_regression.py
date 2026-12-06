"""Run the established integration regressions plus the purchased-jump cases."""
import json
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
assert ROOT.name == 'Ghost-Protocol-Feature-Merge'
path = ROOT / 'Tools/FeatureMerge/check_regression.py'
exec(compile(path.read_text(), str(path), 'exec'))
feature_merge_sequence.items.insert(0, ('feature:PR5/check_double_jump.py', 'pr5-double-jump.json'))

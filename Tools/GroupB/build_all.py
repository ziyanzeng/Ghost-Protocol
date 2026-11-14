"""Rebuild Group B assets. Requires the optional editor-only GroupBEditor plugin.

This overwrites generated Group B graphs and the test map. Keep any hand edits
in git before running it. Playing the saved assets does not require this tool.
"""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
(ROOT/'Saved/GroupB').mkdir(parents=True,exist_ok=True)
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
exec((ROOT/'Tools/GroupB/build_waves.py').read_text())
exec((ROOT/'Tools/GroupB/build_lab.py').read_text())
# Materials now exist on a clean checkout; assign the variant colors.
enemy_graphs();save_all()
exec((ROOT/'Tools/GroupB/build_functional_test.py').read_text())
# Apply the current combat rules after legacy scaffold generation.
REVISION_STAGE='all'
exec((ROOT/'Tools/GroupB/build_combat_revision.py').read_text())

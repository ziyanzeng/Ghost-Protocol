"""Copy the approved stock Lyra Manny mesh, skeleton and LOD settings.

Usage: python3 Tools/Alpha/import_lyra_assets.py /path/to/LyraStarterGame
Only copies asset files; runtime never imports from an external project.
"""
from pathlib import Path
import hashlib
import json
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
relative=Path('Content/Characters/Heroes/Mannequin/Meshes')
source=Path(sys.argv[1]).resolve()/relative
names=['SKM_Manny.uasset','SK_Mannequin.uasset','Mannequin_LODSettings.uasset']
assert all((source/name).is_file() for name in names),'The installed Lyra Starter mesh set is incomplete.'
target=ROOT/relative;target.mkdir(parents=True,exist_ok=True)
record=[]
for name in names:
 assert not (target/name).exists(),'Target already exists; preserve later material/skeleton edits.'
 shutil.copyfile(source/name,target/name)
 record.append(dict(source_asset=str(relative/name),sha256=hashlib.sha256((source/name).read_bytes()).hexdigest()))
(ROOT/'Docs/Alpha/Validation/lyra-source-assets.json').write_text(json.dumps(dict(source='Epic Lyra Starter Game',assets=record,notes='Stock geometry. Alpha role materials and compatible-skeleton metadata are integration changes, not original character authorship.'),indent=2)+'\n')

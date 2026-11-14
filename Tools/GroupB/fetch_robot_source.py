"""Fetch the pinned CC BY 4.0 source archive used by local Blender rebuilds."""
from pathlib import Path
import hashlib,json,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[2]
manifest=json.loads((ROOT/'SourceArt/Robots/manifest.json').read_text())
out=ROOT/'Saved/GroupB/RobotSource';out.mkdir(parents=True,exist_ok=True)
archive=out/'humanoid-robot-pack-v1.0.0.zip'
if not archive.exists():urllib.request.urlretrieve(manifest['download_url'],archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['archive_sha256'],'Source archive hash mismatch; review the upstream version before importing.'
with zipfile.ZipFile(archive) as z:
 for entry in z.infolist():
  assert (out/entry.filename).resolve().is_relative_to(out.resolve()),'Unsafe archive path'
 z.extractall(out)
print(out/'humanoid-robot-pack-v1.0.0')

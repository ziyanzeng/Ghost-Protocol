"""Import only the approved FabAssetLab presentation dependency closure.

Run outside Unreal with the source project and dependency manifest arguments.
Existing team assets are preserved even when source package bytes differ.
No lab gameplay Blueprint, level, UI, input, or economy is imported.
"""
from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
source=Path(sys.argv[1]).resolve()
manifest=json.loads(Path(sys.argv[2]).read_text())
allowed={'AnimSequence','Skeleton','SkeletalMesh','PhysicsAsset','Material','MaterialInstanceConstant','Texture2D','SubsurfaceProfile'}
records=[]
for package,info in sorted(manifest['assets'].items()):
    assert info['class'] in allowed,(package,info['class'])
    relative=Path('Content')/(package.removeprefix('/Game/')+'.uasset')
    src=source/relative;dst=ROOT/relative
    assert src.is_file(),src
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    source_hash=digest(src)
    if dst.exists():
        state='reused-identical' if digest(dst)==source_hash else 'preserved-existing'
    else:
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);state='imported'
    records.append(dict(package=package,asset_class=info['class'],action=state,source_sha256=source_hash,alpha_sha256=digest(dst)))
report=dict(source_project='FabAssetLab',source_role='Local Epic Library / Fab presentation experiment',roots=manifest['roots'],assets=records,
    exclusions='No lab gameplay, UI, map, input mapping or economy assets. Existing package conflicts are never overwritten.')
out=ROOT/'Docs/Alpha/Validation/reload-asset-provenance.json';out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({s:sum(r['action']==s for r in records) for s in sorted({r['action'] for r in records})}))

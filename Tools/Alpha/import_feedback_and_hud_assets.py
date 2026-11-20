"""Copy the approved cosmetic dependency closure and four tested HUD glyphs.

Run outside Unreal: python3 Tools/Alpha/import_feedback_and_hud_assets.py
<FabAssetLab> <source-dependencies.json>. Existing conflicts are rejected.
"""
from pathlib import Path
import hashlib, json, shutil, sys
ROOT = Path(__file__).resolve().parents[2]
source = Path(sys.argv[1]).resolve()
manifest = json.loads(Path(sys.argv[2]).read_text())
allowed = {'Blueprint', 'StaticMesh', 'Texture2D', 'SoundCue', 'ParticleSystem',
           'SoundWave', 'MaterialInstanceConstant', 'Material'}
assets = dict(manifest['assets'])
for name in ['ScrimLeft', 'ScrimRight', 'Sidearm', 'ServiceRifle']:
    assets['/Game/RelayNine/UI/Art/' + name] = dict(asset_class='Texture2D')
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
records = []
for package, info in sorted(assets.items()):
    assert info['asset_class'] in allowed, package
    if info['asset_class'] == 'Blueprint':
        assert package == '/Game/RelayNine/Armory/Effects/BP_ShotFlash', package
    relative = Path('Content') / (package.removeprefix('/Game/') + '.uasset')
    src, dst = source / relative, ROOT / relative
    assert src.is_file(), src
    expected = digest(src)
    if dst.exists():
        assert digest(dst) == expected, 'Preserve and review existing conflict: ' + str(dst)
        state = 'reused-identical'
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        state = 'imported'
    records.append(dict(package=package, asset_class=info['asset_class'], action=state,
                        source_sha256=expected, alpha_sha256=digest(dst)))
sources = []
for path in ['Tools/RelayNine/field_hud.py', 'Tools/RelayNine/shot_feedback.py', 'Tools/RelayNine/soundlab_audio.py']:
    sources.append(dict(path=path, sha256=digest(source / path)))
report = dict(source_project='FabAssetLab', source_kind='Approved local presentation experiment',
              assets=records, authoring_sources=sources,
              exclusions='No lab inventory, controller, level, gameplay HUD Blueprint, economy or combat policy is imported. BP_ShotFlash is the short-lived cosmetic muzzle actor only.')
out = ROOT / 'Docs/Alpha/Validation/feedback-hud-asset-provenance.json'
out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(packages=len(records), imported=sum(r['action']=='imported' for r in records))))

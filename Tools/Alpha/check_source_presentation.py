"""Verify protected team presentation files against the merged source commit.

Compare actual asset bytes with Git LFS object IDs, not just working-tree status.
This checks preservation, not whether the source presentation is visually correct.
"""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCE = '92accac0a98ecf968f8a1f381982ffd92c223776'
PATHS = [
    'Content/Variant_Shooter/Anims/ABP_FP_Pistol.uasset',
    'Content/Variant_Shooter/Anims/ABP_FP_Weapon.uasset',
    'Content/Variant_Shooter/Anims/ABP_TP_Pistol.uasset',
    'Content/Variant_Shooter/Anims/ABP_TP_Rifle.uasset',
    'Content/FirstPerson/Lvl_FirstPerson.umap',
    'Content/FirstPerson/Anims/ABP_FP_Copy.uasset',
    'Content/FirstPerson/Anims/CtrlRig_FPWarp.uasset',
    'Content/Characters/Mannequins/Meshes/SKM_Manny_Simple.uasset',
    'Content/AnimStarterPack/UE5/UE5_Idle_Pistol.uasset',
    'Content/AnimStarterPack/UE5/UE5_Idle_Rifle_Ironsights.uasset',
    'Content/FPS_Weapon_Bundle/Weapons/Meshes/Ka47/SK_KA47_X.uasset',
    'Content/FPS_Weapon_Bundle/Weapons/UE_StarterWeapons/Pistol/Meshes/SKM_Pistol.uasset',
]
results = []
for path in PATHS:
    source = subprocess.check_output(['git', 'show', f'{SOURCE}:{path}'], cwd=ROOT)
    if source.startswith(b'version https://git-lfs.github.com/spec/v1'):
        expected = next(line.split(':', 1)[1] for line in source.decode().splitlines() if line.startswith('oid sha256:'))
    else:
        expected = hashlib.sha256(source).hexdigest()
    actual = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    results.append(dict(path=path, source_sha256=expected, actual_sha256=actual, passed=expected == actual))
report = dict(source_commit=SOURCE, passed=all(r['passed'] for r in results), results=results,
              documented_exclusions={
                  'Content/Characters/Mannequins/Meshes/SK_Mannequin.uasset': 'Lyra integration adds compatible-skeleton metadata and saves this asset. It is not byte-identical; see build_lyra_presentation.py and LYRA_ENEMIES.md.',
                  'Content/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.uasset': 'One documented rifle pose connection repair.',
              },
              limitation='Byte preservation only for the listed assets. Component gameplay Blueprints intentionally change. This check does not inspect socket metadata in the modified shared skeleton.')
output = ROOT / 'Saved/Alpha/source-presentation-check.json'
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(passed=report['passed'], files=len(results))))
raise SystemExit(0 if report['passed'] else 1)

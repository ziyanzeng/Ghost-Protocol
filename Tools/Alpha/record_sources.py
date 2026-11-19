"""Record immutable merge inputs; no Unreal dependency and no asset mutations.

Run from any directory. This is provenance tooling, not gameplay generation.
"""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = '56d2b60811adf6e32c3b37dc7401621e5450072a'
MERGED = '535e04f777d71e9b5966b0b3183fc4a328b48863'
SOURCES = {
    'main': BASE,
    'featur/enemies': '221a6ac07af9f2c38e46e3ab4e9612634ffae1af',
    'Weapons_System': '92accac0a98ecf968f8a1f381982ffd92c223776',
    'feature/economy': 'f074a5a0c7d9e1fcc64dd2bbb8d20db0e6697f8e',
}
MERGES = ['38e02aeadc323bd995eb280f2ab203a790c029fb', MERGED]
PROTECTED = [
    'Content/FirstPerson/Lvl_FirstPerson.umap',
    'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset',
    'Content/_Project/Props/Weapons/BP_WeaponMaster.uasset',
    'Content/_Project/Props/Weapons/BP_SKM_Pistol.uasset',
    'Content/_Project/Props/Weapons/BP_KA47_X.uasset',
    'Content/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.uasset',
    'Content/GroupC/Core/BP_PlayerState.uasset',
    'Content/GroupC/UI/WBP_GameplayHUD.uasset',
    'Content/GroupC/UI/WBP_ShopMenu.uasset',
    'Content/GroupC/UI/WBP_ShopItemRow.uasset',
]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def commit(sha):
    fields = git('show', '-s', '--format=%H%n%P%n%an%n%aI%n%s', sha).splitlines()
    return dict(commit=fields[0], parents=fields[1].split(), author=fields[2],
                authored_at=fields[3], subject=fields[4])


def ancestor(sha, tip):
    return subprocess.run(['git', 'merge-base', '--is-ancestor', sha, tip], cwd=ROOT).returncode == 0


def main():
    sources = []
    for branch, sha in SOURCES.items():
        assert ancestor(sha, MERGED), f'{branch} missing from merged baseline'
        incoming = git('rev-list', '--reverse', '--topo-order', f'{BASE}..{sha}').splitlines()
        sources.append(dict(branch='origin/' + branch, **commit(sha),
                            already_in_main=ancestor(sha, BASE),
                            commits_not_in_selected_main=[commit(c) for c in incoming]))
    manifest = dict(schema_version=1, repository='https://github.com/ziyanzeng/Ghost-Protocol',
                    selected_main=BASE, merged_baseline=MERGED, sources=sources,
                    merges=[commit(c) for c in MERGES],
                    protected_assets=[dict(path=p, merged_baseline_git_blob=git('rev-parse', f'{MERGED}:{p}'))
                                      for p in PROTECTED],
                    notes=['Blob IDs identify Git objects (LFS pointers where applicable), not runtime asset hashes.',
                           'The selected merge inputs are immutable; this file does not claim to describe future branch tips.',
                           'Source inclusion is not a gameplay acceptance result.'])
    output = ROOT / 'Docs/Alpha/source_manifest.json'
    output.write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Verified {len(sources)} source ancestries and {len(PROTECTED)} protected asset paths: {output}')


if __name__ == '__main__':
    main()

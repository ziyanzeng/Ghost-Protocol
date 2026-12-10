#!/usr/bin/env python3
"""Archive tracked working-tree content with real LFS assets, then verify it."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAPS = [
    'Content/map/NewMap.umap',
    *[f'Content/map/Levels/{name}.umap' for name in (
        'L2_Factory', 'L3_SkyscraperStreet', 'L4_Shipyard',
        'L5_Field', 'L6_MilitaryBase')],
]


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output == ROOT or ROOT in output.parents:
        raise SystemExit('Choose an output directory outside the checkout.')
    if git('status', '--porcelain').strip():
        raise SystemExit('Commit or preserve pending work before packaging a release.')
    commit = git('rev-parse', 'HEAD').decode().strip()
    files = sorted(Path(p.decode()) for p in git('ls-files', '-z').split(b'\0') if p)
    required = ['Ghost_Protocol_Game.uproject', 'Config/DefaultEngine.ini',
                'Config/DefaultGame.ini', 'README.md', *MAPS]
    missing = [p for p in required if Path(p) not in files]
    if missing:
        raise SystemExit(f'Missing tracked build inputs: {missing}')
    project = json.loads((ROOT / required[0]).read_text())
    if project['EngineAssociation'] != '5.8':
        raise SystemExit('Unexpected engine association; review build instructions.')
    config = (ROOT / 'Config/DefaultGame.ini').read_text()
    for name in MAPS:
        package = '/Game/' + name.removeprefix('Content/').removesuffix('.umap')
        if package not in config:
            raise SystemExit(f'Missing cook map: {package}')
    total = 0
    for rel in files:
        path = ROOT / rel
        if not path.is_file() or path.is_symlink():
            raise SystemExit(f'Missing or unsupported tracked file: {rel}')
        with path.open('rb') as stream:
            if stream.read(128).startswith(b'version https://git-lfs.github.com/spec/v1'):
                raise SystemExit(f'Unresolved LFS pointer: {rel}; run git lfs pull.')
        total += path.stat().st_size
    output.mkdir(parents=True, exist_ok=True)
    target = output / f'GhostProtocol-Source-{commit[:7]}.zip'
    if target.exists():
        raise SystemExit(f'Refusing to overwrite existing archive: {target}')
    temporary = target.with_suffix('.zip.partial')
    with zipfile.ZipFile(temporary, 'x', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=3, allowZip64=True) as archive:
        for index, rel in enumerate(files, 1):
            archive.write(ROOT / rel, str(Path('GhostProtocol') / rel))
            if index % 1000 == 0:
                print(f'Archived {index}/{len(files)} files', flush=True)
    with zipfile.ZipFile(temporary) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit(f'CRC validation failed: {bad}')
        if len(archive.infolist()) != len(files):
            raise SystemExit('Archive file count mismatch.')
    if git('rev-parse', 'HEAD').decode().strip() != commit or git('status', '--porcelain').strip():
        raise SystemExit('Checkout changed during packaging; do not use the partial archive.')
    temporary.rename(target)
    digest = hashlib.sha256()
    with target.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    receipt = dict(commit=commit, engine='5.8', tracked_files=len(files),
                   source_bytes=total, archive_bytes=target.stat().st_size,
                   sha256=digest.hexdigest(), crc_check='passed',
                   unresolved_lfs_pointers=0, archive=str(target))
    target.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    target.with_suffix('.sha256').write_text(f'{digest.hexdigest()}  {target.name}\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()

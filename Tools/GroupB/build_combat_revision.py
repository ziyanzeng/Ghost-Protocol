"""Incrementally author approved combat changes; saved gameplay remains Blueprint-only.
Set REVISION_STAGE to enemies / hitzones / weapons / all in the editor queue.
"""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_revision'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
stage=globals().get('REVISION_STAGE','enemies')
if stage in ['enemies','all']:
    exec((ROOT/'Tools/GroupB/revise_enemies.py').read_text());enemy_revision()
    exec((ROOT/'Tools/GroupB/revise_waves.py').read_text());wave_revision()
unreal.log('GROUPB_REVISION_'+stage.upper()+'_BUILT')

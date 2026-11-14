"""Incremental robot integration. Requires imported robot assets and authoring plugin.
Does not reconstruct the teammate's map geometry or change the project startup map.
"""
import pathlib,unreal,json
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();__name__='groupb_robot_build'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
for folder in ['Content/GroupB','Content/GroupC/UI']:
 for file in (ROOT/folder).rglob('*.uasset'):file.chmod(file.stat().st_mode|0o200)
for title in ['Cap','Crimson','Titan','Vision']:
 path='/Game/GroupB/Robots/'+title+'/SK_'+title;mesh=unreal.load_asset(path);assert mesh,path
 run('robot_sockets',path,sockets=[dict(name=n,bone=b,props={'RelativeLocation':'(X=0,Y=0,Z=0)','RelativeRotation':'(Pitch=0,Yaw=0,Roll=0)'}) for n,b in [('WeaponSocket','hand_r'),('KnifeSocket','hand_r'),('ShieldSocket','hand_l')]])
 for n in ['WeaponSocket','KnifeSocket','ShieldSocket']:assert mesh.find_socket(n)
 unreal.EditorAssetLibrary.save_loaded_asset(mesh)
exec((ROOT/'Tools/GroupB/revise_waves.py').read_text());wave_revision()
exec((ROOT/'Tools/GroupB/revise_tactics.py').read_text());tactical_revision()
TACTICAL_DEFINITIONS_ONLY=True
exec((ROOT/'Tools/GroupB/build_tactical_demo.py').read_text());observation_graphs()
TACTICAL_DEFINITIONS_ONLY=False
exec((ROOT/'Tools/GroupB/robot_runtime.py').read_text())
# The panel is a presentation/cover actor with separate health, never movement collision.
defaults('/Game/GroupB/Enemies/BP_RiotShield','Panel',RelativeScale3D='(X=.10,Y=.88,Z=1.3)')
unreal.EditorAssetLibrary.save_asset('/Game/GroupB/Enemies/BP_RiotShield')
unreal.log('ROBOT_INTEGRATION_BUILT')

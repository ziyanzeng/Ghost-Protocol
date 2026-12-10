"""Make Claude's low-frequency footstep cues audible without altering the source files."""
import unreal as u
from pathlib import Path
import json
F='/Game/Alpha/ShopV2/Audio'
a=u.load_asset(F+'/SC_EnemyFootsteps');p=a.get_editor_property('properties');p.set_editor_property('volume',1.0);a.set_editor_property('properties',p);u.EditorAssetLibrary.save_loaded_asset(a,False)
a=u.load_asset(F+'/ATT_Footsteps');p=a.get_editor_property('attenuation')
for name,value in dict(attenuate=True,spatialize=True,attenuation_shape_extents=u.Vector(200,0,0),falloff_distance=2300.,enable_occlusion=True,occlusion_volume_attenuation=.65,occlusion_low_pass_filter_frequency=3000.).items():p.set_editor_property(name,value)
a.set_editor_property('attenuation',p);u.EditorAssetLibrary.save_loaded_asset(a,False)
(Path(u.Paths.project_dir())/'Saved/Campaign/footstep-mix.json').write_text(json.dumps(dict(class_volume_before=.5,class_volume_after=1.,gain_db=6.0206,full_volume_radius_cm=200,outer_radius_cm=2500,occluded_volume=.65,source='Claude ShopAudio v1 original WAV assets'),indent=2))

from common import *
levels=u.get_editor_subsystem(u.LevelEditorSubsystem);reports=[]
assert not u.EditorLevelLibrary.get_game_world()
for spec in MAPS[1:]:
 assert levels.load_level(spec['path']);world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
 for a in u.GameplayStatics.get_all_actors_of_class(world,u.PostProcessVolume):
  s=a.get_editor_property('settings');before=s.get_editor_property('auto_exposure_apply_physical_camera_exposure')
  s.set_editor_property('override_auto_exposure_apply_physical_camera_exposure',True);s.set_editor_property('auto_exposure_apply_physical_camera_exposure',False);a.set_editor_property('settings',s)
  reports.append(dict(map=spec['name'],physical_camera_exposure_before=before,physical_camera_exposure_after=False))
 lights=list(u.GameplayStatics.get_all_actors_of_class(world,u.DirectionalLight))
 for i,a in enumerate(lights):a.light_component.set_editor_property('forward_shading_priority',i)
 assert levels.save_current_level()
(ROOT/'Saved/Campaign/map-exposure.json').write_text(json.dumps(reports,indent=2));levels.load_level(MAPS[0]['path'])

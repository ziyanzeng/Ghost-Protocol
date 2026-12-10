"""Repair generated map grades using owned copies; preserve the locked source map."""
from common import *
import math
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert not u.EditorLevelLibrary.get_game_world()
assert levels.load_level('/Game/map/NewMap')
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
source=u.GameplayStatics.get_all_actors_of_class(w,u.PostProcessVolume)[0].get_editor_property('settings')
values={}
for n in dir(source):
 if not n.startswith('override_'):continue
 try:
  if not source.get_editor_property(n):continue
  name=n[9:];value=source.get_editor_property(name)
  if isinstance(value,(bool,int,float,u.LinearColor,u.Vector4,u.Vector,u.Vector2D,u.EnumBase)):
   values[name]=value.copy() if hasattr(value,'copy') else value
 except Exception:pass
reports=[]
for spec in MAPS[1:]:
 assert levels.load_level(spec['path']);w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
 for a in u.GameplayStatics.get_all_actors_of_class(w,u.PostProcessVolume):
  s=a.get_editor_property('settings');before=str(s.get_editor_property('color_contrast'))
  for name,value in values.items():
   s.set_editor_property('override_'+name,True);s.set_editor_property(name,value)
  for name,value in [('dynamic_global_illumination_method',u.DynamicGlobalIlluminationMethod.LUMEN),('reflection_method',u.ReflectionMethod.LUMEN)]:
   s.set_editor_property('override_'+name,True);s.set_editor_property(name,value)
  a.set_editor_property('settings',s)
  actual=a.get_editor_property('settings').get_editor_property('color_contrast')
  assert all(math.isfinite(x) and 0<x<2 for x in [actual.x,actual.y,actual.z,actual.w])
  reports.append(dict(map=spec['name'],before=before,after=str(actual)))
 assert levels.save_current_level()
(ROOT/'Saved/Campaign/postprocess-repair.json').write_text(json.dumps(reports,indent=2))
assert levels.load_level('/Game/map/NewMap')

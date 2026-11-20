"""Add two-door room partitions using the team's existing blockout mesh/material.

The original central platform, four corner platforms, ramps, floor and walls
remain intact. Only new actors are added to the Alpha copy of the team level.
"""
import json
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();MAP='/Game/FirstPerson/Lvl_AlphaPrototype'
def main():
 level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
 assert unreal.EditorLevelLibrary.get_game_world() is None
 assert level.load_level(MAP)
 existing=actors.get_all_level_actors();assert not any(a.get_actor_label().startswith('Alpha_Room_') for a in existing)
 template=next(a for a in existing if a.get_actor_label()=='SM_Cube')
 mesh=template.static_mesh_component.static_mesh;materials=template.static_mesh_component.get_materials()
 added=[]
 def wall(name,minimum,size):
  actor=actors.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(*minimum));actor.set_actor_label(name)
  component=actor.static_mesh_component;component.set_static_mesh(mesh)
  for index,material in enumerate(materials):component.set_material(index,material)
  actor.set_actor_scale3d(unreal.Vector(*(v/100 for v in size)))
  component.set_collision_profile_name('BlockAll')
  added.append(dict(name=name,minimum=minimum,size=size,mesh=mesh.get_path_name(),materials=[m.get_path_name() if m else None for m in materials]))
 # In each quadrant, the two inner faces each contain a 300 cm doorway.
 for sx,sy,name in [(1,1,'NE'),(-1,1,'NW'),(-1,-1,'SW'),(1,-1,'SE')]:
  for index,(low,high) in enumerate([(600,950),(1250,1800)],1):
   xmin=low if sx>0 else -high;ymin=low if sy>0 else -high
   wall(f'Alpha_Room_{name}_InnerX_{index}',(xmin,sy*600-20,0),(high-low,40,300))
   wall(f'Alpha_Room_{name}_InnerY_{index}',(sx*600-20,ymin,0),(40,high-low,300))
 file=ROOT/'Content/FirstPerson/Lvl_AlphaPrototype.umap';file.chmod(file.stat().st_mode|0o200)
 assert level.save_current_level()
 (ROOT/'Saved/Alpha/room-partition-authoring.json').write_text(json.dumps(dict(original_level_actor_count=len(existing),added_walls=added,doorway_width_cm=300,original_actor_changes=0,navigation_acceptance='pending'),indent=2))
main()

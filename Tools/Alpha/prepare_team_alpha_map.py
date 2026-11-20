"""Save an Alpha copy of the team level and add gameplay support actors only.

All original actors, transforms and meshes remain in the copy. The source level
on disk is hash-checked before and after saving. Navigation is baked separately.
"""
import hashlib,json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import run
SOURCE='/Game/FirstPerson/Lvl_FirstPerson';DEST='/Game/FirstPerson/Lvl_AlphaPrototype'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def vector(v):return [round(v.x,5),round(v.y,5),round(v.z,5)]
def record(actor):
 rotation=actor.get_actor_rotation()
 return dict(name=actor.get_actor_label(),class_path=actor.get_class().get_path_name(),location=vector(actor.get_actor_location()),rotation=[round(rotation.pitch,5),round(rotation.yaw,5),round(rotation.roll,5)],scale=vector(actor.get_actor_scale3d()))
def main():
 assert unreal.EditorLevelLibrary.get_game_world() is None,'Stop PIE before authoring a level.'
 assert not (ROOT/'Saved/Alpha/team-map-authoring.json').exists(),'Completed map authoring must not overwrite later team edits.'
 level=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
 assert level.load_level(SOURCE)
 source_file=ROOT/'Content/FirstPerson/Lvl_FirstPerson.umap';source_hash=digest(source_file)
 before=[record(a) for a in actors.get_all_level_actors()];assert len(before)==68,len(before)
 world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
 if not unreal.EditorAssetLibrary.does_asset_exist(DEST):
  assert unreal.EditorLoadingAndSavingUtils.save_map(world,DEST),'Save team level as Alpha copy failed.'
 assert digest(source_file)==source_hash,'Source map changed unexpectedly.'
 assert level.load_level(DEST)
 existing={a.get_actor_label():a for a in actors.get_all_level_actors()}
 assert len(existing)==len(before),'Only an unchanged incomplete clone can resume.'
 for old in before:assert old==record(existing[old['name']]),old['name']
 director_class=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
 director=actors.spawn_actor_from_class(director_class,unreal.Vector(0,0,-100));director.set_actor_label('Alpha_StageDirector')
 director.set_editor_property('AutoStart',False);director.set_editor_property('UseVariantSizes',True)
 anchor_class=unreal.load_class(None,'/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C')
 assert anchor_class,'Original spawn-point class missing'
 anchors=[]
 for x in [-1350,-900,-450,0,450,900,1350]:
  for y in [-1350,-900,-450,0,450,900,1350]:
   if abs(x)<900 and abs(y)<900:continue
   z=200 if abs(x)==1350 and abs(y)==1350 else 20
   point=actors.spawn_actor_from_class(anchor_class,unreal.Vector(x,y,z));point.set_actor_label(f'Alpha_Spawn_{len(anchors)+1:02}')
   anchors.append(record(point))
 cover_class=unreal.load_class(None,'/Game/GroupB/AI/BP_TacticalCoverPoint.BP_TacticalCoverPoint_C')
 covers=[]
 for x,y,z,high in [(1350,1500,200,True),(1500,-1350,200,True),(-1350,-1500,200,True),(-1500,1350,200,True),(450,600,20,False),(-450,-600,20,False),(600,-450,20,False),(-600,450,20,False)]:
  point=actors.spawn_actor_from_class(cover_class,unreal.Vector(x,y,z));point.set_actor_label(f'Alpha_Cover_{len(covers)+1:02}');point.set_editor_property('HighPoint',high);covers.append(record(point))
 run('nav',x=0,y=0,z=250,width=4100,depth=4100,height=1200)
 for actor in actors.get_all_level_actors():
  if isinstance(actor,unreal.NavMeshBoundsVolume):actor.set_actor_label('Alpha_NavigationBounds')
 world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
 world.get_world_settings().set_editor_property('default_game_mode',unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode.BP_AlphaGameMode_C'))
 # The team's central platform is the supply location. Its geometry is retained.
 terminal=existing['SM_Cylinder'];terminal.modify(True);tags=list(terminal.tags);tags.append(unreal.Name('AlphaSupplyTerminal'));terminal.tags=tags
 assert unreal.EditorLoadingAndSavingUtils.save_packages([terminal.get_package()],False)
 assert level.save_current_level()
 assert digest(source_file)==source_hash
 report=dict(source_map=SOURCE,alpha_map=DEST,source_sha256_unchanged=source_hash,source_actors_retained=before,added_spawn_anchors=anchors,added_cover_points=covers,source_geometry_replaced=False,navigation_acceptance='pending bake and path checks',coordinator_acceptance='pending')
 (ROOT/'Saved/Alpha/team-map-authoring.json').write_text(json.dumps(report,indent=2))
main()

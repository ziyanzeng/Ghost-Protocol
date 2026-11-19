"""Export the existing Epic mannequin reference for local Blender processing."""
import unreal,pathlib
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();out=ROOT/'Saved/GroupB';out.mkdir(parents=True,exist_ok=True)
# Export needs a renderer (do not run with -NullRHI).
for name,path in [('MannySource','/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple'),('MannyRifleIdle','/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS'),('MannyPistolIdle','/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS')]:
 t=unreal.AssetExportTask();t.object=unreal.load_asset(path);t.filename=str(out/(name+'.fbx'));t.automated=True;t.prompt=False;t.replace_identical=True;t.options=unreal.FbxExportOption();t.options.bake_material_inputs=unreal.FbxMaterialBakeMode.DISABLED;t.options.export_preview_mesh=True;t.options.level_of_detail=False
 assert unreal.Exporter.run_asset_export_task(t)

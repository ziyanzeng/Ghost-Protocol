from common import *
F='/Game/Alpha/Campaign/Weather'
task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Weather/SimulationRainLoop.wav');task.destination_path=F;task.destination_name='SW_SimulationRainLoop';task.automated=True;task.replace_existing=True;task.save=True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);sound=u.load_asset(F+'/SW_SimulationRainLoop');sound.set_editor_property('looping',True);u.EditorAssetLibrary.save_loaded_asset(sound,False)
name='M_SimulationRain';m=u.load_asset(F+'/'+name) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,F,u.Material,u.MaterialFactoryNew());lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('two_sided',True);m.set_editor_property('used_with_instanced_static_meshes',True)
c=lib.create_material_expression(m,u.MaterialExpressionConstant3Vector,0,0);c.set_editor_property('constant',u.LinearColor(.2,.35,.5,1));lib.connect_material_property(c,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
a=lib.create_material_expression(m,u.MaterialExpressionConstant,0,200);a.set_editor_property('r',.27);lib.connect_material_property(a,'',u.MaterialProperty.MP_OPACITY);lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)

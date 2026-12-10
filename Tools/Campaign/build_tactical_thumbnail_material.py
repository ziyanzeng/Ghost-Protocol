from ui_v2_common import *
# SceneCapture2D's old street image stores inverse opacity (all zero alpha).
# Use the unmodified RGB for all six maps; never replace the overview artwork.
path=BASE+'/M_TacticalThumbnail';m=u.load_asset(path) or u.AssetToolsHelpers.get_asset_tools().create_asset('M_TacticalThumbnail',BASE,u.Material,u.MaterialFactoryNew())
lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m);m.set_editor_property('material_domain',u.MaterialDomain.MD_UI);m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
tex=lib.create_material_expression(m,u.MaterialExpressionTextureSampleParameter2D,-300,0);tex.set_editor_property('parameter_name','TacticalMap');tex.set_editor_property('texture',u.load_asset(MAPS[0]['texture']));lib.connect_material_property(tex,'RGB',u.MaterialProperty.MP_EMISSIVE_COLOR)
one=lib.create_material_expression(m,u.MaterialExpressionConstant,-300,200);one.set_editor_property('r',1);lib.connect_material_property(one,'',u.MaterialProperty.MP_OPACITY)
lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False)
print('TACTICAL_THUMB_MATERIAL_DONE')

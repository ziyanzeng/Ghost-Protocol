"""Build and equip the original Alpha armory in Unreal 5.8.

Run with PythonScriptPlugin, GLTFExporter and the project's GroupBEditor
authoring plugin enabled. Exported bind rigs and generated glTFs go in Saved.
"""

from pathlib import Path
import sys

import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT / 'Tools/Alpha'), str(ROOT / 'Tools/GroupB')]
from armory_geometry import DESIGNS, FINISHES, write_weapon
from blueprint_patches import inspect_graph, save
from graph import cls, run


DESTINATION = '/Game/Alpha/Weapons/Armory'
PREVIOUS = '/Game/RelayNine/Armory'
WEAPONS = '/Game/_Project/Props/Weapons/'
MASTER = WEAPONS + 'BP_WeaponMaster'
REFERENCES = {
    'pistol': PREVIOUS + '/Animations/SK_FP_Pistol',
    'rifle': PREVIOUS + '/Deadghost/SK_DeadghostKA47',
    'shotgun': PREVIOUS + '/ShopWeapons/PumpShotgun/SK_PumpShotgun/SkeletalMeshes/SK_PumpShotgun',
    'machinegun': PREVIOUS + '/ShopWeapons/LightMachineGun/SK_LightMachineGun/SkeletalMeshes/SK_LightMachineGun',
}
SCRATCH = ROOT / 'Saved/Alpha/Armory'
LIBRARY = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()


def asset(name, folder, asset_class, factory):
    path = folder + '/' + name
    return (u.load_asset(path) if LIBRARY.does_asset_exist(path)
            else TOOLS.create_asset(name, folder, asset_class, factory))


def finishes():
    folder = DESTINATION + '/Materials'
    material = asset('M_ArmoryFinish', folder, u.Material, u.MaterialFactoryNew())
    library = u.MaterialEditingLibrary
    library.delete_all_material_expressions(material)
    material.set_editor_property('used_with_skeletal_mesh', True)
    create = library.create_material_expression
    color = create(material, u.MaterialExpressionVectorParameter, -600, 0)
    color.set_editor_property('parameter_name', 'Finish Color')
    metal = create(material, u.MaterialExpressionScalarParameter, -600, 170)
    metal.set_editor_property('parameter_name', 'Metallic')
    rough = create(material, u.MaterialExpressionScalarParameter, -600, 320)
    rough.set_editor_property('parameter_name', 'Roughness')
    rough.set_editor_property('default_value', .45)
    light = create(material, u.MaterialExpressionScalarParameter, -600, 470)
    light.set_editor_property('parameter_name', 'Indicator Intensity')
    emissive = create(material, u.MaterialExpressionMultiply, -320, 470)
    library.connect_material_expressions(color, 'RGB', emissive, 'A')
    library.connect_material_expressions(light, '', emissive, 'B')
    for expression, output, destination in (
        (color, 'RGB', u.MaterialProperty.MP_BASE_COLOR),
        (metal, '', u.MaterialProperty.MP_METALLIC),
        (rough, '', u.MaterialProperty.MP_ROUGHNESS),
        (emissive, '', u.MaterialProperty.MP_EMISSIVE_COLOR),
    ):
        assert library.connect_material_property(expression, output, destination), destination
    library.recompile_material(material)
    assert LIBRARY.save_loaded_asset(material, False)

    result = {}
    for name, (rgb, metallic, roughness, intensity) in FINISHES.items():
        instance = asset('MI_Armory' + name, folder, u.MaterialInstanceConstant,
                         u.MaterialInstanceConstantFactoryNew())
        library.set_material_instance_parent(instance, material)
        library.set_material_instance_vector_parameter_value(instance, 'Finish Color', u.LinearColor(*rgb, 1))
        for parameter, value in (('Metallic', metallic), ('Roughness', roughness),
                                 ('Indicator Intensity', intensity)):
            library.set_material_instance_scalar_parameter_value(instance, parameter, value)
        library.update_material_instance(instance)
        assert LIBRARY.save_loaded_asset(instance, False)
        result[name] = instance
    return result


def export_rig(mesh, path):
    opts = u.GLTFExportOptions()
    opts.set_editor_property('bake_material_inputs', u.GLTFMaterialBakeMode.DISABLED)
    task = u.AssetExportTask()
    task.object = mesh
    task.exporter = u.GLTFSkeletalMeshExporter()
    task.filename = str(path)
    task.automated = True
    task.prompt = False
    task.replace_identical = True
    task.options = opts
    assert u.Exporter.run_asset_export_task(task), mesh


def import_mesh(path, original):
    pipeline = u.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property('use_source_name_for_asset', True)
    skin_settings = pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties')
    skin_settings.set_editor_property('skeleton', original.skeleton)
    pipeline.get_editor_property('mesh_pipeline').set_editor_property('create_physics_asset', False)
    animation = pipeline.get_editor_property('animation_pipeline')
    animation.set_editor_property('import_animations', False)
    materials = pipeline.get_editor_property('material_pipeline')
    materials.set_editor_property('import_materials', False)
    options = u.InterchangePipelineStackOverride()
    options.add_pipeline(pipeline)
    task = u.AssetImportTask()
    task.filename = str(path)
    task.destination_path = DESTINATION
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = False
    task.options = options
    TOOLS.import_asset_tasks([task])
    mesh, = [obj for obj in task.get_objects() if isinstance(obj, u.SkeletalMesh)]
    assert mesh.skeleton == original.skeleton, (mesh, mesh.skeleton, original.skeleton)
    return mesh


def check_rig(mesh, original):
    source = u.SkeletalMeshComponent()
    source.set_skeletal_mesh_asset(original)
    imported = u.SkeletalMeshComponent()
    imported.set_skeletal_mesh_asset(mesh)
    assert imported.get_num_bones() == source.get_num_bones(), mesh
    for index in range(source.get_num_bones()):
        name = source.get_bone_name(index)
        other = imported.get_bone_index(name)
        assert other >= 0 and source.get_parent_bone(name) == imported.get_parent_bone(name), (mesh, name)
        a = source.get_ref_pose_transform(index)
        b = imported.get_ref_pose_transform(other)
        assert a.translation.distance(b.translation) < .015, (mesh, name, a, b)
        assert a.scale3d.distance(b.scale3d) < .001, (mesh, name, a, b)
        assert abs(sum(x*y for x, y in zip(a.rotation.to_tuple(), b.rotation.to_tuple()))) > .9999, (mesh, name, a, b)


def copy_sockets(mesh, original):
    sockets = []
    for index in range(original.num_sockets()):
        socket = original.get_socket_by_index(index)
        name = socket.get_editor_property('socket_name')
        if mesh.find_socket(name):
            continue
        location = socket.get_editor_property('relative_location')
        rotation = socket.get_editor_property('relative_rotation')
        scale = socket.get_editor_property('relative_scale')
        sockets.append(dict(name=str(name), bone=str(socket.get_editor_property('bone_name')), props={
            'RelativeLocation': f'(X={location.x},Y={location.y},Z={location.z})',
            'RelativeRotation': f'(Pitch={rotation.pitch},Yaw={rotation.yaw},Roll={rotation.roll})',
            'RelativeScale': f'(X={scale.x},Y={scale.y},Z={scale.z})',
        }))
    run('robot_sockets', mesh.get_path_name(), sockets=sockets)
    assert mesh.find_socket('Muzzle'), mesh


def build_models(palette):
    meshes = {}
    for key, (name, design) in DESIGNS.items():
        original = u.load_asset(REFERENCES[key])
        source, target = SCRATCH / f'{key}-rig.glb', SCRATCH / f'{name}.glb'
        export_rig(original, source)
        model = design()
        write_weapon(model, name, source, target)
        mesh = import_mesh(target, original)
        check_rig(mesh, original)
        copy_sockets(mesh, original)
        slots = mesh.get_editor_property('materials')
        assert len(slots) == len(model.sections), (mesh, len(slots), list(model.sections))
        for index, slot in enumerate(slots):
            finish = str(slot.material_slot_name)
            assert finish in model.sections, (mesh, finish, list(model.sections))
            slot.material_interface = palette[finish]
            slots[index] = slot
        mesh.set_editor_property('materials', slots)
        assert LIBRARY.save_loaded_asset(mesh, False), mesh
        meshes[key] = mesh.get_path_name()
    return meshes


def remove_legacy_material_overrides():
    # Use the equipped mesh's slots so finish changes are visible in game.
    name = 'ConfigureAlphaPresentation'
    graph = inspect_graph(MASTER, name)
    nodes = {node['id']: node for node in graph['nodes']}
    obsolete = {node['id'] for node in nodes.values() if node.get('function') == 'SetMaterial'}
    if not obsolete:
        return
    assert len(obsolete) == 3, obsolete

    def execution_edge(node, direction, pin):
        edge, = [e for e in node['edges'] if e['direction'] == direction and e['pin'] == pin]
        return edge

    links = []
    for key in sorted(obsolete):
        start = execution_edge(nodes[key], 'in', 'execute')
        if start['node'] in obsolete:
            continue
        end = execution_edge(nodes[key], 'out', 'then')
        while end['node'] in obsolete:
            end = execution_edge(nodes[end['node']], 'out', 'then')
        links.append([start['node'], start['other_pin'], end['node'], end['other_pin']])
    run('graph', MASTER, graph=name, clear=False, remove_guids=sorted(obsolete), nodes=[], links=links)


def equip(meshes):
    remove_legacy_material_overrides()
    changes = {
        MASTER: {'AlphaPistolStyleMesh': meshes['pistol'], 'AlphaLongGunMesh': meshes['rifle']},
        WEAPONS + 'BP_SKM_Pistol': {'AlphaPistolStyleMesh': meshes['pistol']},
        WEAPONS + 'BP_KA47_X': {'AlphaLongGunMesh': meshes['rifle']},
        WEAPONS + 'BP_Shotgun': {'AlphaLongGunMesh': meshes['shotgun']},
        WEAPONS + 'BP_MachineGun': {'AlphaLongGunMesh': meshes['machinegun']},
    }
    for path, props in changes.items():
        run('defaults', path, props=props)
        defaults = u.get_default_object(u.load_class(None, cls(path)))
        for key, expected in props.items():
            assert defaults.get_editor_property(key).get_path_name() == expected, (path, key, expected)
        save(path)


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    (ROOT / 'Saved/GroupB').mkdir(parents=True, exist_ok=True)
    equip(build_models(finishes()))
    u.log('Ghost Protocol armory saved and assigned to the Alpha loadout')


if __name__ == '__main__':
    main()

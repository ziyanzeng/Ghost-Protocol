"""Fit the imported shop weapon meshes to the existing long-gun presentation."""
from pathlib import Path
import sys

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT / 'Tools/Alpha'), str(ROOT / 'Tools/GroupB')]
from add_shop_weapons import MASTER, MACHINE_GUN, SHOTGUN, edge, node_with, save, variable
from blueprint_patches import inspect_graph
from graph import Graph, MATH, Pin, run, signature

ARMORY = '/Game/RelayNine/Armory'
KA47 = ARMORY + '/Deadghost/SK_DeadghostKA47.SK_DeadghostKA47'
MESH_COMPONENT = '/Script/Engine.SkeletalMeshComponent'
ANIMATION = '/Script/Engine.AnimSequence'
VECTOR = '/Script/CoreUObject.Vector'
ROTATOR = '/Script/CoreUObject.Rotator'


def link(graph, pin, node, name):
    graph.links.append([pin.node, pin.name, node['id'], name])


def chain(start, description):
    return node_with(description, id=edge(start, 'then')['node'])


def branch_before(graph, start, end, condition, action):
    """Handle an imported art case and rejoin after an existing graph section."""
    graph.tail = [Pin(e['node'], e['other_pin']) for e in start['edges']
                  if e['pin'] == 'execute' and e['direction'] == 'in']
    assert graph.tail, start['title']
    branch = graph.exec(graph.bind(graph.node('branch'), {'Condition': condition}))
    graph.tail = [branch.out('then')]
    action(graph)
    exit_edges = [e for e in end['edges'] if e['pin'] == 'then' and e['direction'] == 'out']
    graph.links.extend([pin.node, pin.name, e['node'], e['other_pin']]
                       for pin in graph.tail for e in exit_edges)
    link(graph, branch.out('else'), start, 'execute')


def reset_pose(graph):
    graph.call('ResetImportedLongGunPose')


def configure():
    description = inspect_graph(MASTER, 'ConfigureAlphaPresentation')
    gun = node_with(description, function='SetSkeletalMeshAsset', object_NewMesh=KA47)
    arms = node_with(description, function='SetAnimInstanceClass',
                     object_NewClass='/Game/Alpha/Weapons/Presentation/ABP_AlphaRifleHands.ABP_AlphaRifleHands_C')
    assert arms
    graph = Graph(MASTER, description['name'])
    link(graph, graph.get('AlphaLongGunMesh'), gun, 'NewMesh')
    # The rifle arms graph already supplies movement, firing and reload poses.
    # Only the gun attachment below takes the mesh-specific grip offsets.
    transforms = [n for n in description['nodes'] if n.get('function') == 'K2_SetRelativeLocationAndRotation']
    transform = next(n for n in transforms if any(
        p['name'] == 'NewLocation' and '-8.6637' in p['default'] for p in n['pins']))
    link(graph, graph.get('AlphaLongGunLocation'), transform, 'NewLocation')
    link(graph, graph.get('AlphaLongGunRotation'), transform, 'NewRotation')

    idle = next(n for n in description['nodes'] if n.get('function') == 'PlayAnimation'
                and '/AS_Weapon_Rifle_Idle.' in n.get('object_NewAnimToPlay', ''))
    first = idle
    while True:
        previous = node_with(description, id=edge(first, 'execute', 'in')['node'])
        if previous.get('function') != 'SetMaterial':
            break
        first = previous
    assert first != idle
    branch_before(graph, first, idle, graph.get('AlphaImportedLongGun'), reset_pose)
    graph.build(clear=False)


def reload_animation():
    description = inspect_graph(MASTER, 'StartAlphaReloadPresentation')
    play = node_with(description, function='PlayAlphaReloadPresentation')
    graph = Graph(MASTER, description['name'])
    graph.tail = [Pin(e['node'], e['other_pin']) for e in play['edges']
                  if e['pin'] == 'execute' and e['direction'] == 'in']
    assert graph.tail
    graph.if_(graph.get('AlphaImportedLongGun'),
              lambda: graph.set('AlphaMechanicsClip', graph.get('AlphaLongGunCycle')))
    for pin in graph.tail:
        link(graph, pin, play, 'execute')
    graph.build(clear=False)

    description = inspect_graph(MASTER, 'FinishAlphaReloadPresentation')
    idle = next(n for n in description['nodes'] if n.get('function') == 'PlayAnimation'
                and '/AS_Weapon_Rifle_Idle.' in n.get('object_NewAnimToPlay', ''))
    graph = Graph(MASTER, description['name'])
    branch_before(graph, idle, idle, graph.get('AlphaImportedLongGun'), reset_pose)
    graph.build(clear=False)


def fire_animation():
    description = inspect_graph(MASTER, 'PlayAlphaFirePresentation')
    rifle_fire = next(n for n in description['nodes'] if n.get('function') == 'PlayAnimation'
                      and '/AS_Weapon_Rifle_Fire.' in n.get('object_NewAnimToPlay', ''))
    end = chain(rifle_fire, description)
    assert end.get('function') == 'SetPlayRate'
    graph = Graph(MASTER, description['name'])

    def fire(g):
        def pump():
            clip = g.get('AlphaLongGunCycle')
            configured_interval = g.op('Divide_DoubleDouble', g.get('Base Shot Interval'),
                                       g.pure(MATH, 'FMax', A=g.get('Fire Rate Multiplier'), B=.01))
            duration = g.pure(MATH, 'FMax', A=configured_interval, B=.05)
            length = g.pure('/Script/Engine.AnimSequenceBase', 'GetPlayLength', self=clip)
            g.do(MESH_COMPONENT, 'PlayAnimation', self=g.self, NewAnimToPlay=clip, bLooping=False)
            g.do(MESH_COMPONENT, 'SetPlayRate', self=g.self, Rate=g.op('Divide_DoubleDouble', length, duration))

        g.if_(g.op('Greater_IntInt', g.get('PelletsPerShot'), 0), pump)

    branch_before(graph, rifle_fire, end, graph.get('AlphaImportedLongGun'), fire)
    graph.build(clear=False)


def enable_skeletal_materials():
    """Save instance-level usage so the imported materials render in packaged builds."""
    usage = next(getattr(unreal.MaterialUsage, name) for name in dir(unreal.MaterialUsage)
                 if name.endswith('SKELETAL_MESH'))
    library = unreal.MaterialEditingLibrary
    for path in unreal.EditorAssetLibrary.list_assets(ARMORY + '/ShopWeapons', recursive=True):
        asset = unreal.load_asset(path)
        if not isinstance(asset, unreal.MaterialInstanceConstant):
            continue
        library.set_material_usage_override(asset, usage, True, True)
        assert library.has_material_usage(asset, usage), path
        save(path.split('.', 1)[0])


def fit_assets(grip_rotation, specs):
    for blueprint, name, muzzle, offset in specs:
        folder = f'{ARMORY}/ShopWeapons/{name}/SK_{name}/SkeletalMeshes'
        mesh = f'{folder}/SK_{name}'
        animation = f'{mesh}_Anim'
        assert isinstance(unreal.load_asset(mesh), unreal.SkeletalMesh)
        assert isinstance(unreal.load_asset(animation), unreal.AnimSequence)
        run('robot_sockets', mesh, sockets=[dict(
            name='Muzzle', bone='root', props={'RelativeLocation': muzzle,
                                                 'RelativeRotation': '(Pitch=0,Yaw=90,Roll=0)'})])
        run('defaults', blueprint, props={
            'AlphaRiflePresentation': 'true',
            'AlphaImportedLongGun': 'true',
            'AlphaLongGunMesh': mesh + f'.SK_{name}',
            'AlphaLongGunCycle': animation + f'.SK_{name}_Anim',
            'AlphaLongGunLocation': offset,
            'AlphaLongGunRotation': grip_rotation,
        })
        save(mesh)


def main():
    (ROOT / 'Saved/GroupB').mkdir(parents=True, exist_ok=True)
    before = run('inspect', MASTER)
    assert not any(v['name'] == 'AlphaImportedLongGun' for v in before['variables'])
    enable_skeletal_materials()
    rifle_rotation = unreal.Quat(-.1005, -.0861, .9863, .0983).rotator()
    fitted_rotation = unreal.MathLibrary.compose_rotators(unreal.Rotator(yaw=-90), rifle_rotation)
    rotation = lambda r: f'(Pitch={r.pitch},Yaw={r.yaw},Roll={r.roll})'
    for name, kind, value, subtype in (
        ('AlphaImportedLongGun', 'bool', 'false', ''),
        ('AlphaLongGunMesh', 'object', KA47, '/Script/Engine.SkeletalMesh'),
        ('AlphaLongGunCycle', 'object', 'None', ANIMATION),
        ('AlphaLongGunLocation', 'struct', '(X=-8.6637,Y=2.8387,Z=.8274)', VECTOR),
        ('AlphaLongGunRotation', 'struct', rotation(rifle_rotation), ROTATOR),
    ):
        variable(MASTER, name, kind, value, subtype, category='Alpha | Presentation')

    signature(MASTER, 'ResetImportedLongGunPose')
    graph = Graph(MASTER, 'ResetImportedLongGunPose')
    graph.do(MESH_COMPONENT, 'PlayAnimation', self=graph.self,
             NewAnimToPlay=graph.get('AlphaLongGunCycle'), bLooping=False)
    graph.do(MESH_COMPONENT, 'SetPlayRate', self=graph.self, Rate=1)
    graph.do(MESH_COMPONENT, 'SetPosition', self=graph.self, InPos=0, bFireNotifies=False)
    graph.do(MESH_COMPONENT, 'Stop', self=graph.self)
    graph.build()

    configure()
    reload_animation()
    fire_animation()
    fit_assets(rotation(fitted_rotation), (
        (SHOTGUN, 'PumpShotgun', '(X=0,Y=68,Z=10.8)', '(X=-8.6637,Y=2.8387,Z=.8274)'),
        (MACHINE_GUN, 'LightMachineGun', '(X=0,Y=72.8,Z=10.6)', '(X=-8.6637,Y=2.8387,Z=.8274)'),
    ))
    after = {g['name']: {n['id'] for n in g['nodes']} for g in run('inspect', MASTER)['graphs']}
    for graph in before['graphs']:
        assert {n['id'] for n in graph['nodes']} <= after[graph['name']], graph['name']
    for blueprint in (MASTER, SHOTGUN, MACHINE_GUN):
        run('compile', blueprint)
        save(blueprint)
    unreal.log('Shop weapon meshes, sockets and animation links saved')


if __name__ == '__main__':
    main()

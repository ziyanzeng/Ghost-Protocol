"""Add two purchasable components to the formal Alpha Blueprint inventory.

Run once in UE 5.8 with the built GroupBEditor helper. Existing graph nodes
are retained and the named assets are saved only after the edits compile.
"""
import json
from pathlib import Path
import sys

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT / 'Tools/GroupB'), str(ROOT / 'Tools/Alpha')]
from graph import ARRAY, GAME, MATH, SYS, Graph, Pin, cls, param, run, signature
from blueprint_patches import inspect_graph

WEAPONS = '/Game/_Project/Props/Weapons/'
MASTER = WEAPONS + 'BP_WeaponMaster'
PISTOL = WEAPONS + 'BP_SKM_Pistol'
SHOTGUN = WEAPONS + 'BP_Shotgun'
MACHINE_GUN = WEAPONS + 'BP_MachineGun'
SLOTS = WEAPONS + 'Enum_WeaponClass'
PLAYER = '/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
WALLET = '/Game/GroupC/Core/BP_PlayerState'
MENU = '/Game/GroupC/UI/WBP_ShopMenu'
ROW = '/Game/GroupC/UI/WBP_ShopItemRow'
HUD = '/Game/GroupC/UI/WBP_GameplayHUD'
TABLE = '/Game/GroupC/Data/DT_AlphaShopItems'
CAMERA = '/Script/Engine.PlayerCameraManager'
STRING = '/Script/Engine.KismetStringLibrary'

ITEMS = (
    ('Shotgun', 'SHOTGUN', SHOTGUN, 300,
     'Pump-action spread. Delivers its highest damage at close range. [3] to equip.'),
    ('MachineGun', 'MACHINE GUN', MACHINE_GUN, 450,
     'Fast automatic fire and a 75-round magazine. [4] to equip.'),
)


def edge(node, pin, direction='out'):
    matches = [e for e in node['edges'] if e['pin'] == pin and e['direction'] == direction]
    assert len(matches) == 1, (node['title'], pin, matches)
    return matches[0]


def node_with(graph, **fields):
    matches = [node for node in graph['nodes']
               if all(node.get(key) == value for key, value in fields.items())]
    assert len(matches) == 1, (graph['name'], fields, len(matches))
    return matches[0]


def connect_input(graph, node, pin, value):
    graph.links.append([value.node, value.name, node['id'], pin])


def array_get(graph, array, index):
    return graph.pure(ARRAY, 'Array_Get', TargetArray=array, Index=index).out('Item')


def both(graph, first, second):
    return graph.op('BooleanAND', first, second)


def item_matches(graph, item_id, name):
    return graph.op('EqualEqual_NameName', item_id, name)


def extra_weapon(graph, item_id):
    return graph.op('BooleanOR', item_matches(graph, item_id, 'Shotgun'),
                    item_matches(graph, item_id, 'MachineGun'))


def variable(asset, name, kind, value, subtype='', container='', category='Alpha | Weapons'):
    run('var', asset, name=name, type=kind, default=str(value), subtype=subtype,
        category=category, container=container)


def save(asset):
    file = ROOT / 'Content' / (asset.removeprefix('/Game/') + '.uasset')
    if file.exists():
        file.chmod(file.stat().st_mode | 0o200)
    assert unreal.EditorAssetLibrary.save_asset(asset, only_if_is_dirty=False), asset


def conditional_return(asset, function, condition, action=None, outputs=(), values=None):
    """Intercept one case at entry and preserve the existing execution path."""
    current = inspect_graph(asset, function)
    entry = node_with(current, node_class='K2Node_FunctionEntry')
    old = edge(entry, 'then')
    graph = Graph(asset, function)
    branch = graph.exec(graph.bind(graph.node('branch'), {'Condition': condition(graph)}))
    graph.tail = [branch.out('then')]
    if action is not None:
        action(graph)
    graph.exec(graph.bind(graph.node('return', outputs=list(outputs)), values(graph) if values else {}))
    graph.links.append([branch.node, 'else', old['node'], old['other_pin']])
    graph.build(clear=False)


def extend_master():
    for name, kind, value in (
        ('AlphaWeaponLabel', 'string', ''),
        ('AlphaFixedFireMode', 'bool', 'false'),
        ('PelletsPerShot', 'int', 0),
        ('PelletSpreadDegrees', 'float', 4.5),
        ('PelletFalloffStartCm', 'float', 500),
        ('PelletFalloffEndCm', 'float', 1500),
        ('PelletMinimumDamageFraction', 'float', 0.25),
    ):
        variable(MASTER, name, kind, value)

    pistol_mesh = '/Game/RelayNine/Armory/Animations/SK_FP_Pistol.SK_FP_Pistol'
    variable(MASTER, 'AlphaPistolStyleMesh', 'object', pistol_mesh, '/Script/Engine.SkeletalMesh',
             category='Alpha | Presentation')
    presentation = inspect_graph(MASTER, 'ConfigureAlphaPresentation')
    set_mesh = node_with(presentation, function='SetSkeletalMeshAsset', object_NewMesh=pistol_mesh)
    graph = Graph(MASTER, 'ConfigureAlphaPresentation')
    connect_input(graph, set_mesh, 'NewMesh', graph.get('AlphaPistolStyleMesh'))
    graph.build(clear=False)

    vector = '/Script/CoreUObject.Vector'
    signature(MASTER, 'TraceAlphaPellet', [param('Origin', 'struct', vector), param('Direction', 'struct', vector)])
    graph = Graph(MASTER, 'TraceAlphaPellet')
    direction = graph.pure(
        MATH, 'RandomUnitVectorInConeInDegreesFromStream', Stream=graph.get('AlphaSpreadStream'),
        ConeDir=graph.inp('Direction'), ConeHalfAngleInDegrees=graph.get('PelletSpreadDegrees'))
    travel = graph.op('Multiply_VectorFloat', direction, graph.get('Range'))
    ray = graph.do(
        SYS, 'LineTraceSingle', Start=graph.inp('Origin'),
        End=graph.op('Add_VectorVector', graph.inp('Origin'), travel),
        TraceChannel='TraceTypeQuery1', bTraceComplex=False, bIgnoreSelf=True, DrawDebugType='None')
    hit = graph.pure(GAME, 'BreakHitResult', Hit=ray.out('OutHit'))
    victim = hit.out('HitActor')
    falloff_end = graph.pure(
        MATH, 'FMax', A=graph.get('PelletFalloffEndCm'),
        B=graph.op('Add_DoubleDouble', graph.get('PelletFalloffStartCm'), 1))
    fraction = graph.pure(
        MATH, 'MapRangeClamped', Value=hit.out('Distance'),
        InRangeA=graph.get('PelletFalloffStartCm'), InRangeB=falloff_end, OutRangeA=1,
        OutRangeB=graph.pure(MATH, 'FClamp', Value=graph.get('PelletMinimumDamageFraction'), Min=0, Max=1))
    damage = graph.op('Multiply_DoubleDouble', graph.get('Damage'), graph.get('Damage Multiplier'))
    graph.if_(graph.valid(victim), lambda: graph.call(
        'ResolveProjectileHit', HitActor=victim, HitComponent=hit.out('HitComponent'),
        ImpactPoint=hit.out('ImpactPoint'), ShotDamage=graph.op('Multiply_DoubleDouble', damage, fraction)))
    graph.build()

    signature(MASTER, 'FireAlphaPellets')
    graph = Graph(MASTER, 'FireAlphaPellets')
    camera = graph.pure(GAME, 'GetPlayerCameraManager', PlayerIndex=0)
    origin = graph.pure(CAMERA, 'GetCameraLocation', self=camera)
    direction = graph.pure(MATH, 'GetForwardVector', InRot=graph.pure(CAMERA, 'GetCameraRotation', self=camera))
    count = graph.pure(MATH, 'Clamp', Value=graph.get('PelletsPerShot'), Min=1, Max=16)
    last = graph.op('Subtract_IntInt', count, 1)
    loop = graph.bind(graph.node('macro', name='ForLoop'), {'FirstIndex': 0, 'LastIndex': last})
    graph.exec(loop, inp='execute', out='LoopBody')
    graph.call('TraceAlphaPellet', Origin=origin, Direction=direction)
    graph.node('comment', text='One accepted shot spends one shell and applies recoil once. Each pellet draws spread and uses the existing hit resolution.', x=-350, y=-450, w=2200, h=135)
    graph.build()

    conditional_return(
        MASTER, 'FireFromCamera', lambda g: g.op('Greater_IntInt', g.get('PelletsPerShot'), 0),
        lambda g: g.call('FireAlphaPellets'))
    conditional_return(MASTER, 'CycleFireMode', lambda g: g.get('AlphaFixedFireMode'))


def create_weapons(shotgun_slot, machine_gun_slot):
    for path, slot, props in (
        (SHOTGUN, shotgun_slot, {
            'AlphaWeaponLabel': 'SHOTGUN', 'Damage': 14, 'Range': 1800,
            'Magazine Ammo': 8, 'Magazine Capacity': 8, 'Reserve Ammo': 72,
            'Base Shot Interval': 0.78, 'Base Reload Seconds': 2.25, 'Fire Mode': 0,
            'PelletsPerShot': 8, 'AlphaRecoilPitchByMode': '(2.4,2.4,2.4)',
            'AlphaRecoilYawByMode': '(0.30,0.30,0.30)',
        }),
        (MACHINE_GUN, machine_gun_slot, {
            'AlphaWeaponLabel': 'MACHINE GUN', 'Damage': 18, 'Range': 9000,
            'Magazine Ammo': 75, 'Magazine Capacity': 75, 'Reserve Ammo': 300,
            'Base Shot Interval': 0.075, 'Base Reload Seconds': 3.1, 'Fire Mode': 2,
            'AlphaRecoilAutomaticRamp': 'true', 'AlphaRecoilPitchByMode': '(1.05,1.05,1.05)',
            'AlphaRecoilYawByMode': '(0.23,0.23,0.23)', 'AlphaRecoilDelayByMode': '(0.35,0.35,0.35)',
            'AlphaRecoilRecoveryByMode': '(3.5,3.5,3.5)', 'AlphaRecoilSpreadByMode': '(0.32,0.32,0.32)',
        }),
    ):
        assert unreal.EditorAssetLibrary.duplicate_asset(PISTOL, path), path
        run('defaults', path, props={key: str(value) for key, value in {
            'Weapon Class': slot, 'AlphaFixedFireMode': 'true', **props
        }.items()})


def build_weapon_cycle():
    graph = Graph(PLAYER, 'CycleAlphaOwnedWeapons')
    order = graph.get('AlphaWeaponSlots')
    size = graph.pure(ARRAY, 'Array_Length', TargetArray=order)
    index = graph.pure(ARRAY, 'Array_Find', TargetArray=order,
                       ItemToFind=graph.get('Current Weapon Class'))
    loop = graph.bind(graph.node('macro', name='ForLoopWithBreak'), {'FirstIndex': 1, 'LastIndex': size})
    graph.exec(loop, inp='execute', out='LoopBody')
    candidate = graph.op('Percent_IntInt', graph.op('Add_IntInt', index, loop.out('Index')), size)
    slot = array_get(graph, order, candidate)
    owned = graph.call('Get Weapon of Type', **{'Weapon Type': slot}).out('Current Weapon of Type')
    other = graph.op('NotEqual_ObjectObject', owned, graph.get('Active Weapon Component'))

    def equip():
        selected = graph.call('SelectTeamWeapon', WeaponType=slot)
        graph.links.append([selected.node, 'then', loop.node, 'Break'])
        graph.tail = []

    graph.if_(both(graph, graph.valid(owned), other), equip)
    graph.node('comment', text='Select the next owned component in numeric slot order. Empty slots and the equipped weapon are skipped.', x=-400, y=-450, w=2200, h=135)
    graph.build()


def extend_inventory(shotgun_slot, machine_gun_slot):
    slots = ('NewEnumerator1', 'NewEnumerator2', shotgun_slot, machine_gun_slot)
    variable(PLAYER, 'AlphaWeaponSlots', 'byte', '(' + ','.join(slots) + ')',
             SLOTS + '.Enum_WeaponClass', 'array', 'Alpha | Inventory')
    variable(PLAYER, 'CurrMachineGunAmmo', 'int', 0, category='Alpha | Inventory')
    signature(PLAYER, 'CycleAlphaOwnedWeapons')
    build_weapon_cycle()
    conditional_return(PLAYER, 'SwapComponentWeapon', lambda g: g.get('AlphaRunActive'),
                       lambda g: g.call('CycleAlphaOwnedWeapons'))

    graph = Graph(PLAYER)
    for key, slot in zip(('Three', 'Four'), slots[2:]):
        graph.key(key)
        graph.if_(graph.get('AlphaRunActive'), lambda slot=slot: graph.call('SelectTeamWeapon', WeaponType=slot))
    graph.build(clear=False)

    graph = Graph(PLAYER, 'RefreshTeamWeaponState')
    current = inspect_graph(PLAYER, 'RefreshTeamWeaponState')
    shotgun_reset = node_with(current, title='Set CurrShotgunAmmo')
    next_node = edge(shotgun_reset, 'then')
    graph.tail = [Pin(shotgun_reset['id'], 'then')]
    graph.set('CurrMachineGunAmmo', 0)
    for name, slot in zip(('CurrShotgunAmmo', 'CurrMachineGunAmmo'), slots[2:]):
        gun = graph.call('Get Weapon of Type', **{'Weapon Type': slot}).out('Current Weapon of Type')
        graph.if_(graph.valid(gun), lambda name=name, gun=gun:
                  graph.set(name, graph.get('Magazine Ammo', gun, cls(MASTER))))
    graph.links.extend([p.node, p.name, next_node['node'], next_node['other_pin']] for p in graph.tail)
    graph.build(clear=False)


def extend_shop():
    table = unreal.load_asset(TABLE)
    rows = json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(table))
    wallet_class = unreal.EditorAssetLibrary.load_blueprint_class(WALLET)
    wallet = unreal.get_default_object(wallet_class)
    ids = list(map(str, wallet.get_editor_property('AlphaItemIds')))
    kinds = list(wallet.get_editor_property('AlphaItemKinds'))
    levels = list(wallet.get_editor_property('AlphaItemLevels'))
    assert ids == [row['Name'] for row in rows]
    assert len(ids) == len(kinds) == len(levels)
    new_ids = [item[0] for item in ITEMS]
    assert not set(ids).intersection(new_ids)
    rows.extend(dict(Name=name, DisplayName=label, Description=description, Cost=price,
                     Enabled=True, WeaponClass='None')
                for name, label, _, price, description in ITEMS)
    assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(
        table, json.dumps(rows), table.get_editor_property('row_struct'))

    for name, _, path, _, _ in ITEMS:
        variable(WALLET, 'Alpha' + name + 'Class', 'class', cls(path), cls(MASTER),
                 category='Alpha | Shop')
    run('defaults', WALLET, props={
        'AlphaItemIds': '(' + ','.join(ids + new_ids) + ')',
        'AlphaItemKinds': '(' + ','.join(map(str, kinds + [-1] * len(ITEMS))) + ')',
        'AlphaItemLevels': '(' + ','.join(map(str, levels + [0] * len(ITEMS))) + ')',
    })

    component_class = param('WeaponClass', 'class', cls(MASTER))
    signature(WALLET, 'GetAlphaCatalogueWeaponClass', [param('ItemId', 'name')], [component_class])
    graph = Graph(WALLET, 'GetAlphaCatalogueWeaponClass')

    def return_class(name):
        graph.exec(graph.bind(graph.node('return', outputs=[component_class]),
                              {'WeaponClass': graph.get(name)}))
        graph.tail = []

    for name in new_ids:
        graph.if_(item_matches(graph, graph.inp('ItemId'), name),
                  lambda name=name: return_class('Alpha' + name + 'Class'))
    graph.ret(WeaponClass=graph.get('AlphaRifleClass'))
    graph.build()

    current = inspect_graph(WALLET, 'GrantAlphaCatalogueItem')
    cast = node_with(current, title='Cast To BP_ShooterCharacter')
    rifle_branch = edge(cast, 'then')
    branch = node_with(current, id=rifle_branch['node'])
    old_condition = edge(branch, 'Condition', 'in')
    graph = Graph(WALLET, 'GrantAlphaCatalogueItem')
    graph.tail = [Pin(cast['id'], 'then')]
    weapon_class = graph.call('GetAlphaCatalogueWeaponClass', ItemId=graph.inp('ItemId')).out('WeaponClass')
    graph.links.extend([p.node, p.name, branch['id'], rifle_branch['other_pin']] for p in graph.tail)
    connect_input(graph, branch, 'Condition',
                  graph.op('BooleanOR', Pin(old_condition['node'], old_condition['other_pin']),
                           extra_weapon(graph, graph.inp('ItemId'))))
    connect_input(graph, node_with(current, function='IsValidClass'), 'Class', weapon_class)
    connect_input(graph, node_with(current, function='GrantComponentWeapon'), 'WeaponClass', weapon_class)
    graph.build(clear=False)


def extend_hud():
    current = inspect_graph(HUD, 'UpdateAlphaFieldHUD')
    graph = Graph(HUD, 'UpdateAlphaFieldHUD')
    def text_node(widget):
        return next(node for node in current['nodes'] if node.get('function') == 'SetText'
                    and any(e['pin'] == 'self' and e['other_pin'] == widget for e in node['edges']))

    label_text = node_with(current, id=edge(text_node('AlphaFieldWeaponName'), 'InText', 'in')['node'])
    old_label = edge(label_text, 'InString', 'in')
    rifle = node_with(current, title='Get AlphaRiflePresentation')
    active = edge(rifle, 'self', 'in')
    component = Pin(active['node'], active['other_pin'])
    custom_label = graph.get('AlphaWeaponLabel', component, cls(MASTER))
    has_label = graph.pure(STRING, 'NotEqual_StrStr', A=custom_label, B='')
    label = graph.pure(MATH, 'SelectString', A=custom_label,
                       B=Pin(old_label['node'], old_label['other_pin']), bPickA=has_label)
    connect_input(graph, label_text, 'InString', label)

    mode_text = node_with(current, id=edge(text_node('AlphaFieldFireModeLabel'), 'InText', 'in')['node'])
    old_mode = edge(mode_text, 'InString', 'in')
    pump = graph.op('Greater_IntInt', graph.get('PelletsPerShot', component, cls(MASTER)), 0)
    mode = graph.pure(MATH, 'SelectString', A='PUMP', B=Pin(old_mode['node'], old_mode['other_pin']),
                      bPickA=pump)
    connect_input(graph, mode_text, 'InString', mode)
    controls = graph.pure('/Script/Engine.KismetTextLibrary', 'Conv_StringToText', InString=(
        'WASD Move | Shift Sprint | Alt Dash | Space Jump\n'
        'LMB Fire | R Reload | 1-4 Select | Q Cycle | B Fire Mode\n'
        'E Shop | Hold F Ready | Esc Pause'))
    connect_input(graph, text_node('ControlsText'), 'InText', controls)
    graph.build(clear=False)


def main():
    (ROOT / 'Saved/GroupB').mkdir(parents=True, exist_ok=True)
    for asset in (SHOTGUN, MACHINE_GUN):
        assert not unreal.EditorAssetLibrary.does_asset_exist(asset), asset
    originals = {asset: run('inspect', asset) for asset in (MASTER, PLAYER, WALLET, HUD)}
    assert 'FireAlphaPellets' not in [g['name'] for g in originals[MASTER]['graphs']]
    slots = run('append_enum_entries', SLOTS, expected=['Unarmed', 'Pistol', 'Assault Rifle'],
                names=['Shotgun', 'Machine Gun'])['entries']
    unreal.log('Four-weapon authoring: updating component firing.')
    extend_master()
    unreal.log('Four-weapon authoring: creating the shotgun and machine gun.')
    create_weapons(*slots)
    unreal.log('Four-weapon authoring: updating inventory, wallet and HUD.')
    extend_inventory(*slots)
    extend_shop()
    extend_hud()

    for asset, original in originals.items():
        current = {g['name']: {n['id'] for n in g['nodes']}
                   for g in run('inspect', asset)['graphs']}
        for graph in original['graphs']:
            assert {n['id'] for n in graph['nodes']} <= current[graph['name']], (asset, graph['name'])
    blueprints = (MASTER, SHOTGUN, MACHINE_GUN, PLAYER, WALLET, HUD, MENU, ROW)
    for asset in blueprints:
        run('compile', asset)
    for asset in (SLOTS, MASTER, SHOTGUN, MACHINE_GUN, PLAYER, TABLE, WALLET, HUD):
        save(asset)
    unreal.log('Four-weapon authoring: compilation and asset saves finished.')


if __name__ == '__main__':
    main()

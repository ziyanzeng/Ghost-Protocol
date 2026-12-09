"""Bind the two downloaded Fab effects packs to Alpha shop weapons."""
from pathlib import Path
import sys

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
sys.path[:0] = [str(ROOT / 'Tools/Alpha'), str(ROOT / 'Tools/GroupB')]
from add_shop_weapons import MASTER, MACHINE_GUN, SHOTGUN, edge, node_with, save, variable
from blueprint_patches import inspect_graph, prefix
from fix_shotgun_muzzle import SHOTGUN_MUZZLE, build_muzzle_asset
from graph import ACT, GAME, MATH, Graph, Pin, cls, param, run, signature

NIAGARA = '/Script/Niagara.NiagaraSystem'
NIAGARA_LIBRARY = '/Script/Niagara.NiagaraFunctionLibrary'
NIAGARA_COMPONENT = '/Script/Niagara.NiagaraComponent'
ACTOR_COMPONENT = '/Script/Engine.ActorComponent'
PRIMITIVE = '/Script/Engine.PrimitiveComponent'
SCENE = '/Script/Engine.SceneComponent'
VECTOR = '/Script/CoreUObject.Vector'
EPIC_WEAPONS = '/Game/NiagaraExamples/FX_Weapons'
EPIC_MUZZLE = EPIC_WEAPONS + '/MuzzleFlashes/NS_MuzzleFlash'
CONCRETE_IMPACT = EPIC_WEAPONS + '/Impacts/NS_Impact_Concrete'
METAL_IMPACT = EPIC_WEAPONS + '/Impacts/NS_Impact_Metal'
ENEMY = '/Game/GroupB/Enemies/BP_EnemyBase'
SHIELD = '/Game/GroupB/Enemies/BP_RiotShield'


def build_muzzle():
    signature(MASTER, 'PlayAlphaNiagaraMuzzle')
    graph = Graph(MASTER, 'PlayAlphaNiagaraMuzzle')
    component = graph.do(
        NIAGARA_LIBRARY, 'SpawnSystemAttached',
        SystemTemplate=graph.get('AlphaNiagaraMuzzle'),
        AttachToComponent=graph.self, AttachPointName='Muzzle',
        Location='(X=0,Y=0,Z=0)', Rotation='(Pitch=0,Yaw=0,Roll=0)',
        LocationType='KeepRelativeOffset', bAutoDestroy=True, bAutoActivate=False,
        PoolingMethod='AutoRelease', bPreCullCheck=False)

    def configure():
        scale = graph.get('AlphaNiagaraMuzzleScale')
        graph.do(SCENE, 'SetRelativeScale3D', self=component,
                 NewScale3D=graph.pure(MATH, 'MakeVector', X=scale, Y=scale, Z=scale))
        graph.do(PRIMITIVE, 'SetFirstPersonPrimitiveType', self=component, Value='FirstPerson')
        graph.do(ACTOR_COMPONENT, 'Activate', self=component, bReset=True)

    graph.if_(graph.valid(component), configure)
    graph.build()

    current = inspect_graph(MASTER, 'PlayAlphaShotFeedback')
    original_flashes = [node for node in current['nodes']
                        if node.get('object_Class', '').endswith('BP_ShotFlash_C')]
    assert len(original_flashes) == 2
    counted = node_with(current, title='Set AlphaShotFeedbackCount')
    graph = Graph(MASTER, current['name'])
    muzzle = graph.get('AlphaNiagaraMuzzle')
    for original in original_flashes:
        graph.tail = [Pin(e['node'], e['other_pin']) for e in original['edges']
                      if e['pin'] == 'execute' and e['direction'] == 'in']
        assert graph.tail
        branch = graph.exec(graph.bind(graph.node('branch'), {'Condition': graph.valid(muzzle)}))
        graph.tail = [branch.out('then')]
        played = graph.call('PlayAlphaNiagaraMuzzle')
        graph.links.extend([
            [played.node, 'then', counted['id'], 'execute'],
            [branch.node, 'else', original['id'], 'execute'],
        ])
    graph.build(clear=False)


def build_impact():
    signature(MASTER, 'PlayAlphaNiagaraImpact', [
        param('HitActor', 'object', ACT),
        param('Point', 'struct', VECTOR),
        param('Normal', 'struct', VECTOR),
        param('Direction', 'struct', VECTOR),
    ])
    graph = Graph(MASTER, 'PlayAlphaNiagaraImpact')

    def emit(name):
        system = graph.get(name)
        component = graph.do(
            NIAGARA_LIBRARY, 'SpawnSystemAtLocation',
            WorldContextObject=graph.self, SystemTemplate=system,
            Location=graph.inp('Point'), Scale='(X=1,Y=1,Z=1)',
            Rotation='(Pitch=0,Yaw=0,Roll=0)',
            bAutoDestroy=True, bAutoActivate=False,
            PoolingMethod='AutoRelease', bPreCullCheck=True)

        def configure():
            graph.do(NIAGARA_COMPONENT, 'SetVariableVec3', self=component,
                     InVariableName='User.Hit Normal', InValue=graph.inp('Normal'))
            graph.do(NIAGARA_COMPONENT, 'SetVariableVec3', self=component,
                     InVariableName='User.Hit Direction', InValue=graph.inp('Direction'))
            graph.do(ACTOR_COMPONENT, 'Activate', self=component, bReset=True)

        graph.if_(graph.valid(component), configure)

    def impact():
        remaining = graph.op('Subtract_IntInt', graph.get('AlphaNiagaraImpactsRemaining'), 1)
        graph.set('AlphaNiagaraImpactsRemaining', remaining)
        hit_class = graph.pure(GAME, 'GetObjectClass', Object=graph.inp('HitActor'))
        is_enemy = graph.pure(MATH, 'ClassIsChildOf', TestClass=hit_class, ParentClass=cls(ENEMY))
        is_shield = graph.pure(MATH, 'ClassIsChildOf', TestClass=hit_class, ParentClass=cls(SHIELD))
        graph.if_(graph.op('BooleanOR', is_enemy, is_shield),
                  lambda: emit('AlphaNiagaraMetalImpact'),
                  lambda: emit('AlphaNiagaraConcreteImpact'))

    graph.if_(graph.op('Greater_IntInt', graph.get('AlphaNiagaraImpactsRemaining'), 0), impact)
    graph.build()

    prefix(MASTER, 'FireFromCamera',
           lambda g: g.set('AlphaNiagaraImpactsRemaining', g.get('AlphaNiagaraImpactsPerShot')))
    for name in ('FireFromCamera', 'TraceAlphaPellet'):
        current = inspect_graph(MASTER, name)
        hit = node_with(current, function='BreakHitResult')
        damage = node_with(current, function='ResolveProjectileHit')
        previous = edge(damage, 'execute', 'in')
        graph = Graph(MASTER, name)
        graph.tail = [Pin(previous['node'], previous['other_pin'])]
        direction = graph.pure(MATH, 'GetDirectionUnitVector',
                               From=Pin(hit['id'], 'TraceStart'), To=Pin(hit['id'], 'TraceEnd'))
        effect = graph.call('PlayAlphaNiagaraImpact', HitActor=Pin(hit['id'], 'HitActor'),
                            Point=Pin(hit['id'], 'ImpactPoint'), Normal=Pin(hit['id'], 'ImpactNormal'),
                            Direction=direction)
        graph.links.append([effect.node, 'then', damage['id'], 'execute'])
        graph.build(clear=False)


def object_path(asset):
    return unreal.load_asset(asset).get_path_name()


def main():
    (ROOT / 'Saved/GroupB').mkdir(parents=True, exist_ok=True)
    original = run('inspect', MASTER)
    assert not any(g['name'] == 'PlayAlphaNiagaraMuzzle' for g in original['graphs'])
    build_muzzle_asset()
    assert all(isinstance(unreal.load_asset(path), unreal.NiagaraSystem)
               for path in (SHOTGUN_MUZZLE, EPIC_MUZZLE, CONCRETE_IMPACT, METAL_IMPACT))
    for name, kind, default, subtype in (
        ('AlphaNiagaraMuzzle', 'object', 'None', NIAGARA),
        ('AlphaNiagaraMuzzleScale', 'float', 1, ''),
        ('AlphaNiagaraMetalImpact', 'object', object_path(METAL_IMPACT), NIAGARA),
        ('AlphaNiagaraConcreteImpact', 'object', object_path(CONCRETE_IMPACT), NIAGARA),
        ('AlphaNiagaraImpactsPerShot', 'int', 0, ''),
        ('AlphaNiagaraImpactsRemaining', 'int', 0, ''),
    ):
        variable(MASTER, name, kind, default, subtype, category='Alpha | Weapon Feedback')

    build_muzzle()
    build_impact()
    for weapon, muzzle, scale, impacts in (
        (SHOTGUN, SHOTGUN_MUZZLE, 0.75, 3),
        (MACHINE_GUN, EPIC_MUZZLE, 0.40, 1),
    ):
        run('defaults', weapon, props={
            'AlphaNiagaraMuzzle': object_path(muzzle),
            'AlphaNiagaraMuzzleScale': str(scale),
            'AlphaNiagaraImpactsPerShot': str(impacts),
        })

    after = {g['name']: {n['id'] for n in g['nodes']} for g in run('inspect', MASTER)['graphs']}
    for graph in original['graphs']:
        assert {node['id'] for node in graph['nodes']} <= after[graph['name']], graph['name']
    for blueprint in (MASTER, SHOTGUN, MACHINE_GUN):
        run('compile', blueprint)
        save(blueprint)
    unreal.log('Shop weapon Niagara muzzle and impact effects saved')


if __name__ == '__main__':
    main()

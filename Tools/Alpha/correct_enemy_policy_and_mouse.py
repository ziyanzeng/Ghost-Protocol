"""Restore designed melee roles and the tested 0.1 mouse multiplier.

One-time Alpha maintenance. Keep original event nodes, source combat graphs,
gamepad input, team character and inventory. Only the Alpha initialization
function is rebuilt; all other changes are additive graph splices.
"""
import json, sys
from pathlib import Path
import unreal as u
ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0, str(ROOT / 'Tools/GroupB'))
from graph import Graph, Pin, run, cls, signature, CHAR, MATH
FP = '/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
P = '/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
E = '/Game/GroupB/Enemies/BP_EnemyBase'
D = '/Game/GroupB/Waves/BP_WaveDirector'
A = '/Game/GroupB/Enemies/Alpha/ABP_LyraEnemy'
BS = '/Game/GroupB/Enemies/Alpha/BS_LyraMeleeLocomotion'
SC = '/Script/Engine.SceneComponent'
ANIM = '/Script/Engine.AnimInstance'
SK = '/Script/Engine.SkeletalMeshComponent'
before = {p: run('inspect', p) for p in [FP, P, E, D, A]}
assert 'PlayAlphaBasicMelee' not in [g['name'] for g in before[E]['graphs']], 'Already migrated; preserve later edits.'

def graph(bp, name):
    return next(g for g in run('inspect', bp)['graphs'] if g['name'] == name)

def variable(bp, name, typ, value):
    run('var', bp, name=name, type=typ, default=str(value), category='Alpha | Input and Enemy Policy')

def save(bp):
    f = ROOT / 'Content' / (bp.removeprefix('/Game/') + '.uasset')
    if f.exists(): f.chmod(f.stat().st_mode | 0o200)
    assert u.EditorAssetLibrary.save_asset(bp, False), bp

# Multiply only the existing mouse-action values. Keeping its single original
# event avoids duplicate parent/child Enhanced Input bindings.
for axis in ['X', 'Y']:
    variable(FP, 'MouseSensitivity' + axis, 'float', 1)
run('defaults', P, props={'MouseSensitivityX': '1', 'MouseSensitivityY': '1'})
original = graph(FP, 'EventGraph')
mouse = next(n for n in original['nodes'] if n['title'] == 'EnhancedInputAction IA_MouseLook')
g = Graph(FP)
for axis in ['X', 'Y']:
    edge = next(e for e in mouse['edges'] if e['direction'] == 'out' and e['pin'] == 'ActionValue_' + axis)
    scaled = g.op('Multiply_DoubleDouble', Pin(mouse['id'], edge['pin']), g.get('MouseSensitivity' + axis))
    g.links.append([scaled.node, scaled.name, edge['node'], edge['other_pin']])
g.node('comment', text='Mouse values are scaled once before the original Aim call. Source default 1.0; InitializeAlphaRun selects the previously tested 0.1 on both axes. Gamepad, recoil and original input events are retained.', x=-600, y=-850, w=2200, h=150)
g.build(clear=False)
initialization=graph(P,'InitializeAlphaRun')
entry=next(n for n in initialization['nodes'] if n['node_class']=='K2Node_FunctionEntry')
successors=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
g=Graph(P,'InitializeAlphaRun');g.tail=[Pin(entry['id'],'then')]
for axis in ['X','Y']:g.set('MouseSensitivity'+axis,.1)
g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in successors]
g.build(clear=False)

# The legacy melee policy already owns pursuit, windup, range/LOS recheck,
# recovery and exactly-once damage. Lyra is not a combat-policy selection.
g = Graph(D, 'InitializeAlphaEnemyCombat')
enemy = g.inp('Enemy')
def initialize():
    kind = g.get('Kind', enemy, cls(E))
    def melee():
        g.set('TacticalMode', False, enemy, cls(E))
        g.set('TacticalMelee', True, enemy, cls(E))
        g.set('AttackRange', 160, enemy, cls(E))
        for name, visible in [('TacticalGun', False), ('TacticalKnife', g.op('EqualEqual_IntInt', kind, 1))]:
            component = g.get(name, enemy, cls(E))
            g.do(SC, 'SetVisibility', self=component, bNewVisibility=visible, bPropagateToChildren=True)
            hidden = g.pure(MATH, 'Not_PreBool', A=visible) if isinstance(visible, Pin) else not visible
            g.do(SC, 'SetHiddenInGame', self=component, NewHidden=hidden, bPropagateToChildren=True)
    g.if_(g.op('Less_IntInt', kind, 2), melee, lambda: g.call('TacticalInitialize', enemy, cls(E)))
    stage = g.pure(MATH, 'Clamp', Value=g.op('Subtract_IntInt', g.get('WaveIndex'), 1), Min=0, Max=20)
    multiplier = g.op('Add_DoubleDouble', 1, g.op('Multiply_DoubleDouble', stage, .01))
    g.set('ShieldSpeed', g.op('Multiply_DoubleDouble', g.get('AlphaBaseShieldSpeed', enemy, cls(E)), multiplier), enemy, cls(E))
g.if_(g.op('BooleanAND', g.get('AlphaStages'), g.valid(enemy)), initialize)
g.node('comment', text='Alpha role contract: Basic/Fast use the retained dodgeable melee policy; Tank uses shield/melee; Sniper uses warned ranged shots. Lyra changes appearance only. Stage scaling runs afterward.', x=-400, y=-440, w=2300, h=150)
g.build()

# Add an unarmed pose for the two melee roles. Retain the rifle/crouch/shield
# branch and every existing animation node for Tank/Sniper.
variable(A, 'AlphaMeleeLocomotion', 'bool', 'false')
run('blendspace', BS, skeleton='/Game/Characters/Mannequins/Meshes/SK_Mannequin', samples=[
    dict(speed=s, animation='/Game/Characters/Mannequins/Anims/Unarmed/' + a)
    for s, a in [(0, 'MM_Idle'), (150, 'Walk/MF_Unarmed_Walk_Fwd'), (450, 'Jog/MF_Unarmed_Jog_Fwd')]])
event = next(n for n in graph(A, 'EventGraph')['nodes'] if n.get('title') == 'Event BlueprintUpdateAnimation')
next_edges = [e for e in event['edges'] if e['direction'] == 'out' and e['pin'] == 'then']
g = Graph(A); g.tail = [Pin(event['id'], 'then')]
pawn = g.pure(ANIM, 'TryGetPawnOwner')
def update_pose():
    owner = g.cast(pawn, cls(E))
    g.set('AlphaMeleeLocomotion', g.op('Less_IntInt', g.get('Kind', owner, cls(E)), 2))
g.if_(g.valid(pawn), update_pose)
g.links += [[p.node, p.name, e['node'], e['other_pin']] for p in g.tail for e in next_edges]
g.build(clear=False)
old_move = next(n for n in graph(A, 'AnimGraph')['nodes'] if n['node_class'] == 'AnimGraphNode_BlendSpacePlayer')
move_edges = [e for e in old_move['edges'] if e['direction'] == 'out' and e['pin'] == 'Pose']
g = Graph(A, 'AnimGraph'); g.tail = []
unarmed = g.node('anim', **{'class': '/Script/AnimGraph.AnimGraphNode_BlendSpacePlayer', 'asset': BS, 'expose': ['X']})
g.bind(unarmed, {'X': g.get('GroundSpeed')})
select = g.node('anim', **{'class': '/Script/AnimGraph.AnimGraphNode_BlendListByBool', 'props': {'Node': '(BlendPose=((),()),BlendTime=(0.18,0.18))'}})
g.bind(select, {'bActiveValue': g.get('AlphaMeleeLocomotion'), 'BlendPose_0': unarmed.out('Pose'), 'BlendPose_1': Pin(old_move['id'], 'Pose')})
g.links += [[select.node, 'Pose', e['node'], e['other_pin']] for e in move_edges]
g.build(clear=False)

# Fast keeps its existing knife strike. Basic now visibly winds up a punch.
# The montage does not apply damage; the existing melee deadline owns it.
signature(E, 'PlayAlphaBasicMelee')
g = Graph(E, 'PlayAlphaBasicMelee')
condition = g.op('BooleanAND', g.get('LyraPresentation'), g.op('EqualEqual_IntInt', g.get('Kind'), 0))
condition = g.op('BooleanAND', condition, g.pure(MATH, 'Not_PreBool', A=g.get('Dead')))
condition = g.op('BooleanAND', condition, g.op('BooleanAND', g.op('EqualEqual_IntInt', g.get('AttackState'), 1), g.op('NotEqual_IntInt', g.get('RobotPreviousAttack'), 1)))
def punch():
    instance = g.pure(SK, 'GetAnimInstance', self=g.get('Mesh', owner=CHAR))
    g.if_(g.valid(instance), lambda: g.do(ANIM, 'PlaySlotAnimationAsDynamicMontage', self=instance,
        Asset='/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01', SlotNodeName='DefaultSlot',
        BlendInTime=.06, BlendOutTime=.12, InPlayRate=1., LoopCount=1))
g.if_(condition, punch); g.build()
entry = next(n for n in graph(E, 'RobotTick')['nodes'] if n['node_class'] == 'K2Node_FunctionEntry')
edge = next(e for e in entry['edges'] if e['direction'] == 'out' and e['pin'] == 'then')
g = Graph(E, 'RobotTick'); g.tail = [Pin(entry['id'], 'then')]; g.call('PlayAlphaBasicMelee')
g.links += [[p.node, p.name, edge['node'], edge['other_pin']] for p in g.tail]; g.build(clear=False)

report = {}
for bp, original in before.items():
    current = run('inspect', bp)
    for old in original['graphs']:
        if bp == D and old['name'] == 'InitializeAlphaEnemyCombat': continue
        new = next(g for g in current['graphs'] if g['name'] == old['name'])
        assert {n['id'] for n in old['nodes']} <= {n['id'] for n in new['nodes']}, (bp, old['name'])
    report[bp] = dict(source_nodes_retained=True, compilation=run('compile', bp))
    save(bp)
save(BS)
(ROOT / 'Saved/Alpha/combat-input-correction.json').write_text(json.dumps(dict(
    preservation=report, mouse_multiplier=.1, policy=['legacy melee', 'legacy melee', 'shield melee', 'warned ranged'], runtime_acceptance='pending'), indent=2))

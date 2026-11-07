"""Incrementally replace only the shared character's Dash graph island.

Run with GroupBEditor enabled. Other movement/input graphs are preserved.
"""
import pathlib
import unreal

ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_dash'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
FP='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
var(FP,'DashSpeed',default=1800)
var(FP,'DashDirection','struct','(X=1,Y=0,Z=0)',VECTOR)
signature(FP,'AttemptDash')
signature(FP,'ResetDashCharges')

g=Graph(FP,'ResetDashCharges');g.set('DashesUsed',0);g.build()
g=Graph(FP,'AttemptDash')
def dash():
    velocity=g.pure(ACT,'GetVelocity')
    moving=g.op('Greater_DoubleDouble',g.pure(MATH,'VSizeXY',A=velocity),1)
    g.if_(moving,
          lambda:g.set('DashDirection',g.pure(MATH,'Vector_Normal2D',A=velocity)),
          lambda:g.set('DashDirection',g.pure(MATH,'Vector_Normal2D',A=g.pure(ACT,'GetActorForwardVector'))))
    launch=g.pure(MATH,'Multiply_VectorFloat',A=g.get('DashDirection'),B=g.get('DashSpeed'))
    g.do(CHAR,'LaunchCharacter',LaunchVelocity=launch,bXYOverride=True,bZOverride=False)
    g.set('DashesUsed',g.op('Add_IntInt',g.get('DashesUsed'),1))
    g.if_(eq(g,g.get('DashesUsed'),2),lambda:timer(g,'ResetDashCharges',2))
g.if_(g.op('Less_IntInt',g.get('DashesUsed'),2),dash);g.build()

graph=next(x for x in run('inspect',FP)['graphs'] if x['name']=='EventGraph')
nodes={n['id']:n for n in graph['nodes']}
event=next(n for n in nodes.values() if n['title']=='InputAction Dash')
island=set();pending=[event['id']]
while pending:
    ident=pending.pop()
    if ident in island:continue
    island.add(ident)
    pending.extend(e['node'] for e in nodes[ident]['edges'] if e['node'] in nodes)
remove=island-{event['id']}
remove.update(n['id'] for n in nodes.values() if n['title'].startswith('Dash (BUG:'))
remove.update(n['id'] for n in nodes.values() if n.get('comment')=='Bounded Dash: fixed XY speed; Z preserved; two charges, 2s refill.')
remove.update(n['id'] for n in nodes.values() if n.get('comment')=='Group B — EventGraph. Runtime logic is implemented in this Blueprint graph.')
remove.update(n['id'] for n in nodes.values() if n.get('comment')=='n1' and n.get('node_class')=='K2Node_Self' and not n['edges'])
g=Graph(FP);g.tail=[Pin(event['id'],'Pressed')];g.call('AttemptDash')
g.node('comment',text='Bounded Dash: fixed XY speed; Z preserved; two charges, 2s refill.',x=3200,y=1300,w=1500,h=180)
for n in g.nodes:n['x']+=3600;n['y']+=1600
g.build(clear=False,remove_guids=remove)
assert unreal.EditorAssetLibrary.save_asset(FP,only_if_is_dirty=False)
unreal.log('GROUPB_DASH_BUILT')

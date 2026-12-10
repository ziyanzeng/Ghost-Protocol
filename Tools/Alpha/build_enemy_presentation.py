"""Add presentation-only batons, hide collision debug, retain combat source nodes."""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,signature,component,defaults,CHAR,MATH
from blueprint_patches import inspect_graph,append,preserve,save
E='/Game/GroupB/Enemies/BP_EnemyBase';A='/Game/GroupB/Enemies/Alpha/ABP_LyraEnemy'
SC='/Script/Engine.SceneComponent';PRIM='/Script/Engine.PrimitiveComponent'
before={p:run('inspect',p) for p in [E,A]}
assert 'ConfigureMeleeBaton' not in [g['name'] for g in before[E]['graphs']], 'One-time source splice already applied'
run('var',E,name='ShowHitRegionDebug',type='bool',default='false',category='Presentation | Debug')
g=Graph(E,'ConfigureLyraPresentation');g.tail=[]
for n in inspect_graph(E,'ConfigureLyraPresentation')['nodes']:
 if n.get('function') in ['SetVisibility','SetHiddenInGame']:
  value=g.get('ShowHitRegionDebug')
  pin='bNewVisibility'
  if n['function']=='SetHiddenInGame':value=g.pure(MATH,'Not_PreBool',A=value);pin='NewHidden'
  g.links.append([value.node,value.name,n['id'],pin])
g.node('comment',text='Debug outlines are opt-in only. Query collision, per-bone bounds and head / torso / leg damage multipliers remain active.',x=-400,y=-650,w=2200,h=120);g.build(clear=False)
for name in ['HeadHit','TorsoHit','PelvisHit','LegsHit','LegRHit','CalfLHit','CalfRHit','UpperArmLHit','UpperArmRHit','ForearmLHit','ForearmRHit']:
 defaults(E,name,bHiddenInGame='true',bVisible='false')
# Tank uses the same free right arm as Basic/Fast. Shield overlay remains independent.
old=next(n for n in inspect_graph(A,'EventGraph')['nodes'] if n.get('function')=='Less_IntInt')
inp=next(e for e in old['edges'] if e['direction']=='in' and e['pin']=='A')
g=Graph(A);g.tail=[];new=g.op('Less_IntInt',Pin(inp['node'],inp['other_pin']),3)
for edge in old['edges']:
 if edge['direction']=='out':g.links.append([new.node,new.name,edge['node'],edge['other_pin']])
g.node('comment',text='Basic, Fast and Tank always use melee locomotion. Breaking a shield removes only the left-arm shield overlay; it never selects rifle locomotion.',x=-400,y=-650,w=2200,h=120);g.build(clear=False)
# Fast already triggers KnifeStrike in RobotTick; do not trigger it twice.
nodes=inspect_graph(E,'PlayAlphaBasicMelee')['nodes']
old=next(n for n in nodes if n.get('function')=='EqualEqual_IntInt' and any(p['name']=='B' and p['default']=='0' for p in n['pins']))
g=Graph(E,'PlayAlphaBasicMelee');g.tail=[]
roles=g.op('BooleanOR',Pin(old['id']),g.op('EqualEqual_IntInt',g.get('Kind'),2))
for edge in old['edges']:
 if edge['direction']=='out':g.links.append([roles.node,roles.name,edge['node'],edge['other_pin']])
montage=next(n for n in nodes if n.get('function')=='PlaySlotAnimationAsDynamicMontage')
clip=g.get('RobotKnifeClip');g.links.append([clip.node,clip.name,montage['id'],'Asset'])
g.node('comment',text='Basic and Tank swing the baton once on attack entry; Fast retains its existing strike trigger. The montage and prop apply no damage: source range / LOS / deadline checks remain authoritative.',x=-400,y=-600,w=2300,h=150);g.build(clear=False)

# Small native geometry prop: 44 cm long, grip centered on the palm.
materials=[]
for name,rgb,emissive,metal,rough in [('M_BatonGrip',(.018,.025,.032),0,.25,.7),('M_BatonMetal',(.12,.18,.23),0,.85,.28),('M_BatonEnergy',(.04,.48,1),3,.3,.25)]:
 path='/Game/GroupB/Enemies/Presentation/'+name;m=u.load_asset(path)
 if m is None:m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/GroupB/Enemies/Presentation',u.Material,u.MaterialFactoryNew())
 lib=u.MaterialEditingLibrary;lib.delete_all_material_expressions(m)
 c=lib.create_material_expression(m,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*rgb,1));lib.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
 for val,prop in [(metal,u.MaterialProperty.MP_METALLIC),(rough,u.MaterialProperty.MP_ROUGHNESS)]:
  n=lib.create_material_expression(m,u.MaterialExpressionConstant);n.set_editor_property('r',val);lib.connect_material_property(n,'',prop)
 if emissive:
  e=lib.create_material_expression(m,u.MaterialExpressionConstant3Vector);e.set_editor_property('constant',u.LinearColor(*(x*emissive for x in rgb),1));lib.connect_material_property(e,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
 lib.recompile_material(m);u.EditorAssetLibrary.save_loaded_asset(m,False);materials.append(path)
component(E,'MeleeBaton',SC,parent='Mesh',bHiddenInGame='true',bVisible='false')
parts=[('Grip',0,12,3.6,0),('Pommel',-7,2,4.4,1),('Guard',7,2,5.2,1),('Shaft',22,28,2.9,1),('EnergyBase',10,2,3.7,2),('EnergyTip',35,3,3.7,2)]
for name,z,length,diameter,mat in parts:
 component(E,'Baton'+name,'/Script/Engine.StaticMeshComponent',parent='MeleeBaton',StaticMesh='/Engine/BasicShapes/Cylinder.Cylinder',RelativeLocation=f'(X=0,Y=0,Z={z})',RelativeScale3D=f'(X={diameter/100},Y={diameter/100},Z={length/100})',BodyInstance='(CollisionProfileName=NoCollision,CollisionEnabled=NoCollision)',bCanEverAffectNavigation='false',CastShadow='true',bHiddenInGame='false')
signature(E,'ConfigureMeleeBaton');signature(E,'UpdateMeleeBatonVisibility')
g=Graph(E,'ConfigureMeleeBaton');baton=g.get('MeleeBaton')
def setup():
 g.do(SC,'K2_AttachToComponent',self=baton,Parent=g.get('Mesh',owner=CHAR),SocketName='hand_r',LocationRule='SnapToTarget',RotationRule='SnapToTarget',ScaleRule='KeepWorld',bWeldSimulatedBodies=False)
 g.do(SC,'K2_SetRelativeLocationAndRotation',self=baton,NewLocation='(X=-7,Y=2,Z=0)',NewRotation='(Pitch=0,Yaw=0,Roll=90)',bSweep=False,bTeleport=True)
 for name,z,length,diameter,mat in parts:g.do(PRIM,'SetMaterial',self=g.get('Baton'+name),ElementIndex=0,Material=materials[mat])
 g.call('UpdateMeleeBatonVisibility')
g.if_(g.get('LyraPresentation'),setup);g.build()
g=Graph(E,'UpdateMeleeBatonVisibility')
def show():
 visible=g.op('Less_IntInt',g.get('Kind'),3)
 g.do(SC,'SetVisibility',self=g.get('MeleeBaton'),bNewVisibility=visible,bPropagateToChildren=True)
 g.do(SC,'SetHiddenInGame',self=g.get('MeleeBaton'),NewHidden=g.pure(MATH,'Not_PreBool',A=visible),bPropagateToChildren=True)
 def hide_legacy():
  for name in ['TacticalGun','TacticalKnife']:
   g.if_(g.valid(g.get(name)),lambda name=name:(g.do(SC,'SetVisibility',self=g.get(name),bNewVisibility=False,bPropagateToChildren=True),g.do(SC,'SetHiddenInGame',self=g.get(name),NewHidden=True,bPropagateToChildren=True)))
 g.if_(visible,hide_legacy)
g.if_(g.op('BooleanAND',g.get('LyraPresentation'),g.op('BooleanAND',g.valid(g.get('MeleeBaton')),g.valid(g.get('Mesh',owner=CHAR)))),show);g.build()
append(E,'RobotInitialize',lambda g:g.call('ConfigureMeleeBaton'))
append(E,'RobotUpdateHitZones',lambda g:g.call('UpdateMeleeBatonVisibility'))
report=preserve(before)
for name in ['Basic','Fast','Tank','Sniper']:
 path='/Game/GroupB/Enemies/Alpha/BP_AlphaEnemy'+name
 if u.load_asset(path):run('compile',path);save(path)
(ROOT/'Saved/Presentation/enemy-authoring.json').write_text(json.dumps(report,indent=2))

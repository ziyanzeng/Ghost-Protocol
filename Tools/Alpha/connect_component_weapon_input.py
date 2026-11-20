"""Connect existing team input and inventory to the component weapon functions.

Keep original template paths as legacy-map fallbacks. No actor-weapon inventory
is used when Active Weapon Component is present. Added functions are explicit
and small; existing Event Graph nodes are retained.
"""
import json
from pathlib import Path
import sys
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph, Pin, run, signature, param, cls, ACT, GAME, MATH, SYS
PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
MASTER='/Game/_Project/Props/Weapons/BP_WeaponMaster'
SCENE='/Script/Engine.SceneComponent'
NAMES=['SwapComponentWeapon','ReloadComponentWeapon','CycleComponentFireMode','GrantComponentWeapon']
before=run('inspect',PLAYER)
assert not set(NAMES).intersection({g['name'] for g in before['graphs']}), 'Already migrated; preserve manual edits.'
for name in NAMES:
 signature(PLAYER,name,[param('WeaponClass','class',cls(MASTER))] if name=='GrantComponentWeapon' else [],
           [param('Granted','bool')] if name=='GrantComponentWeapon' else [])

# Add helpers; do not replace any of Michael's existing functions.
g=Graph(PLAYER,'SwapComponentWeapon')
active=g.get('Active Weapon Component')
def swap():
 current=g.get('Current Weapon Class')
 primary=g.op('EqualEqual_ByteByte',current,1)
 # SelectInt then byte conversion preserves the existing enum's underlying values.
 other=g.pure(MATH,'Conv_IntToByte',InInt=g.pure(MATH,'SelectInt',A=2,B=1,bPickA=primary))
 found=g.call('Get Weapon of Type',**{'Weapon Type':other})
 target=found.out('Current Weapon of Type')
 def equip():
  g.call('StopFiring',active,cls(MASTER))
  g.do(SCENE,'SetVisibility',self=active,bNewVisibility=False,bPropagateToChildren=True)
  g.set('Active Weapon Component',target)
  g.set('Current Weapon Class',g.get('Weapon Class',target,cls(MASTER)))
  g.set('Current Weapon ENUM',g.get('Weapon Name',target,cls(MASTER)))
  g.do(SCENE,'SetVisibility',self=target,bNewVisibility=True,bPropagateToChildren=True)
 g.if_(g.valid(target),equip)
g.if_(g.valid(active),swap)
g.node('comment',text='Use the existing map and lookup function. Swap only visibility/equipped reference; magazine, reserve and reload state belong to each carried component.',x=-400,y=-420,w=2400,h=130)
g.build()

for name,method,description in [
 ('ReloadComponentWeapon','BeginReload','R reloads the equipped component; reserve is settled only when its timer finishes.'),
 ('CycleComponentFireMode','CycleFireMode','B changes the equipped component\'s fire mode. Inventory and ammunition are unchanged.'),
]:
 g=Graph(PLAYER,name);active=g.get('Active Weapon Component')
 g.if_(g.valid(active),lambda:g.call(method,active,cls(MASTER)))
 g.node('comment',text=description,x=-400,y=-420,w=1600,h=110);g.build()

g=Graph(PLAYER,'GrantComponentWeapon')
g.call('SpawnWeaponPickup',**{'Weapon to Spawn':g.inp('WeaponClass'),'PickupsLocation':g.loc()})
active=g.get('Active Weapon Component')
actual=g.pure(GAME,'GetObjectClass',Object=active)
g.ret(Granted=g.op('BooleanAND',g.valid(active),g.op('EqualEqual_ClassClass',actual,g.inp('WeaponClass'))))
g.node('comment',text='Transaction postcondition: the granted component must exist and match the requested class. The shop may refund a failed grant. SpawnWeaponPickup still owns source pickup/equip/map behavior.',x=-400,y=-420,w=2300,h=140);g.build()

# Route source input events through a validity branch, with original wiring as
# the fallback for legacy template maps. Do not remove the old interfaces.
graph=next(g for g in before['graphs'] if g['name']=='EventGraph')
shooter='BB931B834069CE20AD2327AF5AA21620'
swap_input='BF3377084F712E24BD0349B6F33FFD63'
nodes=[];links=[]
for prefix,method,sources,old_target,y in [
 ('Press component trigger','StartFiring',[(shooter,'Started'),('690772584F57B37AC369A781FE2F6886','then')],'40BC69014CB82D52CC82A894D6DFBD0D',3800),
 ('Release component trigger','StopFiring',[(shooter,'Completed'),('724AAAE84C70D593D712339FD5406897','then')],'FBD44D584CC46D1E5FE429AFF86D64AC',4300),
]:
 nodes.extend([
  dict(id=prefix+' reference',kind='get',name='Active Weapon Component',x=-5900,y=y+200),
  dict(id=prefix+' validity',kind='call',**{'class':SYS},function='IsValid',x=-5600,y=y+200),
  dict(id=prefix+' route',kind='branch',x=-5200,y=y),
  dict(id=prefix,kind='call',**{'class':cls(MASTER)},function=method,x=-4800,y=y),
 ])
 for source,pin in sources:links.append([source,pin,prefix+' route','execute'])
 links.extend([[prefix+' reference','Active Weapon Component',prefix+' validity','Object'],
               [prefix+' validity','ReturnValue',prefix+' route','Condition'],
               [prefix+' route','then',prefix,'execute'],
               [prefix+' reference','Active Weapon Component',prefix,'self'],
               [prefix+' route','else',old_target,'execute']])
# Source swap Triggered remains a fallback only. Started swaps once per press.
nodes.extend([
 dict(id='Component swap on press',kind='call',function='SwapComponentWeapon',x=-4900,y=4900),
 dict(id='Legacy swap only without component',kind='branch',x=-5200,y=5250),
 dict(id='Alpha component input routing',kind='comment',text='Alpha: component guns use the source IA_Shoot / IA_SwapWeapon actions. The original actor-weapon paths are retained only as fallbacks for legacy maps. One inventory is active per path.',x=-5900,y=3500,w=1900,h=170),
 dict(id='Reload component key',kind='key',key='R',x=-5900,y=5700),
 dict(id='Reload equipped component',kind='call',function='ReloadComponentWeapon',x=-5400,y=5700),
 dict(id='Cycle fire mode key',kind='key',key='B',x=-5900,y=6100),
 dict(id='Cycle equipped component mode',kind='call',function='CycleComponentFireMode',x=-5400,y=6100),
])
links.extend([[swap_input,'Started','Component swap on press','execute'],
              [swap_input,'Triggered','Legacy swap only without component','execute'],
              ['Press component trigger validity','ReturnValue','Legacy swap only without component','Condition'],
              ['Legacy swap only without component','else','C9BA675B4D5DA6EA62FC828642E50601','InputPin'],
              ['Reload component key','Pressed','Reload equipped component','execute'],
              ['Cycle fire mode key','Pressed','Cycle equipped component mode','execute']])
result=run('graph',PLAYER,graph='EventGraph',clear=False,nodes=nodes,links=links)
after=run('inspect',PLAYER)
original_ids={n['id'] for n in graph['nodes']}
assert original_ids.issubset({n['id'] for n in next(g for g in after['graphs'] if g['name']=='EventGraph')['nodes']})
asset_file=ROOT/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset'
asset_file.chmod(asset_file.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(PLAYER,only_if_is_dirty=False)
(ROOT/'Saved/Alpha/component-input-extension.json').write_text(json.dumps(dict(
 original_event_nodes_retained=len(original_ids),added_functions=NAMES,
 compile_errors=result['compile_errors'],compile_warnings=result['compile_warnings'],runtime_acceptance='pending'),indent=2))

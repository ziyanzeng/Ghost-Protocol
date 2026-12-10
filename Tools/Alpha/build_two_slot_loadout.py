"""Two carried slots, separate from the source owned-component inventory."""
import sys,json
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import inspect_graph,prefix,append,preserve,save
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster';C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController';D='/Game/GroupB/Waves/BP_WaveDirector'
before={P:run('inspect',P)}
first=not any(n.get('function')=='CompleteLoadoutGrant' for g in before[P]['graphs'] if g['name']=='GrantComponentWeapon' for n in g['nodes'])
def v(name,typ='bool',val='false',sub=''):run('var',P,name=name,type=typ,default=str(val),subtype=sub,category='Alpha | Carried Loadout')
for n in ['CarriedSlot1','CarriedSlot2','LoadoutPreviousWeapon','LoadoutSwapWeapon']:v(n,'object','None',cls(W))
for n in ['LoadoutInitialized','LoadoutGrantSucceeded','LoadoutAssignSucceeded']:v(n)
v('ActiveCarriedSlot','int',1)
for name,ins,outs in [('ResetCarriedLoadout',[],[]),('CompleteLoadoutGrant',[],[]),('SelectCarriedSlot',[param('Slot','int')],[]),('CycleCarriedSlots',[],[]),('AssignCarriedSlot',[param('Slot','int'),param('Weapon','object',cls(W))],[param('Success','bool')]),('IgnoreRetiredWeaponKey',[],[])]:signature(P,name,ins,outs)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def both(g,a,b):return g.op('BooleanAND',a,b)
def sel(g,slot):return g.pure(MATH,'SelectObject',A=g.get('CarriedSlot1'),B=g.get('CarriedSlot2'),bSelectA=eq(g,slot,1))
def select_component(g,comp):
 comp=g.cast(comp,cls(W));g.call('SelectTeamWeapon',WeaponType=g.get('Weapon Class',comp,cls(W)))
g=Graph(P,'ResetCarriedLoadout');g.set('LoadoutInitialized',False);g.set('CarriedSlot1','None');g.set('CarriedSlot2','None');g.set('ActiveCarriedSlot',1);g.build()
g=Graph(P,'CompleteLoadoutGrant')
def finished():
 def initial():g.set('CarriedSlot1',g.get('Active Weapon Component'));g.set('CarriedSlot2','None');g.set('ActiveCarriedSlot',1);g.set('LoadoutInitialized',True)
 def restore():g.if_(g.valid(g.get('LoadoutPreviousWeapon')),lambda:select_component(g,g.get('LoadoutPreviousWeapon')))
 g.if_(g.get('LoadoutInitialized'),restore,lambda:g.if_(g.get('LoadoutGrantSucceeded'),initial))
g.if_(g.get('AlphaRunActive'),finished);g.build()
g=Graph(P,'SelectCarriedSlot');pc=g.cast(g.pure(PAWN,'GetController'),cls(C));slot=sel(g,g.inp('Slot'))
allowed=both(g,both(g,g.get('AlphaRunActive'),g.op('Greater_DoubleDouble',g.get('Current HP'),0)),g.op('BooleanOR',eq(g,g.get('FlowState',pc,cls(C)),1),eq(g,g.get('FlowState',pc,cls(C)),3)))
g.if_(both(g,allowed,both(g,g.op('BooleanOR',eq(g,g.inp('Slot'),1),eq(g,g.inp('Slot'),2)),g.valid(slot))),lambda:(g.set('ActiveCarriedSlot',g.inp('Slot')),select_component(g,slot)));g.build()
g=Graph(P,'CycleCarriedSlots');g.call('SelectCarriedSlot',Slot=g.pure(MATH,'SelectInt',A=2,B=1,bPickA=eq(g,g.get('ActiveCarriedSlot'),1)));g.build()
g=Graph(P,'AssignCarriedSlot');g.set('LoadoutAssignSucceeded',False);pc=g.cast(g.pure(PAWN,'GetController'),cls(C));director=g.get('AlphaDirector')
def valid_director():
 ready=both(g,both(g,g.get('AlphaRunActive'),g.op('Greater_DoubleDouble',g.get('Current HP'),0)),both(g,eq(g,g.get('Phase',director,cls(D)),2),eq(g,g.get('FlowState',pc,cls(C)),3)))
 def owned_check():
  found=g.call('Get Weapon of Type',**{'Weapon Type':g.get('Weapon Class',g.inp('Weapon'),cls(W))})
  def assign():
   def destination(a,b):
    g.set('LoadoutSwapWeapon',g.get(a))
    g.if_(g.op('EqualEqual_ObjectObject',g.get(b),g.inp('Weapon')),lambda:g.set(b,g.get('LoadoutSwapWeapon')))
    g.set(a,g.inp('Weapon'))
   g.if_(eq(g,g.inp('Slot'),1),lambda:destination('CarriedSlot1','CarriedSlot2'),lambda:destination('CarriedSlot2','CarriedSlot1'))
   g.if_(g.pure(MATH,'Not_PreBool',A=g.valid(sel(g,g.get('ActiveCarriedSlot')))),lambda:g.set('ActiveCarriedSlot',g.inp('Slot')))
   g.call('SelectCarriedSlot',Slot=g.get('ActiveCarriedSlot'));g.set('LoadoutAssignSucceeded',True)
  g.if_(both(g,found.out('Has Weapon of Type'),g.op('EqualEqual_ObjectObject',found.out('Current Weapon of Type'),g.inp('Weapon'))),assign)
 g.if_(both(g,ready,both(g,g.op('BooleanOR',eq(g,g.inp('Slot'),1),eq(g,g.inp('Slot'),2)),g.valid(g.inp('Weapon')))),owned_check)
g.if_(g.valid(director),valid_director);g.ret(Success=g.get('LoadoutAssignSucceeded'));g.build()
Graph(P,'IgnoreRetiredWeaponKey').build()
if first:
 prefix(P,'InitializeAlphaRun',lambda g:g.call('ResetCarriedLoadout'))
 prefix(P,'GrantComponentWeapon',lambda g:g.set('LoadoutPreviousWeapon',g.get('Active Weapon Component')))
 old=inspect_graph(P,'GrantComponentWeapon');ret=next(n for n in old['nodes'] if n['node_class']=='K2Node_FunctionResult')
 ex=next(e for e in ret['edges'] if e['pin']=='execute');value=next(e for e in ret['edges'] if e['pin']=='Granted')
 g=Graph(P,'GrantComponentWeapon');g.tail=[Pin(ex['node'],ex['other_pin'])];g.set('LoadoutGrantSucceeded',Pin(value['node'],value['other_pin']));g.call('CompleteLoadoutGrant');g.links += [[p.node,p.name,ret['id'],'execute'] for p in g.tail];stored=g.get('LoadoutGrantSucceeded');g.links.append([stored.node,stored.name,ret['id'],'Granted']);g.build(clear=False)
 def cycle(g):g.call('CycleCarriedSlots');g.tail=[]
 prefix(P,'CycleAlphaOwnedWeapons',cycle,gate='AlphaRunActive')
 old=inspect_graph(P,'EventGraph');g=Graph(P,'EventGraph');g.tail=[]
 for n in old['nodes']:
  if n['node_class']=='K2Node_InputKey' and n['title'] in ['1','2','3','4']:
   g.tail=[Pin(n['id'],'Pressed')]
   if n['title'] in ['1','2']:g.call('SelectCarriedSlot',Slot=int(n['title']))
   else:g.call('IgnoreRetiredWeaponKey')
 for key in ['MouseScrollUp','MouseScrollDown']:g.key(key);g.call('CycleCarriedSlots')
 g.build(clear=False)
before[P]['graphs']=[g for g in before[P]['graphs'] if g['name'] not in ['ResetCarriedLoadout','CompleteLoadoutGrant','SelectCarriedSlot','CycleCarriedSlots','AssignCarriedSlot','IgnoreRetiredWeaponKey']]
report=preserve(before)
save(P);(ROOT/'Saved/Presentation/two-slot-authoring.json').write_text(json.dumps(report,indent=2))

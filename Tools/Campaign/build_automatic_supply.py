"""Campaign supply is automatic after a cleared round; held F is the only departure.
Run after the base supply/campaign authoring scripts. No area-unlock input remains.
"""
from common import *
from blueprint_patches import prefix
MENU='/Game/GroupD/UI/WBP_GameMenu';IN='/Script/Engine.KismetInputLibrary'
# Compatibility entry point for legacy E bindings, without any side effects.
Graph(C,'ToggleAlphaShop').build()
# Internal cleanup remains available during travel/restart/death, but a user close
# request cannot escape the supply phase into the obsolete cleared-field phase.
signature(C,'CanCloseCampaignSupply',outputs=[param('Allowed','bool')])
g=Graph(C,'CanCloseCampaignSupply');g.ret(Allowed=no(g,both(g,g.get('CampaignInitialized'),eq(g,g.get('CampaignMode'),4))));g.build()
for fn in ['CloseAlphaShop','ToggleAlphaPause']:
 if not any(n.get('function')=='CanCloseCampaignSupply' for n in inspect_graph(C,fn)['nodes']):
  def guard(g):g.if_(no(g,g.call('CanCloseCampaignSupply').out('Allowed')),lambda:g.ret())
  prefix(C,fn,guard)
compile_save(C)
g=Graph(SHOP,'HandleSupplyKey');g.set('InputReply',g.pure(UI,'Unhandled'));key=g.pure(IN,'GetKey',Input=g.inp('KeyEvent'))
def iskey(n):return g.pure(IN,'EqualEqual_KeyKey',A=key,B=n)
def handled():g.set('InputReply',g.pure(UI,'Handled'))
def ready():
 handled();g.call('SetCampaignReadyKey',g.cast(g.pure(WT,'GetOwningPlayer'),cls(C)),cls(C),Held=True)
g.if_(iskey('F'),ready)
g.if_(iskey('E'),handled)
def cancel_drag():
 handled()
 g.if_(g.pure(UI,'IsDragDropping'),lambda:(g.do(UI,'CancelDragDrop'),g.call('ClearDrag'),g.call('PostMessage',Message='Transfer cancelled. Your loadout is secure.')))
g.if_(iskey('Escape'),cancel_drag)
for keyname,slot in [('One',1),('Two',2)]:
 g.if_(iskey(keyname),lambda slot=slot:(handled(),g.call('EquipWeapon',Weapon=g.get('SelectedWeapon'),Slot=slot)))
g.ret(Reply=g.get('InputReply'));g.build()
# Obsolete close buttons/delegates have no transition authority.
Graph(SHOP,'CloseTerminal').build();Graph(HOST,'CloseSupplyV2').build()
signature(SHOP,'ApplyAutomaticSupplyPresentation')
g=Graph(SHOP,'ApplyAutomaticSupplyPresentation');g.do(WT,'SetVisibility',self=g.get('Close'),InVisibility='Collapsed');g.build();hook(SHOP,'InitializeTerminal','ApplyAutomaticSupplyPresentation')
g=Graph(SHOP,'RefreshCampaignReady');pc=g.cast(g.pure(WT,'GetOwningPlayer'),cls(C));progress=g.get('CampaignFProgress',pc,cls(C))
hint=cat(g,'INTERFACE  /  Drag to equip  /  [1 / 2] Assign selected  /  Hold [F] to load next round  ',cat(g,num(g,g.pure(MATH,'Round',A=mul(g,progress,100))),'%'))
g.do(TB,'SetText',self=g.get('Hint'),InText=g.pure(TXT,'Conv_StringToText',InString=hint));g.build()
for bp in [SHOP,HOST]:compile_save(bp)
# Retained menu controls list: remove the matching key and action row together.
bp=u.load_asset(MENU);tree=u.find_object(bp,'WidgetTree');keys=u.find_object(tree,'ControlsKeys');actions=u.find_object(tree,'ControlsActions')
a=str(keys.get_text()).splitlines();b=str(actions.get_text()).splitlines()
if len(a)==len(b):
 rows=[(x,y.replace('Next stage','Next round (supply)')) for x,y in zip(a,b) if x.strip()!='E']
 keys.set_text(u.Text('\n'.join(x for x,y in rows)));actions.set_text(u.Text('\n'.join(y for x,y in rows)))
compile_save(MENU)
# Avoid an invalid initial focus target when the archive opens.
A='/Game/Alpha/Campaign/WBP_TestRecords';u.get_default_object(u.load_class(None,cls(A))).set_editor_property('is_focusable',True);compile_save(A)
print('AUTOMATIC_SUPPLY_DONE')

"""Bind the native UMG supply terminal to the retained wallet and carried slots."""
from shop_common import *
IN='/Script/Engine.KismetInputLibrary'
var(SHOP,'InputReady')
for bp in [SHOP,CARD,SLOT]:var(bp,'InputReply','struct','','/Script/UMG.EventReply')
signature(SHOP,'HandleSupplyKey',[param('KeyEvent','struct','/Script/SlateCore.KeyEvent')],[param('Reply','struct','/Script/UMG.EventReply')])
signature(HOST,'InitializeSupplyV2');signature(HOST,'CloseSupplyV2');var(HOST,'SupplyV2','object','None',cls(SHOP));run('override',HOST,name='OnPreviewKeyDown')
# Shared root functions.
g=Graph(SHOP,'PlaySelect')
g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('LastUISelect')),.06),lambda:(play_ui(g,'SW_UI_Select_01'),g.set('LastUISelect',g.now())));g.build()
g=Graph(SHOP,'PostMessage');g.set('StatusMessage',cat(g,'Mission Control: ',g.inp('Message')));text(g,'Message',g.get('StatusMessage'));g.build()
g=Graph(SHOP,'ClearDrag');g.set('DraggingWeapon','None');g.call('RefreshTerminal');g.build()
g=Graph(SHOP,'ShowTab');g.set('UpgradeTab',g.inp('Upgrades'));show(g,'WeaponsPanel',g.pure(MATH,'Not_PreBool',A=g.get('UpgradeTab')));show(g,'UpgradesPanel',g.get('UpgradeTab'));g.call('PlaySelect');g.call('RefreshTerminal');g.build()
g=Graph(SHOP,'CloseTerminal');g.do(LIB,'CancelDragDrop');g.call('CloseSupplyV2',g.get('Host'),cls(HOST));g.build()
g=Graph(SHOP,'EquipWeapon');g.set('EquipSucceeded',False)
def equip():
 g.set('EquipSucceeded',g.call('AssignCarriedSlot',g.get('Player'),cls(P),Slot=g.inp('Slot'),Weapon=g.inp('Weapon')).out('Success'))
 def success():
  g.set('SelectedWeapon',g.inp('Weapon'));play_ui(g,'SW_UI_Equip_Drop_01');g.call('PostMessage',Message=cat(g,weapon_name(g,g.inp('Weapon')),' secured in weapon mount ',number(g,g.inp('Slot'),0),'.'))
 g.if_(g.get('EquipSucceeded'),success,lambda:g.call('PostMessage',Message='Loadout transfer denied. Your current equipment is secure.'))
 g.call('ClearDrag')
g.if_(both(g,g.valid(g.get('Player')),g.valid(g.inp('Weapon'))),equip);g.ret(Success=g.get('EquipSucceeded'));g.build()
g=Graph(SHOP,'PurchaseItem');result=g.call('TryBuyItem',g.get('Wallet'),cls(WALLET),ItemId=g.inp('ItemId')).out('Result')
g.if_(g.op('EqualEqual_ByteByte',result,0),lambda:(play_ui(g,'SW_UI_Purchase_Success_01'),g.call('PostMessage',Message='Requisition confirmed. Equipment telemetry synchronized.')),lambda:(play_ui(g,'SW_UI_Purchase_Fail_01'),g.call('PostMessage',Message='Requisition denied. Current allocation is unchanged.')));g.call('RefreshTerminal');g.build()
g=Graph(SHOP,'InitializeTerminal');g.set('Player',castplayer(g));pc=g.pure(WT,'GetOwningPlayer');g.set('Wallet',g.cast(g.get('PlayerState',pc,'/Script/Engine.Controller'),cls(WALLET)))
g.set('CatalogueIds',g.do(DT,'GetDataTableRowNames',Table=TABLE).out('OutRowNames'))
for column,dest in [('Cost','CatalogueCosts')]:
 name=g.do(DT,'GetDataTableColumnNameFromExportName',Table=TABLE,ColumnExportName=column).out('OutColumnName');g.set(dest,g.do(DT,'GetDataTableColumnAsString',DataTable=TABLE,PropertyName=name))
for widget,key in [('Title','Shop.Title'),('EquipmentTitle','Shop.Panel.Equipped'),('WeaponsTabText','Shop.Tab.Weapons'),('UpgradesTabText','Shop.Tab.Upgrades'),('CloseText','Shop.Close')]:text(g,widget,st(g,key),True)
text(g,'Title','SUPPLY LINK');text(g,'StatsTitle','OPERATOR TELEMETRY')
for bp,prefix_,count in [(CARD,'WeaponCard',4),(UP,'UpgradeCard',10),(SLOT,'Slot',2)]:
 for i in range(count):g.call('Setup',g.get(prefix_+str(i+1 if bp==SLOT else i)),cls(bp),OwnerTerminal=g.self,ItemIndex=i+1 if bp==SLOT else i)
g.call('ShowTab',Upgrades=False);g.do(USER,'SetFocus');g.build()
g=Graph(SHOP,'RefreshTerminal')
def refresh():
 text(g,'Balance',cat(g,'TOKENS  ',number(g,g.get('Balance',g.get('Wallet'),cls(WALLET)),0)));text(g,'Message',g.get('StatusMessage'))
 stats=g.call('GetSupplyStats',g.get('Player'),cls(P));text(g,'Vitals',stats.out('Vitals'));text(g,'Combat',stats.out('Combat'))
 director=g.get('AlphaDirector',g.get('Player'),cls(P))
 g.if_(g.valid(director),lambda:text(g,'Stage',cat(g,'STAGE ',number(g,g.get('WaveIndex',director,cls(D)),0),' CLEARED  /  LOADOUT ACCESS')))
 for bp,prefix_,count in [(CARD,'WeaponCard',4),(UP,'UpgradeCard',10),(SLOT,'Slot',2)]:
  for i in range(count):g.call('Refresh',g.get(prefix_+str(i+1 if bp==SLOT else i)),cls(bp))
g.if_(both(g,g.valid(g.get('Player')),g.valid(g.get('Wallet'))),refresh);g.build()
g=Graph(SHOP);construct(g);g.call('InitializeTerminal');tick(g)
g.if_(g.pure(MATH,'Not_PreBool',A=g.get('InputReady')),lambda:(g.do(LIB,'SetInputMode_UIOnlyEx',PlayerController=g.pure(WT,'GetOwningPlayer'),InWidgetToFocus=g.self,InMouseLockMode='DoNotLock',bFlushInput=True),g.set('InputReady',True)))
g.if_(g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextRefresh')),lambda:(g.set('NextRefresh',g.op('Add_DoubleDouble',g.now(),.2)),g.call('RefreshTerminal')))
for widget,up in [('WeaponsTab',False),('UpgradesTab',True)]:on_click(g,widget);g.call('ShowTab',Upgrades=up)
on_click(g,'Close');g.call('CloseTerminal');g.build()
g=Graph(SHOP,'HandleSupplyKey');g.set('InputReply',g.pure(LIB,'Unhandled'));key=g.pure(IN,'GetKey',Input=g.inp('KeyEvent'))
def key_is(name):return g.pure(IN,'EqualEqual_KeyKey',A=key,B=name)
def close_key():
 g.set('InputReply',g.pure(LIB,'Handled'))
 g.if_(g.pure(LIB,'IsDragDropping'),lambda:(g.do(LIB,'CancelDragDrop'),g.call('ClearDrag'),g.call('PostMessage',Message='Transfer cancelled. Your loadout is secure.')),lambda:g.call('CloseTerminal'))
g.if_(g.op('BooleanOR',key_is('Escape'),key_is('E')),close_key)
for keyname,slot in [('One',1),('Two',2)]:g.if_(key_is(keyname),lambda slot=slot:(g.set('InputReply',g.pure(LIB,'Handled')),g.call('EquipWeapon',Weapon=g.get('SelectedWeapon'),Slot=slot)))
g.ret(Reply=g.get('InputReply'));g.build()
g=Graph(SHOP,'OnPreviewKeyDown');r=g.call('HandleSupplyKey',KeyEvent=g.inp('InKeyEvent')).out('Reply');g.ret(ReturnValue=r);g.build()
# Weapon and upgrade setup; all prices and next-level descriptions use the actual data table.
for bp in [CARD,UP,SLOT]:
 g=Graph(bp,'Setup');g.set('Terminal',g.inp('OwnerTerminal'));g.set('Index',g.inp('ItemIndex'))
 if bp==CARD:
  for i,n in enumerate(WEAPON_IDS):g.if_(eq(g,g.inp('ItemIndex'),i),lambda n=n:(g.set('ItemId',n),text(g,'Name',st(g,'Weapon.'+n+'.Name'),True),text(g,'Description',st(g,'Weapon.'+n+'.Desc'),True),image_texture(g,'Icon',F+'/UI/Weapons/T_UI_Weapon_'+n)))
 elif bp==UP:
  for i,n in enumerate(UPGRADE_IDS):
   # Labels use stable String Table keys; item IDs are resolved from the wallet.
   key=['Damage','MaxHealth','MoveSpeed','FireRate','ReloadSpeed','HealOnKill','Ricochet','ShieldPierce','Vitality','DoubleJump'][i]
   g.if_(eq(g,g.inp('ItemIndex'),i),lambda n=n,key=key:(text(g,'Name',st(g,'Upgrade.'+key+'.Name'),True),image_texture(g,'Icon',F+'/UI/Upgrades/T_UI_Upgrade_'+n)))
 else:text(g,'SlotLabel',cat(g,'SLOT ',number(g,g.inp('ItemIndex'),0)))
 g.call('Refresh');g.build()
def read_price(g):
 index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('CatalogueIds',rootref(g),cls(SHOP)),ItemToFind=g.get('ItemId'))
 def known():
  cost=at(g,g.get('CatalogueCosts',rootref(g),cls(SHOP)),index);g.set('Price',g.pure(STR,'Conv_StringToInt',InString=cost));text(g,'Cost',cat(g,cost,' TOKENS'));g.set('Available',g.op('GreaterEqual_IntInt',g.get('Balance',wallet(g),cls(WALLET)),g.get('Price')))
  if g.bp==UP:
   row=g.exec(g.bind(g.node('row'),{'DataTable':TABLE,'RowName':g.get('ItemId')}))
   fields=g.bind(g.node('break_struct',struct='/Game/GroupC/Data/S_ShopItem.S_ShopItem'),{'S_ShopItem':row})
   desc=fields.out('Description_5_90E89994497565C71AA0F2A949783B31')
   text(g,'Description',desc,True);g.do(WT,'SetToolTipText',self=g.get('Description'),InToolTipText=desc)
 g.set('Available',False);g.if_(g.op('GreaterEqual_IntInt',index,0),known)
 g.do(WT,'SetIsEnabled',self=g.get('Buy'),bInIsEnabled=g.get('Available'))
g=Graph(CARD,'Refresh')
def card_refresh():
 for i in range(4):
  def lookup(i=i):g.set('Weapon',g.call('Get Weapon of Type',player(g),cls(P),**{'Weapon Type':'NewEnumerator'+str(i+1)}).out('Current Weapon of Type'))
  g.if_(eq(g,g.get('Index'),i),lookup)
 owned=g.valid(g.get('Weapon'));show(g,'Buy',g.pure(MATH,'Not_PreBool',A=owned));show(g,'Cost',g.pure(MATH,'Not_PreBool',A=owned));show(g,'Equip1',owned);show(g,'Equip2',owned)
 def have():
  text(g,'Badge','IN BACKPACK')
  for slot in [1,2]:
   equipped=g.op('EqualEqual_ObjectObject',g.get('Weapon'),g.get('CarriedSlot'+str(slot),player(g),cls(P)))
   g.do(WT,'SetIsEnabled',self=g.get('Equip'+str(slot)),bInIsEnabled=g.pure(MATH,'Not_PreBool',A=equipped));g.if_(equipped,lambda slot=slot:text(g,'Badge','SLOT '+str(slot)))
 g.if_(owned,have,lambda:(text(g,'Badge','BUY TO EQUIP'),read_price(g)))
g.if_(g.valid(rootref(g)),card_refresh);g.build()
g=Graph(CARD)
on_click(g,'Buy');g.call('PurchaseItem',rootref(g),cls(SHOP),ItemId=g.get('ItemId'))
for slot in [1,2]:on_click(g,'Equip'+str(slot));g.call('EquipWeapon',rootref(g),cls(SHOP),Weapon=g.get('Weapon'),Slot=slot)
g.build()
g=Graph(UP,'Refresh')
def upgrade_refresh():
 index=g.get('Index');isjump=eq(g,index,9);level=g.call('GetAlphaUpgradeLevel',player(g),cls(P),Index=index).out('Level');g.set('MaxLevel',False)
 def ordinary():
  cap=at(g,g.get('AlphaUpgradeCaps',wallet(g),cls(WALLET)),index);g.set('MaxLevel',g.op('GreaterEqual_IntInt',level,cap))
  offset=at(g,g.get('AlphaUpgradeOffsets',wallet(g),cls(WALLET)),index);nextindex=g.op('Add_IntInt',offset,g.pure(MATH,'Min',A=level,B=g.op('Subtract_IntInt',cap,1)))
  g.set('ItemId',at(g,g.get('AlphaItemIds',wallet(g),cls(WALLET)),nextindex));text(g,'Level',cat(g,number(g,level,0),' / ',number(g,cap,0)))
 def jump():g.set('ItemId','DoubleJump');g.set('MaxLevel',g.get('DoubleJumpUnlocked',player(g),cls(P)));text(g,'Level',g.pure(MATH,'SelectString',A='1 / 1',B='0 / 1',bPickA=g.get('MaxLevel')))
 g.if_(isjump,jump,ordinary);read_price(g)
 g.if_(g.get('MaxLevel'),lambda:(text(g,'Cost','MAX LEVEL'),text(g,'Description','Upgrade fully installed.'),g.do(WT,'SetIsEnabled',self=g.get('Buy'),bInIsEnabled=False)))
g.if_(g.valid(rootref(g)),upgrade_refresh);g.build()
g=Graph(UP);on_click(g,'Buy');g.call('PurchaseItem',rootref(g),cls(SHOP),ItemId=g.get('ItemId'));g.build()
# Equipment cards expose actual per-zone damage and per-weapon ammo.
g=Graph(SLOT,'Refresh')
def slot_refresh():
 g.if_(eq(g,g.get('Index'),1),lambda:g.set('Weapon',g.get('CarriedSlot1',player(g),cls(P))),lambda:g.set('Weapon',g.get('CarriedSlot2',player(g),cls(P))))
 def have():
  wp=g.get('Weapon');text(g,'Name',weapon_name(g,wp));details=g.call('GetSupplyWeaponDetails',wp,cls(W));text(g,'Ammo',details.out('AmmoText'));text(g,'Damage',details.out('DamageText'));text(g,'Detail',details.out('DetailText'));update_image_for_weapon(g,'Icon',wp)
  text(g,'DropHint',g.pure(MATH,'SelectString',A='IN HAND  /  DRAG TO SWAP',B='DRAG TO SWAP SLOTS',bPickA=eq(g,g.get('Index'),g.get('ActiveCarriedSlot',player(g),cls(P)))))
 def empty():
  for name,value in [('Name','EMPTY'),('Ammo',''),('Damage',''),('Detail','Drag an owned weapon here.'),('DropHint','DROP TO EQUIP')]:text(g,name,value)
 g.if_(g.valid(g.get('Weapon')),have,empty);show(g,'Icon',g.valid(g.get('Weapon')))
 dragging=g.valid(g.get('DraggingWeapon',rootref(g),cls(SHOP)))
 g.do(BORDER,'SetBrushColor',self=g.get('DropBorder'),InBrushColor=g.pure(MATH,'SelectColor',A='(R=.08,G=.8,B=.52,A=1)',B='(R=.07,G=.25,B=.38,A=.85)',bPickA=dragging))
 g.if_(dragging,lambda:text(g,'DropHint','RELEASE HERE TO EQUIP / SWAP'))
g.if_(g.valid(rootref(g)),slot_refresh);g.build()
g=Graph(GHOST,'Configure');g.set('Weapon',g.inp('SourceWeapon'));update_image_for_weapon(g,'Icon',g.get('Weapon'));text(g,'Name',weapon_name(g,g.get('Weapon')));g.build()
# Native drag-and-drop: payload is the existing owned component; cancellation mutates no inventory.
for bp in [CARD,SLOT]:
 g=Graph(bp,'OnMouseButtonDown');g.set('InputReply',g.pure(LIB,'Unhandled'))
 def detect():
  g.set('SelectedWeapon',g.get('Weapon'),rootref(g),cls(SHOP));g.call('PlaySelect',rootref(g),cls(SHOP))
  g.set('InputReply',g.do(LIB,'DetectDragIfPressed',PointerEvent=g.inp('MouseEvent'),WidgetDetectingDrag=g.self,DragKey='LeftMouseButton'))
 g.if_(g.valid(g.get('Weapon')),detect);g.ret(ReturnValue=g.get('InputReply'));g.build()
 g=Graph(bp,'OnDragDetected');ghost=ui_create(g,GHOST);g.call('Configure',ghost,cls(GHOST),SourceWeapon=g.get('Weapon'));op=g.exec(g.bind(g.node('drag'),{'Class':DRAG,'DefaultDragVisual':ghost,'Payload':g.get('Weapon'),'Tag':'GhostProtocolWeapon'}))
 g.set('DraggingWeapon',g.get('Weapon'),rootref(g),cls(SHOP));g.call('PostMessage',rootref(g),cls(SHOP),Message='Weapon transfer standing by. Confirm a mount.');g.ret(Operation=op);g.build()
 g=Graph(bp,'OnDragCancelled');g.call('ClearDrag',rootref(g),cls(SHOP));g.call('PostMessage',rootref(g),cls(SHOP),Message='Transfer cancelled. Your loadout is secure.');g.build()
g=Graph(SLOT,'OnDrop');g.set('DropSucceeded',False);wp=g.cast(g.get('Payload',g.inp('Operation'),DRAG),cls(W));g.set('DropSucceeded',g.call('EquipWeapon',rootref(g),cls(SHOP),Weapon=wp,Slot=g.get('Index')).out('Success'));g.ret(ReturnValue=g.get('DropSucceeded'));g.build()
for fn in ['OnDragEnter','OnDragLeave']:
 g=Graph(SLOT,fn);g.call('Refresh');g.build()
# Retain the original shop, source wallet delegates and controller close contract.
g=Graph(HOST,'CloseSupplyV2');g.do(WT,'RemoveFromParent');g.notify('OnAlphaCloseRequested');g.build()
g=Graph(HOST,'InitializeSupplyV2')
for w in run('inspect',HOST)['widgets']:
 if w['name']!='RootCanvas':
  g.do(WT,'SetVisibility',self=g.get(w['name']),InVisibility='Collapsed');g.do(WT,'SetRenderOpacity',self=g.get(w['name']),InOpacity=0)
view=ui_create(g,SHOP);g.set('SupplyV2',view);g.set('Host',g.self,view,cls(SHOP));slot=g.do('/Script/UMG.CanvasPanel','AddChildToCanvas',self=g.cast(g.pure(WT,'GetParent',self=g.get('Title')),'/Script/UMG.CanvasPanel'),Content=view)
g.do('/Script/UMG.CanvasPanelSlot','SetAnchors',self=slot,InAnchors='(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1))');g.do('/Script/UMG.CanvasPanelSlot','SetOffsets',self=slot,InOffset='(Left=0,Top=0,Right=0,Bottom=0)');g.build()
g=Graph(HOST,'OnPreviewKeyDown');r=g.call('HandleSupplyKey',g.get('SupplyV2'),cls(SHOP),KeyEvent=g.inp('InKeyEvent')).out('Reply');g.ret(ReturnValue=r);g.build()
old=inspect_graph(HOST,'EventGraph')
if not any(n.get('function')=='InitializeSupplyV2' for n in old['nodes']):
 n=next(n for n in old['nodes'] if n['title']=='Event Construct')
 # Keep the source construct chain and its wallet delegate bindings.
 edges=[e for e in n['edges'] if e['direction']=='out' and e['pin']=='then'];g=Graph(HOST);g.tail=[Pin(n['id'],'then')];g.call('InitializeSupplyV2');g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges];g.build(clear=False)
if not any(n.get('function')=='SetVisibility' and any(p['name']=='InVisibility' and p['default']=='Collapsed' for p in n['pins']) for n in inspect_graph(HOST,'ConfigureAlphaPreview')['nodes']):
 append(HOST,'ConfigureAlphaPreview',lambda g:g.do(WT,'SetVisibility',self=g.get('NextStageText'),InVisibility='Collapsed'))
for bp in [SHOP,CARD,UP,SLOT,GHOST,HOST]:safe_save(bp)
(ROOT/'Saved/Presentation/supply-logic.json').write_text(json.dumps({bp:run('compile',bp) for bp in [SHOP,CARD,UP,SLOT,GHOST,HOST]},indent=2))

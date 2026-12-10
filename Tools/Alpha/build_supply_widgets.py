"""Claude supply terminal layout, native reusable UMG widgets and signatures."""
from shop_common import *
for bp in [SHOP,CARD,UP,SLOT,GHOST]:run('create',bp,parent=USER)
for bp,names in [(CARD,['OnMouseButtonDown','OnDragDetected','OnDragCancelled']),(SLOT,['OnDrop','OnDragEnter','OnDragLeave','OnMouseButtonDown','OnDragDetected','OnDragCancelled']),(SHOP,['OnPreviewKeyDown'])]:
 for name in names:run('override',bp,name=name)
for n,sub in [('Player',cls(P)),('Wallet',cls(WALLET)),('Host',cls(HOST)),('SelectedWeapon',cls(W)),('DraggingWeapon',cls(W))]:var(SHOP,n,'object','None',sub)
var(SHOP,'UpgradeTab');var(SHOP,'NextRefresh','float',0);var(SHOP,'LastUISelect','float',-1)
for n,t in [('CatalogueIds','name'),('CatalogueCosts','string'),('CatalogueDescriptions','string')]:var(SHOP,n,t,'',container='array')
for bp in [CARD,UP,SLOT]:
 var(bp,'Terminal','object','None',cls(SHOP));var(bp,'Index','int',0)
for bp in [CARD,SLOT]:var(bp,'Weapon','object','None',cls(W))
for bp in [CARD,UP]:var(bp,'ItemId','name','None');var(bp,'Price','int',0);var(bp,'Available');var(bp,'MaxLevel')
var(SLOT,'DropSucceeded');var(SHOP,'StatusMessage','string','Mission Control: Supply link is open. Refit and report ready.')
run('defaults',SHOP,props={'StatusMessage':'Mission Control: Supply link is open. Refit and report ready.'})
var(GHOST,'Weapon','object','None',cls(W))
for bp in [SHOP,GHOST,CARD,UP,SLOT]:defaults(bp,bIsFocusable='True')
for bp in [CARD,UP,SLOT]:signature(bp,'Setup',[param('OwnerTerminal','object',cls(SHOP)),param('ItemIndex','int')]);signature(bp,'Refresh')
signature_all(SHOP,[('InitializeTerminal',[],[]),('RefreshTerminal',[],[]),('ShowTab',[param('Upgrades','bool')],[]),('PostMessage',[param('Message','string')],[]),('PurchaseItem',[param('ItemId','name')],[]),('EquipWeapon',[param('Weapon','object',cls(W)),param('Slot','int')],[param('Success','bool')]),('CloseTerminal',[],[]),('PlaySelect',[],[]),('ClearDrag',[],[])])
var(SHOP,'EquipSucceeded')
signature(GHOST,'Configure',[param('SourceWeapon','object',cls(W))])
signature_all(P,[('GetSupplyStats',[],[param('Vitals','string'),param('Combat','string')])])
signature_all(W,[('GetSupplyWeaponDetails',[],[param('DamageText','string'),param('AmmoText','string'),param('DetailText','string')])])
# The UI consumes a game-side snapshot; active component modifiers are authoritative.
g=Graph(P,'GetSupplyStats');walk=g.get('MaxWalkSpeed',g.get('CharacterMovement'),'/Script/Engine.CharacterMovementComponent');walk=g.pure(MATH,'SelectFloat',A=g.op('Divide_DoubleDouble',walk,g.get('AlphaSprintMultiplier')),B=walk,bPickA=g.get('AlphaSprinting'));walk=g.op('Divide_DoubleDouble',walk,100)
heal=g.op('Multiply_DoubleDouble',g.get('HealLevel'),.005)
vitals=cat(g,'HEALTH  ',number(g,g.get('Current HP')),' / ',number(g,g.get('Max HP')),' HP\nWALK  ',number(g,walk),' m/s\nSPRINT  ',number(g,g.op('Multiply_DoubleDouble',walk,g.get('AlphaSprintMultiplier'))),' m/s\nREGEN  ',number(g,g.get('AlphaRegenPerSecond')),' HP/s\nKILL HEAL  ',number(g,g.op('Multiply_DoubleDouble',heal,100)),'% / ',number(g,g.op('Multiply_DoubleDouble',heal,g.get('Max HP'))),' HP\nDOUBLE JUMP  ',g.pure(MATH,'SelectString',A='UNLOCKED',B='LOCKED',bPickA=g.get('DoubleJumpUnlocked')))
a=g.get('Active Weapon Component');wp=g.cast(a,cls(W));pierce=g.pure(SYS,'MakeLiteralDouble',Value=0)
for level,pct in [(1,25),(2,40),(3,55)]:pierce=g.pure(MATH,'SelectFloat',A=pct,B=pierce,bPickA=eq(g,g.get('PierceLevel'),level))
decay=g.pure(MATH,'SelectInt',A=50,B=g.pure(MATH,'SelectInt',A=55,B=60,bPickA=eq(g,g.get('BounceLevel'),2)),bPickA=g.op('LessEqual_IntInt',g.get('BounceLevel'),1))
def bonus(name):return number(g,g.op('Multiply_DoubleDouble',g.op('Subtract_DoubleDouble',g.get(name,wp,cls(W)),1),100),0)
combat=cat(g,'DAMAGE  +',bonus('Damage Multiplier'),'%\nFIRE RATE  +',bonus('Fire Rate Multiplier'),'%\nRELOAD SPEED  +',bonus('Reload Speed Multiplier'),'%\nRECOIL REDUCTION  ',number(g,g.op('Multiply_DoubleDouble',g.op('Subtract_DoubleDouble',1,g.get('AlphaRecoilMultiplier')),100),0),'%\nRICOCHET  ',number(g,g.get('BounceLevel'),0),' / ',number(g,decay,0),'% retained\nSHIELD PIERCE  ',number(g,pierce,0),'%')
g.ret(Vitals=vitals,Combat=combat);g.build()
g=Graph(W,'GetSupplyWeaponDetails');damage=g.op('Multiply_DoubleDouble',g.get('Damage'),g.get('Damage Multiplier'))
damage_text=cat(g,'HEAD ',number(g,g.op('Multiply_DoubleDouble',damage,2)),'    CHEST ',number(g,damage),'    LEGS ',number(g,g.op('Multiply_DoubleDouble',damage,.6)))
ammo=cat(g,number(g,g.get('Magazine Ammo'),0),' / ',number(g,g.get('Reserve Ammo'),0),'   MAG / RESERVE')
normal=g.pure(SYS,'MakeLiteralString',Value='Reference damage against an unshielded target.')
pellet=cat(g,'PER PELLET x',number(g,g.get('PelletsPerShot'),0),' | CHEST MAX ',number(g,g.op('Multiply_DoubleDouble',damage,g.get('PelletsPerShot'))),'\nFULL TO ',number(g,g.op('Divide_DoubleDouble',g.get('PelletFalloffStartCm'),100)),'m | ',number(g,g.op('Multiply_DoubleDouble',g.get('PelletMinimumDamageFraction'),100),0),'% AT ',number(g,g.op('Divide_DoubleDouble',g.get('PelletFalloffEndCm'),100)),'m')
g.ret(DamageText=damage_text,AmmoText=ammo,DetailText=g.pure(MATH,'SelectString',A=pellet,B=normal,bPickA=g.op('Greater_IntInt',g.get('PelletsPerShot'),0)));g.build()
# 1600 x 900 design scales through ScaleBox and remains readable at 1440 x 900.
widgets=body(1600,900,True)+[box('Scrim',0,0,1600,900,'(R=.002,G=.008,B=.017,A=.20)'),box('Header',32,25,1536,90),box('LeftPanel',32,125,930,650),box('RightPanel',980,125,588,650),label('Title',52,43,500,45,'SUPPLY TERMINAL',26,BLUE),label('Stage',54,86,700,24,'STAGE BREAK',16,MUTED),label('Balance',1100,52,290,38,'TOKENS 0',23,ORANGE),label('EquipmentTitle',1000,140,540,30,'EQUIPPED WEAPONS',20,BLUE),label('StatsTitle',1000,576,540,28,'OPERATOR TELEMETRY',18,BLUE),label('Vitals',1000,610,270,170,'',15),label('Combat',1270,610,280,170,'',15),label('Message',50,799,1510,32,'Mission Control: Supply link is open. Refit and report ready.',19,BLUE),label('Hint',50,842,1510,30,'INTERFACE  /  Drag to equip  |  [1 / 2] Assign selected  |  [E / Esc] Close  |  [Q / Wheel] Switch in field',16,MUTED)]
widgets+=button('Close',1410,48,136,43,'CLOSE')+button('WeaponsTab',52,145,210,43,'WEAPONS')+button('UpgradesTab',278,145,210,43,'UPGRADES')
widgets += [dict(name='WeaponsPanel',**{'class':'/Script/UMG.CanvasPanel'},x=52,y=205,w=890,h=550,parent='Body'),dict(name='UpgradesPanel',**{'class':'/Script/UMG.CanvasPanel'},x=52,y=205,w=890,h=550,parent='Body')]
for i in range(4):widgets.append(dict(name='WeaponCard'+str(i),**{'class':cls(CARD)},x=(i%2)*450,y=(i//2)*280,w=430,h=260,parent='WeaponsPanel'))
widgets += [dict(name='UpgradeScroll',**{'class':'/Script/UMG.ScrollBox'},parent='UpgradesPanel',x=0,y=0,w=890,h=550,props={'AlwaysShowScrollbar':'True','ScrollBarThickness':'(X=4,Y=4)'}),dict(name='UpgradeGridSize',**{'class':'/Script/UMG.SizeBox'},parent='UpgradeScroll',props={'WidthOverride':'880','HeightOverride':'734','bOverride_WidthOverride':'True','bOverride_HeightOverride':'True'}),dict(name='UpgradeGrid',**{'class':'/Script/UMG.CanvasPanel'},parent='UpgradeGridSize')]
for i in range(10):widgets.append(dict(name='UpgradeCard'+str(i),**{'class':cls(UP)},x=(i%2)*445,y=(i//2)*148,w=430,h=142,parent='UpgradeGrid'))
for i in [1,2]:widgets.append(dict(name='Slot'+str(i),**{'class':cls(SLOT)},x=1000,y=180+(i-1)*195,w=548,h=182,parent='Body'))
for n,x,y,w,h in [('Left',32,125,930,650),('Right',980,125,588,650),('Top',32,25,1536,90)]:
 widgets += [box(n+'EdgeGlow',x,y,w,3,'(R=.1,G=.48,B=.85,A=.12)'),box(n+'Edge',x,y,w,1,'(R=.25,G=.67,B=1,A=.5)')]
run('widget',SHOP,widgets=widgets)
widgets=body(430,260)+[box('CardBorder',0,0,430,260,'(R=.04,G=.16,B=.23,A=.34)'),box('CardBG',1,1,428,258,RAISED),label('Name',18,13,250,27,'WEAPON',20,BLUE),label('Badge',280,16,140,25,'',14,MUTED),img('Icon',95,42,240,120),label('Description',18,156,394,48,'',14,MUTED),label('Cost',18,197,210,28,'',17,ORANGE)]
widgets+=button('Buy',252,194,160,44,'BUY')+button('Equip1',18,213,190,35,'EQUIP 1')+button('Equip2',222,213,190,35,'EQUIP 2')
next(x for x in widgets if x['name']=='Description')['props']['AutoWrapText']='True'
run('widget',CARD,widgets=widgets)
widgets=body(430,142)+[box('CardBG',0,0,430,142,RAISED),img('Icon',12,15,50,50),label('Name',76,8,242,25,'UPGRADE',16,BLUE),label('Level',330,9,94,25,'',14,MUTED),label('Description',76,33,340,70,'',14,MUTED),label('Cost',76,112,196,24,'',15,ORANGE)]+button('Buy',300,110,115,27,'BUY')
# Wrapped next-level description comes from the authoritative catalogue row.
next(x for x in widgets if x['name']=='Description')['props'].update({'AutoWrapText':'True','Clipping':'ClipToBounds','OverflowPolicy':'Ellipsis'})
run('widget',UP,widgets=widgets)
widgets=body(548,182)+[box('DropBorder',0,0,548,182,'(R=.07,G=.25,B=.38,A=.48)'),box('SlotBG',2,2,544,178,RAISED),label('SlotLabel',16,10,170,24,'SLOT',17,BLUE),label('Name',185,10,280,27,'EMPTY',20),img('Icon',18,40,160,80),label('Ammo',185,43,345,28,'',18),label('Damage',185,79,345,28,'',15,BLUE),label('Detail',185,109,345,47,'',13,MUTED),label('DropHint',16,155,510,24,'DRAG A WEAPON HERE',14,BLUE)]
next(x for x in widgets if x['name']=='Detail')['props']['AutoWrapText']='True'
run('widget',SLOT,widgets=widgets)
run('widget',GHOST,widgets=body(240,140)+[box('BG',0,0,240,140,'(R=.01,G=.05,B=.08,A=.8)'),img('Icon',15,8,210,105),label('Name',15,111,210,26,'',15,BLUE)])
# All setup functions are separately authored in build_supply_logic.py.
for bp in [P,W,SHOP,CARD,UP,SLOT,GHOST]:safe_save(bp)
(ROOT/'Saved/Presentation/supply-widget-layout.json').write_text(json.dumps({bp:run('inspect',bp) for bp in [SHOP,CARD,UP,SLOT]},indent=2))

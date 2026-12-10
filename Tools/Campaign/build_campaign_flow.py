"""Coordinate the existing Alpha player/wallet/director across twelve rounds."""
from common import *
from campaign_copy import BRIEFINGS,LOGOUT_LINES,PROLOGUE,PROLOGUE_HINT,SIM_START,REVEAL
# Phase: 0 menu, 1 initial/load, 2 combat, 3 dissolve, 4 shop, 5 transfer,
# 6 victory, 7 dead, 8 reveal, 9 prologue, 11 between-round field view.
for n,t,val,subtype in [('CampaignState','object','None',cls(G)),('CampaignScreen','object','None',cls(SCREEN)),('CampaignInitialized','bool','false',''),('CampaignMode','int',0,''),('CampaignClock','float',0,''),('CampaignElapsed','float',0,''),('CampaignMapPath','name','',''),('CampaignMapTitle','string','',''),('CampaignTargetMap','int',0,''),('CampaignTravelIssued','bool','false',''),('CampaignLastClear','int',0,''),('CampaignFDown','bool','false',''),('CampaignFArmed','bool','true',''),('CampaignFStarted','float',0,''),('CampaignFProgress','float',0,''),('CampaignMessage','string','',''),('CampaignMessageUntil','float',0,''),('CampaignCommands','string','',''),('CampaignArchiveOpen','bool','false','')]:v(C,n,t,val,subtype)
for fn in ['InitializeCampaign','EnsureCampaignActors','ResolveCampaignTarget','PrepareCampaignPawn','RestoreCampaignSnapshot','BeginNewCampaign','ContinueCampaign','TryCampaignLogout','CampaignRoundCleared','ConfirmCampaignDeparture','LaunchCampaignRound','ShowCampaignLoading','FinishCampaign','PulseCampaign','OpenTestRecords','CloseTestRecords','SaveSupplyCheckpoint']:signature(C,fn)
signature(C,'SetCampaignReadyKey',[param('Held','bool')]);signature(C,'SnapshotCampaign',[param('ResumeStage','int')]);v(G,'CheckpointStage','int',1)
# Cross-level state uses only values/asset identities, never world object references.
def state(g):return g.get('CampaignState')
def player(g):return g.get('AlphaPlayer')
def director(g):return g.get('AlphaDirector')
def setmode(g,mode):g.set('CampaignMode',mode);g.set('CampaignClock',g.now())
def freeze(g):g.call('StopAlphaWeapons');g.call('SetAlphaInput',Enabled=False);g.set('FlowState',5);g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=CTRL)
def screen(g,z=200):g.do(WT,'RemoveFromParent',self=g.get('CampaignScreen'));g.do(USER,'AddToViewport',self=g.get('CampaignScreen'),ZOrder=z);g.do(WT,'SetVisibility',self=g.get('CampaignScreen'),InVisibility='SelfHitTestInvisible')
def hide_screen(g):g.do(WT,'SetVisibility',self=g.get('CampaignScreen'),InVisibility='Collapsed')
def find_weapon(g,kind):return g.call('Get Weapon of Type',player(g),cls(P),**{'Weapon Type':'NewEnumerator'+str(kind)})
def value(g,name):return g.get(name,state(g),cls(G))
def put(g,name,val):return g.set(name,val,state(g),cls(G))

g=Graph(C,'EnsureCampaignActors')
for bp in [GUI,LORE]:
 actor=g.do(GAME,'GetActorOfClass',ActorClass=cls(bp));g.if_(no(g,g.valid(actor)),lambda bp=bp:spawn(g,bp))
g.build()
g=Graph(C,'ResolveCampaignTarget');g.set('CampaignTargetMap',g.pure(MATH,'Clamp',Value=g.op('Divide_IntInt',g.op('Subtract_IntInt',value(g,'Stage'),1),2),Min=0,Max=5))
for i,spec in enumerate(MAPS):g.if_(eq(g,g.get('CampaignTargetMap'),i),lambda spec=spec:(g.set('CampaignMapPath',spec['path']),g.set('CampaignMapTitle',spec['title'])))
g.build()
g=Graph(C,'SnapshotCampaign');p=player(g);wallet=g.get('AlphaWallet');put(g,'HasSnapshot',True);put(g,'HasCheckpoint',True);put(g,'CheckpointStage',g.inp('ResumeStage'));put(g,'SavedHealth',g.get('Current HP',p,cls(P)));put(g,'SavedBalance',g.get('Balance',wallet,cls(WALLET)));put(g,'SavedDoubleJump',g.get('DoubleJumpUnlocked',p,cls(P)));put(g,'SavedActiveSlot',g.get('ActiveCarriedSlot',p,cls(P)));put(g,'TotalKills',g.get('DeathNotifications',director(g),cls(D)))
put(g,'SavedItems',g.do(SET,'Set_ToArray',A=g.get('OwnedItemsIds',wallet,cls(WALLET))).out('Result'))
for n in LEVELS:put(g,'Saved'+n,g.get(n,p,cls(P)))
for n in [1,2]:
 slot=g.get('CarriedSlot'+str(n),p,cls(P));put(g,'SavedSlot'+str(n),-1)
 g.if_(g.valid(slot),lambda n=n,slot=slot:put(g,'SavedSlot'+str(n),g.pure(MATH,'Conv_ByteToInt',InByte=g.get('Weapon Class',slot,cls(W)))))
for short,bp,kind in WEAPONS:
 found=find_weapon(g,kind);put(g,'Own'+short,g.valid(found.out('Current Weapon of Type')));weapon=found.out('Current Weapon of Type')
 def capture(short=short,weapon=weapon):
  for dest,src in [('Mag','Magazine Ammo'),('Reserve','Reserve Ammo'),('Mode','Fire Mode')]:put(g,dest+short,g.get(src,weapon,cls(W)))
 g.if_(g.valid(weapon),capture)
g.build()
g=Graph(C,'RestoreCampaignSnapshot');p=player(g);wallet=g.get('AlphaWallet')
def restore():
 for n in LEVELS:g.set(n,value(g,'Saved'+n),p,cls(P))
 g.set('DoubleJumpUnlocked',value(g,'SavedDoubleJump'),p,cls(P));g.call('RecalculateAlphaAttributes',p,cls(P));g.call('RecalculateAlphaVitality',p,cls(P))
 g.set('Current HP',value(g,'SavedHealth'),p,cls(P));g.set('Balance',value(g,'SavedBalance'),wallet,cls(WALLET));g.do(SET,'Set_Clear',TargetSet=g.get('OwnedItemsIds',wallet,cls(WALLET)))
 g.each(value(g,'SavedItems'),lambda item,i:g.do(SET,'Set_Add',TargetSet=g.get('OwnedItemsIds',wallet,cls(WALLET)),NewItem=item))
 for short,bp,kind in WEAPONS:
  def grant(short=short,bp=bp,kind=kind):
   if kind!=1:g.call('GrantComponentWeapon',p,cls(P),WeaponClass=cls('/Game/_Project/Props/Weapons/'+bp))
   found=find_weapon(g,kind);weapon=found.out('Current Weapon of Type')
   for dst,src in [('Magazine Ammo','Mag'),('Reserve Ammo','Reserve'),('Fire Mode','Mode')]:g.set(dst,value(g,src+short),weapon,cls(W))
  g.if_(value(g,'Own'+short),grant)
 for n in [1,2]:
  g.set('CarriedSlot'+str(n),'None',p,cls(P))
  for short,bp,kind in WEAPONS:
   g.if_(eq(g,value(g,'SavedSlot'+str(n)),kind),lambda n=n,kind=kind:g.set('CarriedSlot'+str(n),find_weapon(g,kind).out('Current Weapon of Type'),p,cls(P)))
 g.set('ActiveCarriedSlot',value(g,'SavedActiveSlot'),p,cls(P));g.call('ApplyAlphaWeaponStats',p,cls(P));g.call('ResetCarriedSwitch',p,cls(P));g.call('ApplyCarriedSlot',p,cls(P),Slot=value(g,'SavedActiveSlot'));g.set('DeathNotifications',value(g,'TotalKills'),director(g),cls(D))
g.if_(value(g,'HasSnapshot'),restore);g.build()
g=Graph(C,'PrepareCampaignPawn');g.set('FlowState',4);g.call('StartAlphaRun');g.set('Running',False,director(g),cls(D));g.set('PendingSpawns',0,director(g),cls(D));g.set('Phase',2,director(g),cls(D));g.set('WaveIndex',g.op('Subtract_IntInt',value(g,'Stage'),1),director(g),cls(D));g.set('StageStartEvents',g.op('Subtract_IntInt',value(g,'Stage'),1),director(g),cls(D));g.call('RestoreCampaignSnapshot');freeze(g);g.build()
g=Graph(C,'InitializeCampaign')
def init():
 g.set('CampaignState',g.cast(g.pure(GAME,'GetGameInstance'),cls(G)));g.call('LoadArchive',state(g),cls(G));g.call('EnsureCampaignActors')
 g.set('CampaignScreen',g.cast(g.do(UI,'Create',WidgetType=cls(SCREEN),OwningPlayer=g.self),cls(SCREEN)));g.do(USER,'AddToViewport',self=g.get('CampaignScreen'),ZOrder=200);hide_screen(g);g.set('CampaignInitialized',True)
 def arriving():
  put(g,'TravelPending',False);g.call('ResolveCampaignTarget');g.call('PrepareCampaignPawn');g.set('CampaignTravelIssued',True);setmode(g,5);screen(g)
 g.if_(value(g,'TravelPending'),arriving)
g.if_(both(g,g.get('AlphaReady'),no(g,g.get('CampaignInitialized'))),init);g.build();hook(C,'InitializeAlphaSession','InitializeCampaign')
g=Graph(C,'BeginNewCampaign');g.do(GAME,'SetGamePaused',bPaused=False);g.call('NewTestRecord',state(g),cls(G));g.call('ResolveCampaignTarget');g.set('CampaignLastClear',0);g.set('CampaignTravelIssued',False);freeze(g);setmode(g,1);screen(g);g.build()
g=Graph(C,'ContinueCampaign')
def resume():
 g.do(GAME,'SetGamePaused',bPaused=False);g.call('ResolveCampaignTarget');g.set('CampaignLastClear',g.op('Subtract_IntInt',value(g,'Stage'),1));g.set('CampaignTravelIssued',False);freeze(g);setmode(g,1);screen(g)
g.if_(value(g,'HasCheckpoint'),resume);g.build()
g=Graph(C,'TryCampaignLogout')
def failed():
 put(g,'NeedLogout',False);put(g,'StatsEnabled',True);put(g,'FreshRun',False);g.set('CampaignCommands',LOGOUT_LINES);g.set('CampaignTravelIssued',True);g.call('SnapshotCampaign',ResumeStage=1);g.call('PersistArchive',state(g),cls(G));freeze(g);setmode(g,5);screen(g)
g.if_(eq(g,g.get('CampaignMode'),9),failed);g.build()
g=Graph(C,'CampaignRoundCleared');put(g,'RoundsCleared',value(g,'Stage'));g.set('CampaignLastClear',value(g,'Stage'));put(g,'TotalKills',g.get('DeathNotifications',director(g),cls(D)));freeze(g);setmode(g,3);screen(g);g.set('CampaignFDown',False);g.set('CampaignFArmed',True);g.set('CampaignFProgress',0);g.set('CampaignFStarted',0);g.build()
g=Graph(C,'SaveSupplyCheckpoint')
g.if_(both(g,eq(g,g.get('CampaignMode'),4),eq(g,g.get('FlowState'),3)),lambda:(g.call('SnapshotCampaign',ResumeStage=g.pure(MATH,'Min',A=12,B=g.op('Add_IntInt',value(g,'Stage'),1))),g.call('PersistArchive',state(g),cls(G))));g.build()
g=Graph(C,'SetCampaignReadyKey');g.set('CampaignFDown',g.inp('Held'))
g.if_(no(g,g.inp('Held')),lambda:(g.set('CampaignFArmed',True),g.set('CampaignFStarted',0),g.set('CampaignFProgress',0)));g.build()
g=Graph(C,'ConfirmCampaignDeparture');g.set('CampaignFDown',False);g.set('CampaignFArmed',False);g.set('CampaignFProgress',0);g.set('CampaignFStarted',0);put(g,'Stage',g.op('Add_IntInt',value(g,'Stage'),1));g.call('SnapshotCampaign',ResumeStage=value(g,'Stage'));g.call('PersistArchive',state(g),cls(G));g.call('ResolveCampaignTarget');setmode(g,5);g.call('CloseAlphaShop');freeze(g);screen(g);g.set('CampaignTravelIssued',True);g.set('CampaignCommands','')
current=g.do(GAME,'GetCurrentLevelName',bRemovePrefixString=True)
for spec in MAPS:g.if_(both(g,g.pure(STR,'EqualEqual_StrStr',A=current,B=spec['name']),g.pure(STR,'NotEqual_StrStr',A=g.get('CampaignMapTitle'),B=spec['title'])),lambda:g.set('CampaignTravelIssued',False))
g.build()
g=Graph(C,'LaunchCampaignRound');p=player(g);d=director(g)
for i,kind in enumerate(['Basic','Fast','Tank','Sniper']):
 g.do(ARRAY,'Array_Clear',TargetArray=g.get('Roster'+kind,d,cls(D)))
 for row in ROSTERS:g.do(ARRAY,'Array_Add',TargetArray=g.get('Roster'+kind,d,cls(D)),NewItem=g.pure(SYS,'MakeLiteralInt',Value=row[i]))
g.set('WaveIndex',g.op('Subtract_IntInt',value(g,'Stage'),1),d,cls(D));g.set('Phase',2,d,cls(D));g.set('PendingSpawns',0,d,cls(D));g.set('Running',True,d,cls(D));g.set('RewardRunId',g.get('RunId',d,cls(D)),d,cls(D));g.set('AlphaRunActive',True,p,cls(P));g.set('FlowState',1);g.call('SetAlphaInput',Enabled=True);g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=CTRL);g.call('StartNextWave',d,cls(D));put(g,'StatsEnabled',True);setmode(g,2);hide_screen(g)
for i,line in enumerate(BRIEFINGS,1):g.if_(eq(g,value(g,'Stage'),i),lambda line=line:g.set('CampaignMessage','Mission Control: '+line))
g.set('CampaignMessageUntil',add(g,g.now(),8));g.build()
g=Graph(C,'FinishCampaign');put(g,'TotalKills',g.get('DeathNotifications',director(g),cls(D)));put(g,'Completed',True);g.call('ArchiveTestRecord',state(g),cls(G),Result='COMPLETED');g.set('FlowState',6);setmode(g,6);screen(g);g.call('OpenTestRecords');g.build()
# Preserve the teammate menus and reset button by routing their existing entry call.
g=Graph(C,'HandleAlphaEnter');g.if_(either(g,eq(g,g.get('FlowState'),0),either(g,eq(g,g.get('FlowState'),4),eq(g,g.get('FlowState'),6))),lambda:g.call('BeginNewCampaign'));g.build()
# Old field-only F polling must not overwrite the new shop confirmation state.
Graph(C,'PulseAlphaReady').build()
# Prologue L is a controller key; it cannot be bypassed by Enter or shop actions.
old=inspect_graph(C,'EventGraph')
if not any(n['node_class']=='K2Node_InputKey' and n['title']=='L' for n in old['nodes']):
 g=Graph(C);g.tail=[];g.key('L');g.call('TryCampaignLogout');g.build(clear=False)
compile_save(C)

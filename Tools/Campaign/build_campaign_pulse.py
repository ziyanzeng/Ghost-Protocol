from common import *
from campaign_copy import *
for n in ['CampaignPrepared']:v(C,n)
v(C,'CampaignFrameMode','int',0)
signature(C,'UpdateCampaignFrame',[param('Delta','float')])
def st(g):return g.get('CampaignState')
def val(g,n):return g.get(n,st(g),cls(G))
def put(g,n,x):g.set(n,x,st(g),cls(G))
def pc_mode(g,n):g.set('CampaignMode',n);g.set('CampaignClock',g.now())
def display(g,mode,tile=1,progress=0,title='',commands='',detail=''):
 g.call('DisplayScreen',g.get('CampaignScreen'),cls(SCREEN),Mode=mode,TileProgress=tile,LoadingProgress=progress,Heading=title,Commands=commands,Detail=detail)
def visible(g,z=200):g.do(WT,'RemoveFromParent',self=g.get('CampaignScreen'));g.do(USER,'AddToViewport',self=g.get('CampaignScreen'),ZOrder=z);g.do(WT,'SetVisibility',self=g.get('CampaignScreen'),InVisibility='SelfHitTestInvisible')
def hidden(g):g.do(WT,'SetVisibility',self=g.get('CampaignScreen'),InVisibility='Collapsed')
def freeze(g):g.call('SetAlphaInput',Enabled=False);g.set('FlowState',5);g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True)
def elapsed(g):return g.get('CampaignElapsed')
def ge(g,a,b):return g.op('GreaterEqual_DoubleDouble',a,b)
def loadmap(g):
 put(g,'TravelPending',True);g.set('CampaignTravelIssued',True);g.do('/Script/UMG.WidgetLayoutLibrary','RemoveAllWidgets');g.do(GAME,'OpenLevel',LevelName=g.get('CampaignMapPath'),bAbsolute=True,Options='')
def same_map(g):
 name=g.do(GAME,'GetCurrentLevelName',bRemovePrefixString=True);wanted=g.pure(STR,'Conv_NameToString',InName=g.get('CampaignMapPath'))
 return g.pure(STR,'EndsWith',SourceString=wanted,InSuffix=name,SearchCase='IgnoreCase')
g=Graph(C,'ShowCampaignLoading');progress=g.pure(MATH,'FClamp',Value=div(g,elapsed(g),4.2),Min=0,Max=1)
g.set('CampaignMessage','> Establishing environment link...')
for threshold,line in [(.3,'> Simulation environment loading in...'),(.7,'> Preparing battle parameters...'),(1.1,'> Synchronizing equipment telemetry...'),(1.6,'> Validating navigation and hostile routes...'),(2.1,'> Environment link established. Stand by...')]:
 g.if_(ge(g,elapsed(g),threshold),lambda line=line:g.set('CampaignMessage',line))
commands=cat(g,g.get('CampaignCommands'),cat(g,'\n',g.get('CampaignMessage')))
heading=g.pure(MATH,'SelectString',A=SIM_START,B=cat(g,'ENVIRONMENT TRANSFER  /  ',g.get('CampaignMapTitle')),bPickA=val(g,'NeedLogout'))
g.if_(g.pure(STR,'Contains',SearchIn=g.get('CampaignCommands'),Substring='Log out failed',bUseCase=False,bSearchFromEnd=False),lambda:display(g,5,1,progress,LOGOUT_TITLE,commands,'Mission Control: Remain in the linked environment. Await battle authorization.'),lambda:display(g,5,1,progress,heading,commands,'Mission Control: Maintain link integrity. Await deployment.'));g.build()
g=Graph(C,'UpdateCampaignFrame')
def tick():
 g.set('CampaignElapsed',sub(g,g.now(),g.get('CampaignClock')))
 # Snapshot mode once: a state transition must not run the next state with the old elapsed time.
 g.set('CampaignFrameMode',g.get('CampaignMode'));mode=g.get('CampaignFrameMode');flow=g.get('FlowState');d=g.get('AlphaDirector')
 def active_time():put(g,'RunSeconds',add(g,val(g,'RunSeconds'),g.inp('Delta')))
 g.if_(both(g,val(g,'StatsEnabled'),either(g,both(g,eq(g,mode,2),eq(g,flow,1)),either(g,both(g,eq(g,mode,4),eq(g,flow,3)),both(g,eq(g,mode,11),eq(g,flow,1))))),active_time)
 def initial():
  g.call('ShowCampaignLoading')
  def begin():
   def prepare():
    g.call('PrepareCampaignPawn');g.set('CampaignTravelIssued',True)
   g.if_(no(g,g.get('CampaignTravelIssued')),prepare)
   def ready():
    def prologue():
     pc_mode(g,9);hidden(g);g.set('FlowState',1);g.call('SetAlphaInput',Enabled=True);g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=CTRL);g.set('CampaignMessage',PROLOGUE);g.set('CampaignMessageUntil',add(g,g.now(),3600))
    g.if_(val(g,'NeedLogout'),prologue,lambda:pc_mode(g,8))
   g.if_(both(g,ge(g,elapsed(g),4.2),g.call('CanRevealCampaign').out('Ready')),ready)
  g.if_(ge(g,elapsed(g),.75),lambda:g.if_(same_map(g),begin,loadmap_fn))
 def loadmap_fn():loadmap(g)
 g.if_(eq(g,mode,1),initial)
 def transfer():
  g.call('ShowCampaignLoading')
  g.if_(both(g,no(g,g.get('CampaignTravelIssued')),ge(g,elapsed(g),.75)),lambda:loadmap(g))
  g.if_(both(g,g.get('CampaignTravelIssued'),both(g,ge(g,elapsed(g),4.2),g.call('CanRevealCampaign').out('Ready'))),lambda:pc_mode(g,8))
 g.if_(eq(g,mode,5),transfer)
 def reveal():
  display(g,8,sub(g,1,g.pure(MATH,'FClamp',Value=div(g,elapsed(g),.35),Min=0,Max=1)))
  g.if_(ge(g,elapsed(g),.35),lambda:g.call('LaunchCampaignRound'))
 g.if_(eq(g,mode,8),reveal)
 def combat():
  def dead():
   put(g,'Deaths',g.op('Add_IntInt',val(g,'Deaths'),1));put(g,'TotalKills',g.get('DeathNotifications',d,cls(D)));g.call('ArchiveTestRecord',st(g),cls(G),Result='TERMINATED');pc_mode(g,7);hidden(g);g.set('FlowState',6);g.call('OpenTestRecords')
  g.if_(eq(g,flow,4),dead)
  cleared=both(g,eq(g,flow,1),both(g,eq(g,g.get('Phase',d,cls(D)),2),g.op('Less_IntInt',g.get('CampaignLastClear'),val(g,'Stage'))))
  g.if_(cleared,lambda:g.call('CampaignRoundCleared'))
 g.if_(eq(g,mode,2),combat)
 def dissolve():
  display(g,3,g.pure(MATH,'FClamp',Value=div(g,elapsed(g),1.0),Min=0,Max=1))
  def complete():
   def supply():
    g.set('FlowState',1);g.call('OpenAlphaShop');pc_mode(g,4);visible(g,5);display(g,4);g.call('SaveSupplyCheckpoint')
   g.if_(eq(g,val(g,'Stage'),12),lambda:g.call('FinishCampaign'),supply)
  g.if_(ge(g,elapsed(g),1.25),complete)
 g.if_(eq(g,mode,3),dissolve)
 def supply():
  def holding():
   g.if_(g.op('LessEqual_DoubleDouble',g.get('CampaignFStarted'),0),lambda:g.set('CampaignFStarted',g.now()))
   g.set('CampaignFProgress',g.pure(MATH,'FClamp',Value=div(g,sub(g,g.now(),g.get('CampaignFStarted')),1.2),Min=0,Max=1))
   g.if_(ge(g,g.get('CampaignFProgress'),1),lambda:g.call('ConfirmCampaignDeparture'))
  g.if_(both(g,g.get('CampaignFDown'),g.get('CampaignFArmed')),holding)
  # The supply cannot return to the cleared field. Recover focus if legacy code closes it.
  g.if_(eq(g,flow,1),lambda:(g.call('OpenAlphaShop'),visible(g,5),display(g,4),g.call('SetCampaignReadyKey',Held=False)))
 g.if_(eq(g,mode,4),supply)
 # Compatibility recovery for an older transient cleared-field state.
 g.if_(eq(g,mode,11),lambda:(g.call('OpenAlphaShop'),pc_mode(g,4),visible(g,5),display(g,4)))
 g.set('AlphaReadyProgress',g.get('CampaignFProgress'))
g.if_(g.get('CampaignInitialized'),tick);g.build()
# Existing controller pulse runs every 0.1 game seconds. World delta is used on a real Tick for time accounting.
old=inspect_graph(C,'EventGraph');ticks=[n for n in old['nodes'] if n.get('function')=='ReceiveTick' or (n['node_class']=='K2Node_Event' and n['title']=='Event Tick')]
if not ticks:
 g=Graph(C);event=g.event('ReceiveTick');g.call('UpdateCampaignFrame',Delta=event.out('DeltaSeconds'));g.build(clear=False)
# Saving before the old close function changes FlowState preserves supply purchases.
if not any(n.get('function')=='SaveSupplyCheckpoint' for n in inspect_graph(C,'CloseAlphaShop')['nodes']):prefix(C,'CloseAlphaShop',lambda g:g.call('SaveSupplyCheckpoint'))
compile_save(C)

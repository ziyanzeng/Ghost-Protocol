from ui_v2_common import *
p=Page(MENU,'T_UI_GP_Start_Backdrop');p.group('V2_Start');p.group('V2_Pause');p.group('V2_Controls');p.group('V2_Confirm')
p.art('V2_Orbit','T_UI_GP_Start_OrbitHero',[(1050,100,580,580),(1010,100,400,400),(1650,100,580,580)],'#FFFFFF',1,'V2_Start')
for id in ['Start.ContextId','Start.ContextSub','Start.HeroTitle','Start.HeroTagline','Start.LinkStatus','Start.Footer.Dialogue']:
 p.text(id,parent='V2_Start')
for i,(name,id) in enumerate([('Continue','Start.Action.Continue.Label'),('New','Start.Action.NewFile.Label'),('Archive','Start.Action.Archive.Label'),('Exit','Start.Action.Exit.Label')]):
 p.button('V2_'+name,id,[(96,460+i*96+(12 if i else 0),480,62),(64,330+i*88+(18 if i else 0),480,60),(96,460+i*96+(12 if i else 0),480,62)],'V2_Start')
p.text('Start.Action.Continue.DisabledReason',[(122,526,460,30),(90,393,460,30),(122,526,460,30)],'V2_Start')
p.panel('V2_FilePanel',[(1284,690,540,235),(1012,550,520,230),(1944,690,540,235)],'V2_Start')
for id,rs in [('Start.FileModule.Header',[(1311,715,460,30),(1039,575,460,30),(1971,715,460,30)]),('Start.FileModule.RecordId',[(1311,758,460,34),(1039,618,460,34),(1971,758,460,34)]),('Start.FileModule.Note',[(1311,810,460,90),(1039,670,460,90),(1971,810,460,90)])]:p.text(id,rs,'V2_Start')
p.text('Start.Controls.Button.Label',[(1700,990,130,40),(1390,830,140,35),(2360,990,130,40)],'V2_Start',text='[C] CONTROLS')
# A separate pause layer keeps the real gameplay view visible.
p.panel('V2_PausePanel',[(96,300,520,480),(64,210,520,480),(96,300,520,480)],'V2_Pause',.98)
p.text('Pause.Title',[(126,330,460,48),(94,240,460,48),(126,330,460,48)],'V2_Pause')
p.text('Pause.FileId',[(126,390,460,34),(94,300,460,34),(126,390,460,34)],'V2_Pause')
for i,(n,id) in enumerate([('Resume','Pause.Action.Resume.Label'),('NewPause','Pause.Action.NewFile.Label'),('ArchivePause','Pause.Action.Archive.Label'),('ExitPause','Pause.Action.Exit.Label')]):p.button('V2_'+n,id,[(126,442+70*i,460,54),(94,352+70*i,460,54),(126,442+70*i,460,54)],'V2_Pause')
# Live input map, no E action. Give each row its original independent text ID.
p.panel('V2_ControlsPanel',[(1270,440,554,495),(980,350,556,495),(1930,440,554,495)],'V2_Controls',1)
p.text('Start.Controls.Title',[(1300,460,470,34),(1010,370,470,34),(1960,460,470,34)],'V2_Controls',text='CONTROLS  /  [C / ESC] CLOSE')
controls=[('MOVE / SPRINT','WASD / SHIFT'),('LOOK / AIM','MOUSE / RMB'),('FIRE / RELOAD','LMB / R'),('SELECT WEAPON','1 / 2'),('SWAP WEAPON','Q / WHEEL'),('FIRE MODE / JUMP','B / SPACE'),('NEXT ROUND (SUPPLY)','HOLD F'),('PAUSE / INITIAL LOGOUT','ESC / L')]
for i,(a,b) in enumerate(controls,1):
 p.text(f'Start.Controls.Row{i}.Action',[(1300,510+(i-1)*48,285,30),(1010,420+(i-1)*48,285,30),(1960,510+(i-1)*48,285,30)],'V2_Controls',text=a)
 p.text(f'Start.Controls.Row{i}.Key',[(1595,510+(i-1)*48,195,30),(1305,420+(i-1)*48,195,30),(2255,510+(i-1)*48,195,30)],'V2_Controls',text=b,align='right')
p.panel('V2_ConfirmPanel',[(560,370,800,330),(400,280,800,330),(890,370,800,330)],'V2_Confirm',1)
p.text('Start.Confirm.Title',[(600,405,720,48),(440,315,720,48),(930,405,720,48)],'V2_Confirm')
p.text('Start.Confirm.Body',[(600,475,720,96),(440,385,720,96),(930,475,720,96)],'V2_Confirm')
p.button('V2_Accept','Start.Confirm.Accept.Label',[(600,600,380,60),(440,510,380,60),(930,600,380,60)],'V2_Confirm');p.button('V2_Cancel','Start.Confirm.Cancel.Label',[(1000,600,320,60),(840,510,320,60),(1330,600,320,60)],'V2_Confirm')
p.build()
for n,t,val in [('V2Mode','int',0),('V2Selection','int',1),('V2Controls','bool','false'),('V2Confirm','bool','false')]:v(MENU,n,t,val)
for fn in ['RefreshV2Menu','RequestV2New','AcceptV2New','ActivateV2Menu']:signature(MENU,fn)
g=Graph(MENU,'RefreshV2Menu');g.call('LayoutV2');s=state(g);paused=eq(g,g.get('V2Mode'),2)
g.if_(paused,lambda:(visible(g,'V2_Start',False),visible(g,'V2_Pause'),g.do(WT,'SetRenderOpacity',self=g.get('V2_Backdrop'),InOpacity=.34)),lambda:(visible(g,'V2_Start'),visible(g,'V2_Pause',False),g.do(WT,'SetRenderOpacity',self=g.get('V2_Backdrop'),InOpacity=1)))
g.if_(g.get('V2Controls'),lambda:visible(g,'V2_Controls'),lambda:visible(g,'V2_Controls',False));
for n in [ident('Start.Controls.Button.Label'),'V2_Orbit','V2_FilePanelFill','V2_FilePanelFrame',ident('Start.FileModule.Header'),ident('Start.FileModule.RecordId'),ident('Start.FileModule.Note')]:g.if_(g.get('V2Controls'),lambda n=n:visible(g,n,False),lambda n=n:visible(g,n))
g.if_(g.get('V2Confirm'),lambda:(visible(g,'V2_Confirm'),visible(g,'V2_Start',False),visible(g,'V2_Pause',False),visible(g,'V2_Controls',False)),lambda:visible(g,'V2_Confirm',False))
can=g.get('HasCheckpoint',s,cls(G));g.do(WT,'SetIsEnabled',self=g.get('V2_Continue'),bInIsEnabled=can)
g.if_(can,lambda:tx(g,'Start.Action.Continue.DisabledReason',''),lambda:tx(g,'Start.Action.Continue.DisabledReason','No active file available.'))
label=cat(g,'TEST FILE ',num(g,g.get('ActiveRecordId',s,cls(G))))
g.if_(g.op('Greater_IntInt',g.get('ActiveRecordId',s,cls(G)),0),lambda:(tx(g,'Start.FileModule.Header',g.pure(MATH,'SelectString',A='ACTIVE LINK',B='ARCHIVED LINK',bPickA=can)),tx(g,'Start.FileModule.RecordId',label),tx(g,'Start.FileModule.Note',g.pure(MATH,'SelectString',A=cat(g,'Resume at round ',cat(g,num(g,g.get('CheckpointStage',s,cls(G))),' of 12. Equipment and weather retained.')),B='Read-only telemetry retained. Authorize a new test file.',bPickA=can))),lambda:(tx(g,'Start.FileModule.Header','NO TEST FILES ON RECORD'),tx(g,'Start.FileModule.RecordId',''),tx(g,'Start.FileModule.Note','Authorize a new test file to establish a simulation link.')))
tx(g,'Pause.FileId',cat(g,label,cat(g,' / ROUND ',num(g,g.get('Stage',s,cls(G))))));tx(g,'Start.Confirm.Body',cat(g,label,' will be archived as a read-only record. Its combat data is retained. A new test file starts at round 1.'));g.build()
g=Graph(MENU,'AcceptV2New');g.set('V2Confirm',False);sound(g,'Confirm');g.call('BeginNewCampaign',pc(g),cls(C));g.build()
g=Graph(MENU,'RequestV2New');g.if_(g.get('HasCheckpoint',state(g),cls(G)),lambda:(g.set('V2Confirm',True),g.call('RefreshV2Menu'),g.do(WT,'SetKeyboardFocus',self=g.get('V2_Cancel'))),lambda:g.call('AcceptV2New'));g.build()
g=Graph(MENU,'ActivateV2Menu')
g.if_(eq(g,g.get('V2Selection'),0),lambda:g.if_(eq(g,g.get('V2Mode'),2),lambda:g.call('ToggleAlphaPause',pc(g),cls(C)),lambda:g.call('ContinueCampaign',pc(g),cls(C))))
g.if_(eq(g,g.get('V2Selection'),1),lambda:g.call('RequestV2New'))
g.if_(eq(g,g.get('V2Selection'),2),lambda:g.call('OpenTestRecords',pc(g),cls(C)))
g.if_(eq(g,g.get('V2Selection'),3),lambda:g.do('/Script/Engine.KismetSystemLibrary','QuitGame',SpecificPlayer=pc(g),QuitPreference='Quit',bIgnorePlatformRestrictions=False));g.build()
# Keep the teammate SetMode API but replace its visible layout completely.
g=Graph(MENU,'SetMode');g.set('V2Mode',g.inp('NewMode'));g.set('V2Selection',g.pure(MATH,'SelectInt',A=0,B=1,bPickA=either(g,eq(g,g.inp('NewMode'),2),g.get('HasCheckpoint',state(g),cls(G)))));g.set('V2Controls',False);g.set('V2Confirm',False);g.call('RefreshV2Menu');g.do(USER,'SetFocus');g.build()
run('override',MENU,name='OnPreviewKeyDown');g=Graph(MENU,'OnPreviewKeyDown');v(MENU,'V2Reply','struct','','/Script/UMG.EventReply');g.set('V2Reply',g.pure(UI,'Unhandled'))
def handled():g.set('V2Reply',g.pure(UI,'Handled'))
for k,delta in [('Down',1),('Up',-1)]:
 def nav(delta=delta):
  handled();g.set('V2Selection',g.op('Percent_IntInt',g.op('Add_IntInt',g.get('V2Selection'),4+delta),4));sound(g)
  for i,(normal,pause) in enumerate([('Continue','Resume'),('New','NewPause'),('Archive','ArchivePause'),('Exit','ExitPause')]):
   g.if_(eq(g,g.get('V2Selection'),i),lambda normal=normal,pause=pause:g.if_(eq(g,g.get('V2Mode'),2),lambda:g.do(WT,'SetKeyboardFocus',self=g.get('V2_'+pause)),lambda:g.do(WT,'SetKeyboardFocus',self=g.get('V2_'+normal))))
 g.if_(both(g,key(g,k),no(g,g.get('V2Confirm'))),nav)
g.if_(both(g,key(g,'Enter'),no(g,g.get('V2Confirm'))),lambda:(handled(),g.call('ActivateV2Menu')))
g.if_(key(g,'C'),lambda:(handled(),g.set('V2Controls',no(g,g.get('V2Controls'))),g.call('RefreshV2Menu')))
def esc():
 handled();g.if_(either(g,g.get('V2Controls'),g.get('V2Confirm')),lambda:(g.set('V2Controls',False),g.set('V2Confirm',False),g.call('RefreshV2Menu')),lambda:g.if_(eq(g,g.get('V2Mode'),2),lambda:g.call('ToggleAlphaPause',pc(g),cls(C))))
g.if_(key(g,'Escape'),esc);g.ret(ReturnValue=g.get('V2Reply'));g.build()
g=Graph(MENU);g.event('Construct',USER);g.call('RefreshV2Menu');g.event('Tick',USER);g.call('LayoutV2')
for i,names in enumerate([['Continue','Resume'],['New','NewPause'],['Archive','ArchivePause'],['Exit','ExitPause']]):
 for name in names:on(g,'V2_'+name);g.set('V2Selection',i);g.call('ActivateV2Menu')
on(g,'V2_Accept');g.call('AcceptV2New');on(g,'V2_Cancel');g.set('V2Confirm',False);g.call('RefreshV2Menu');g.build();compile_save(MENU)
print('CAMPAIGN_MENU_V2_DONE')

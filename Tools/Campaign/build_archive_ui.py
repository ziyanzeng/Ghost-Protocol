from common import *
from shop_common import body,label,box,button,on_click
from campaign_copy import REVEAL,NEW_TEST
A='/Game/Alpha/Campaign/WBP_TestRecords';MENU='/Game/GroupD/UI/WBP_GameMenu'
run('create',A,parent=USER)
v(A,'State','object','None',cls(G));v(A,'RecordIndex','int',0);v(A,'Victory');v(C,'ArchiveWidget','object','None',cls(A))
widgets=[dict(name='Backdrop',**{'class':'/Script/UMG.Border'},props={'BrushColor':'(R=.002,G=.008,B=.018,A=1)'},slot_props={'LayoutData':'(Offsets=(Left=0,Top=0,Right=0,Bottom=0),Anchors=(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1)))'})]+body(1600,900,True)
widgets += [box('LeftPanel',65,140,690,620,'(R=.012,G=.04,B=.065,A=.75)'),box('RightPanel',780,140,755,620,'(R=.009,G=.025,B=.04,A=.9)'),label('Kicker',85,55,1420,25,'// GHOST PROTOCOL : LINK RECORDS',14),label('Heading',85,88,1400,45,'BATTLE TEST ARCHIVE',30),label('Narrative',95,170,620,310,'',18),label('Checkpoint',95,510,620,100,'',17),label('ArchiveCounter',810,160,670,32,'',15),label('RecordBody',810,205,680,530,'',15),label('Footer',85,840,1430,28,'Mission Control: Link records synchronized. Awaiting your authorization.',14)]
for name,x,y,w,h,text in [('Continue',95,630,620,48,'CONTINUE CURRENT TEST'),('NewTest',95,690,620,48,NEW_TEST),('Previous',810,770,200,45,'OLDER RECORD'),('Next',1030,770,200,45,'NEWER RECORD'),('Back',1330,770,170,45,'RETURN')]:widgets+=button(name,x,y,w,h,text)
for w in widgets:
 if w.get('class')==TB:
  sz=w.get('font',17);font=f'(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size={sz},LetterSpacing=0)';w['props']['Font']=font;w['props']['ShadowOffset']='(X=0,Y=0)';w['props']['AutoWrapText']='False' if w['name'].endswith('Text') else 'True'
  if w['name'].endswith('Text'):w['props']['Justification']='Center';v(A,'Font'+w['name'],'struct',font,'/Script/SlateCore.SlateFontInfo')
run('widget',A,widgets=widgets)
for fn in ['RefreshRecords','InitializeRecords']:signature(A,fn)
def tx(g,n,x):g.do(TB,'SetText',self=g.get(n),InText=g.pure(TXT,'Conv_StringToText',InString=x))
def pc(g):return g.cast(g.pure(WT,'GetOwningPlayer'),cls(C))
g=Graph(A,'InitializeRecords');g.set('State',g.cast(g.pure(GAME,'GetGameInstance'),cls(G)));g.set('RecordIndex',g.op('Subtract_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=g.get('RecordDetails',g.get('State'),cls(G))),1));g.set('Victory',g.get('Completed',g.get('State'),cls(G)))
for w in widgets:
 if w.get('class')==TB:g.do(TB,'SetFont',self=g.get(w['name']),InFontInfo=g.get('Font'+w['name']))
g.call('RefreshRecords');g.build()
g=Graph(A,'RefreshRecords');s=g.get('State');arr=g.get('RecordDetails',s,cls(G));count=g.pure(ARRAY,'Array_Length',TargetArray=arr)
g.set('RecordIndex',g.pure(MATH,'Clamp',Value=g.get('RecordIndex'),Min=0,Max=g.pure(MATH,'Max',A=0,B=g.op('Subtract_IntInt',count,1))))
g.if_(g.op('Greater_IntInt',count,0),lambda:tx(g,'RecordBody',at(g,arr,g.get('RecordIndex'))),lambda:tx(g,'RecordBody','No archived tests.\nYour current link has not produced a final record.'))
tx(g,'ArchiveCounter',cat(g,cat(g,'ARCHIVE  /  ',num(g,g.op('Add_IntInt',g.get('RecordIndex'),1))),cat(g,' OF ',num(g,count))))
g.if_(g.get('Victory'),lambda:(tx(g,'Heading','EVALUATION COMPLETE  /  RESTRICTED RECORD RELEASED'),tx(g,'Narrative',REVEAL)),lambda:(tx(g,'Heading','BATTLE TEST ARCHIVE'),tx(g,'Narrative','Mission Control: Your link history is available.\n\nContinue the current checkpoint or authorize a new battle test.\nArchived test records remain available after a new test begins.')))
g.if_(g.get('HasCheckpoint',s,cls(G)),lambda:tx(g,'Checkpoint',cat(g,'CURRENT CHECKPOINT  /  ROUND ',cat(g,num(g,g.get('CheckpointStage',s,cls(G))),' OF 12\nEquipment, allocation and combat profile retained.'))),lambda:tx(g,'Checkpoint','No active checkpoint.\nAuthorize a new battle test to establish a link.'))
g.if_(both(g,g.get('Archived',s,cls(G)),both(g,no(g,g.get('Completed',s,cls(G))),g.op('Greater_IntInt',g.get('Deaths',s,cls(G)),0))),lambda:(tx(g,'Heading','COMBAT LINK LOST  /  CURRENT FILE TERMINATED'),tx(g,'Narrative','Mission Control: Soldier? Respond.\n\n[NO RESPONSE]\nCombat link lost.\n\nThis test file is terminated and cannot be resumed.\nYour combat telemetry has been archived.'),tx(g,'Checkpoint','CURRENT FILE: TERMINATED\nNo restore point available. Authorize a new test.')))
g.do(WT,'SetIsEnabled',self=g.get('Continue'),bInIsEnabled=g.get('HasCheckpoint',s,cls(G)));g.build()
g=Graph(A);g.event('Construct',USER);g.call('InitializeRecords')
for name,fn in [('Continue','ContinueCampaign'),('NewTest','BeginNewCampaign'),('Back','CloseTestRecords')]:
 on_click(g,name);p=pc(g)
 if name!='Back':g.call('CloseTestRecords',p,cls(C))
 g.call(fn,p,cls(C))
for name,op in [('Previous','Subtract_IntInt'),('Next','Add_IntInt')]:on_click(g,name);g.set('RecordIndex',g.op(op,g.get('RecordIndex'),1));g.call('RefreshRecords')
g.build();compile_save(A)
g=Graph(C,'OpenTestRecords');g.if_(no(g,g.valid(g.get('ArchiveWidget'))),lambda:g.set('ArchiveWidget',g.cast(g.do(UI,'Create',WidgetType=cls(A),OwningPlayer=g.self),cls(A))))
g.do(USER,'AddToViewport',self=g.get('ArchiveWidget'),ZOrder=300);g.call('InitializeRecords',g.get('ArchiveWidget'),cls(A));g.set('CampaignArchiveOpen',True);g.do(UI,'SetInputMode_UIOnlyEx',PlayerController=g.self,InWidgetToFocus=g.get('ArchiveWidget'),InMouseLockMode='DoNotLock',bFlushInput=True);g.set('bShowMouseCursor',True,owner=CTRL);g.build()
g=Graph(C,'CloseTestRecords');g.if_(g.valid(g.get('ArchiveWidget')),lambda:g.do(WT,'RemoveFromParent',self=g.get('ArchiveWidget')));g.set('CampaignArchiveOpen',False)
g.if_(eq(g,g.get('FlowState'),6),lambda:(g.set('FlowState',0),g.set('CampaignMode',0),g.do(WT,'SetVisibility',self=g.get('CampaignScreen'),InVisibility='Collapsed')))
g.do(UI,'SetInputMode_GameAndUIEx',PlayerController=g.self,InMouseLockMode='DoNotLock',bHideCursorDuringCapture=False,bFlushInput=True);g.set('bShowMouseCursor',True,owner=CTRL);g.build();compile_save(C)
# Add one archive/continue entry to the retained teammate menu.
run('widget',MENU,widgets=[dict(name='RecordsBox',**{'class':'/Script/UMG.SizeBox'},parent='Column',props={'WidthOverride':'380','HeightOverride':'54','bOverride_WidthOverride':'True','bOverride_HeightOverride':'True'}),dict(name='RecordsButton',**{'class':'/Script/UMG.Button'},parent='RecordsBox',props={'BackgroundColor':'(R=.02,G=.12,B=.2,A=.6)'}),dict(name='RecordsLabel',**{'class':TB},parent='RecordsButton',text='CONTINUE / TEST RECORDS',font=14,props={'Font':'(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size=14)'})])
signature(MENU,'StyleCampaignMenu');g=Graph(MENU,'StyleCampaignMenu')
for name in ['Title','PrimaryLabel','SecondaryLabel','QuitLabel','RecordsLabel']:
 size=34 if name=='Title' else 14
 font=f'(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size={size},LetterSpacing=0)'
 v(MENU,'Font'+name,'struct',font,'/Script/SlateCore.SlateFontInfo');g.do(TB,'SetFont',self=g.get(name),InFontInfo=g.get('Font'+name))
g.build();hook(MENU,'SetMode','StyleCampaignMenu')
old=inspect_graph(MENU,'EventGraph')
if not any(n.get('function')=='OpenTestRecords' for n in old['nodes']):
 g=Graph(MENU);on_click(g,'RecordsButton');g.call('OpenTestRecords',pc(g),cls(C));g.build(clear=False)
compile_save(MENU)

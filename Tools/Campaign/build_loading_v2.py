from ui_v2_common import *
for prefix_ in ['Init','Transfer']:
 for suffix,copy in [('Round','ROUND'),('LocalRound','LOCAL ROUND'),('Weather','WEATHER'),('File','TEST FILE')]:
  key_=prefix_+'.Dest.'+suffix+'Label';TYPE[key_]={**TYPE[prefix_+'.Dest.Label'],'id':key_,'source_key':key_};COPY[key_]=copy
p=Page(SCREEN,'T_UI_GP_Loading_Backdrop')
p.art('V2_LoadOrbit','T_UI_GP_Loading_OrbitOverlay',[(1430,50,330,260),(1190,38,300,230),(2100,50,330,260)],'#FFFFFF',.65)
for group in ['Init','Transfer','Denial']:p.group('V2_'+group)
for prefix_,group in [('Init','Init'),('Transfer','Transfer')]:
 parent='V2_'+group
 header=prefix_+'.Header.Context';title=prefix_+('.Status.Title' if prefix_=='Init' else '.Title')
 p.text(header,[(96,65,1050,40),(64,48,1050,40),(96,65,1600,40)],parent)
 p.text(title,[(96,210,1160,75),(64,165,1100,65),(96,210,1600,75)],parent)
 p.panel('V2_'+group+'Terminal',[(96,340,1090,360),(64,295,920,340),(96,340,1540,360)],parent,.75)
 for j,n in enumerate(['Done1','Done2','Done3','Active']):p.text(prefix_+'.Command.'+n,[(126,375+j*68,1020,48),(94,325+j*64,850,45),(126,375+j*68,1470,48)],parent)
 p.grid('V2_'+group+'Phase',[(prefix_+'.Phase.Label',prefix_+'.Phase.Value')],[(96,740,1090,50),(64,680,920,50),(96,740,1540,50)],parent,(.5,.5))
 p.panel('V2_'+group+'Destination',[(1300,340,524,420),(1020,295,516,440),(1960,340,524,420)],parent,.9)
 p.text(prefix_+'.Dest.Label',[(1330,370,460,40),(1050,325,450,40),(1990,370,460,40)],parent)
 p.text(prefix_+'.Dest.Env',[(1330,420,460,60),(1050,375,450,60),(1990,420,460,60)],parent)
 p.grid('V2_'+group+'DestinationGrid',[(prefix_+'.Dest.RoundLabel',prefix_+'.Dest.Round'),(prefix_+'.Dest.LocalRoundLabel',prefix_+'.Dest.LocalRound'),(prefix_+'.Dest.WeatherLabel',prefix_+'.Dest.WeatherValue'),(prefix_+'.Dest.FileLabel',prefix_+'.Dest.FileId')],[(1330,490,460,224),(1050,445,450,240),(1990,490,460,224)],parent,(.4,.6))
 p.text(prefix_+'.Footer.Dialogue',[(136,996,1550,55),(104,828,1390,55),(136,996,2100,55)],parent)
p.panel('V2_DenialPanel',[(470,270,980,490),(310,200,980,490),(800,270,980,490)],'V2_Denial',1)
p.art('V2_SignalBreak','T_UI_GP_Logout_SignalBreak',[(535,405,150,150),(375,335,150,150),(865,405,150,150)],'#74D9FF',.75,'V2_Denial')
p.text('Logout.Denial.Title',[(510,305,900,65),(350,235,900,65),(840,305,900,65)],'V2_Denial',align='center')
for j in range(4):p.text('Logout.Denial.Line'+str(j+1),[(730,400+j*64,650,46),(570,330+j*64,650,46),(1060,400+j*64,650,46)],'V2_Denial')
p.text('Logout.Footer.Dialogue',[(136,996,1550,55),(104,828,1390,55),(136,996,2100,55)],'V2_Denial')
p.build();signature(SCREEN,'RefreshLoadingV2');v(SCREEN,'V2DisplayMode','int',0);v(SCREEN,'V2CommandStep','int',0)
g=Graph(SCREEN,'InitializeScreen');g.do(IMG,'SetBrushFromMaterial',self=g.get('Tiles'),Material='/Game/Alpha/Campaign/M_CenterTileDissolve');g.set('TileMaterial',g.do(IMG,'GetDynamicMaterial',self=g.get('Tiles')));g.call('LayoutV2');g.build()
g=Graph(SCREEN,'DisplayScreen');g.set('V2DisplayMode',g.inp('Mode'));g.call('LayoutV2');controller=pc(g);s=state(g)
mid=g.get('TileMaterial');g.do('/Script/Engine.MaterialInstanceDynamic','SetScalarParameterValue',self=mid,ParameterName='Progress',Value=g.inp('TileProgress'))
xy=g.pure(MATH,'BreakVector2D',InVec=g.pure('/Script/UMG.WidgetLayoutLibrary','GetViewportSize'));g.do('/Script/Engine.MaterialInstanceDynamic','SetScalarParameterValue',self=mid,ParameterName='Aspect',Value=div(g,xy.out('X'),g.pure(MATH,'FMax',A=1,B=xy.out('Y'))))
visible(g,'V2_Init',False);visible(g,'V2_Transfer',False);visible(g,'V2_Denial',False)
loading=either(g,eq(g,g.inp('Mode'),1),eq(g,g.inp('Mode'),5));g.if_(loading,lambda:(visible(g,'V2_Fit'),visible(g,'V2_Backdrop')),lambda:(visible(g,'V2_Fit',False),visible(g,'V2_Backdrop',False)))
g.if_(either(g,eq(g,g.inp('Mode'),3),eq(g,g.inp('Mode'),8)),lambda:visible(g,'Tiles'),lambda:visible(g,'Tiles',False))
def load():
 g.if_(eq(g,g.get('V2Layout'),2),lambda:image(g,'V2_Backdrop',ART['T_UI_GP_Loading_Backdrop_Ultrawide']),lambda:image(g,'V2_Backdrop',ART['T_UI_GP_Loading_Backdrop']))
 initial=g.get('NeedLogout',s,cls(G));denied=g.pure(STR,'Contains',SearchIn=g.get('CampaignCommands',controller,cls(C)),Substring='Log out failed',bUseCase=False,bSearchFromEnd=False)
 g.if_(denied,lambda:visible(g,'V2_LoadOrbit',False),lambda:visible(g,'V2_LoadOrbit'))
 g.if_(denied,lambda:visible(g,'V2_Denial'),lambda:g.if_(initial,lambda:visible(g,'V2_Init'),lambda:visible(g,'V2_Transfer')))
 elapsed=g.get('CampaignElapsed',controller,cls(C));step=g.pure(MATH,'Clamp',Value=g.pure(MATH,'FTrunc',A=div(g,elapsed,.65)),Min=0,Max=5);g.set('V2CommandStep',step)
 for prefix_,steps in [('Init',6),('Transfer',5)]:
  for i in range(6):
   def command(i=i,prefix_=prefix_,steps=steps):
    tx(g,prefix_+'.Command.Active',st(g,prefix_+'.Command.Step'+str(min(i+1,steps))),True)
    for j,n in enumerate(['Done1','Done2','Done3']):
     index=i-3+j
     tx(g,prefix_+'.Command.'+n,st(g,prefix_+'.Command.Step'+str(min(index+1,steps))) if index>=0 else g.pure(TXT,'Conv_StringToText',InString=''),True)
   g.if_(eq(g,step,i),command)
  tx(g,prefix_+'.Dest.Env',g.get('CampaignMapTitle',controller,cls(C)));tx(g,prefix_+'.Dest.Round',cat(g,num(g,g.get('Stage',s,cls(G))),' OF 12'));tx(g,prefix_+'.Dest.LocalRound',cat(g,num(g,g.op('Add_IntInt',g.op('Percent_IntInt',g.op('Subtract_IntInt',g.get('Stage',s,cls(G)),1),2),1)),' OF 2'));tx(g,prefix_+'.Dest.WeatherValue',g.get('CampaignWeatherLabel',controller,cls(C)));tx(g,prefix_+'.Dest.FileId',num(g,g.get('ActiveRecordId',s,cls(G))))
  tx(g,prefix_+'.Phase.Value',cat(g,'LINK ',cat(g,num(g,g.pure(MATH,'Round',A=mul(g,g.inp('LoadingProgress'),100))),'%')))
 tx(g,'Transfer.Title',g.pure(MATH,'SelectString',A='BATTLE PARAMETERS LOADING',B='ENVIRONMENT TRANSFER',bPickA=eq(g,g.op('Percent_IntInt',g.get('Stage',s,cls(G)),2),0)))
g.if_(loading,load)
g.if_(eq(g,g.inp('Mode'),4),lambda:(visible(g,'V2_Backdrop'),image(g,'V2_Backdrop',ART['T_UI_GP_Transition_SupplyBackdrop'])))
g.build()
g=Graph(SCREEN);g.event('Construct',USER);g.call('InitializeScreen');g.event('Tick',USER);g.call('LayoutV2');g.build()
bp=u.load_asset(SCREEN);tree=u.find_object(bp,'WidgetTree');u.find_object(tree,'Tiles').slot.set_z_order(20)
compile_save(SCREEN);print('CAMPAIGN_LOADING_V2_DONE')

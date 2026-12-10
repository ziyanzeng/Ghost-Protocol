"""One blue HUD language; source widgets still own economy and flow data."""
from combat_ring import *
D='/Game/GroupB/Waves/BP_WaveDirector'
SHOP='/Game/GroupC/UI/WBP_ShopMenu';ROW='/Game/GroupC/UI/WBP_ShopItemRow'
TB='/Script/UMG.TextBlock';WT='/Script/UMG.Widget';TXT='/Script/Engine.KismetTextLibrary'
FONT=HUD_FONT
def cat(g,a,b):return g.pure(STR,'Concat_StrStr',A=a,B=b)
def widget_string(g,name,owner,typ=OLD):return g.pure(TXT,'Conv_TextToString',InText=g.pure(TB,'GetText',self=g.get(name,owner,cls(typ))))
def center(g,s,y,size=1,c=TEXT):
 measured=g.pure(BASE,'GetTextSize',Text=s,Font=FONT,Scale=text_scale(g,size))
 text(g,s,mul(g,sub(g,g.get('ViewWidth'),measured.out('OutWidth')),.5),y,size,c)
def build_mission_control(H):
 for n,t,v in [('MissionLine','string',''),('MissionDetail','string',''),('MissionStage','string',''),('MissionEnemies','string',''),('MissionTokens','string',''),('MissionVisible','bool','false'),('MissionFlow','int',0),('NextShopTint','float',0)]:
  run('var',H,name=n,type=t,default=str(v),category='Awareness HUD | Mission Control')
 for fn in ['RefreshMissionControl','DrawMissionControl','StyleSupplyTerminal']:signature(H,fn)
 # Extend suppression to every obsolete overlay. Keep the crosshair; its tint
 # is refreshed in DrawMissionControl because source UMG can restyle itself.
 g=Graph(H,'SyncLegacyCombatPanels');owner=g.get('AlphaHUD',g.get('RadarController'),cls(C))
 def sync():
  changed=g.op('BooleanOR',g.op('NotEqual_ObjectObject',owner,g.get('LegacyReadoutHUD')),g.op('NotEqual_BoolBool',g.get('RingEnabled'),g.get('LegacyPanelsSuppressed')))
  def apply():
   opacity=g.pure(MATH,'SelectFloat',A=0,B=1,bPickA=g.get('RingEnabled'))
   for w in run('inspect',OLD)['widgets']:
    if w['name'] not in ['RootCanvas','AlphaCrosshair']:g.do(WT,'SetRenderOpacity',self=g.get(w['name'],owner,cls(OLD)),InOpacity=opacity)
   g.set('LegacyReadoutHUD',owner);g.set('LegacyPanelsSuppressed',g.get('RingEnabled'))
  apply()
 g.if_(g.valid(owner),sync);g.build()

 g=Graph(H,'RefreshMissionControl');pc=g.get('RadarController');old=g.get('LegacyReadoutHUD');d=g.get('AlphaDirector',pc,cls(C));flow=g.get('FlowState',pc,cls(C))
 g.set('MissionFlow',flow);g.set('MissionLine','Hostile contacts confirmed. Clear the sector, soldier.')
 g.set('MissionDetail','[RMB] Aim   [R] Reload   [1 / 2] Select   [Q / Wheel] Switch   [B] Fire mode   [Esc] Pause')
 def status():
  for dst,src in [('MissionStage','WaveText'),('MissionEnemies','EnemiesText'),('MissionTokens','TokensText')]:g.set(dst,widget_string(g,src,old))
 g.if_(g.valid(old),status)
 def combat():
  def ammo():
   g.if_(g.op('LessEqual_DoubleDouble',g.get('MagazineFraction'),.25),lambda:g.set('MissionLine','Magazine running low. Reload when you have cover.'))
   g.if_(eq(g,g.get('DisplayedReserve'),0),lambda:g.set('MissionLine','Reserve ammunition depleted. Recover supplies from downed hostiles.'))
   g.if_(AND(g,eq(g,g.get('DisplayedReserve'),0),eq(g,g.get('DisplayedMagazine'),0)),lambda:g.set('MissionLine','Weapon dry. Transition to your other weapon.'))
   g.if_(g.get('ReadoutReloading'),lambda:g.set('MissionLine','Reloading. Keep clear of hostile fire.'))
  g.if_(g.get('ReadoutHasWeapon'),ammo)
  g.if_(g.op('LessEqual_DoubleDouble',g.get('HealthFraction'),.25),lambda:g.set('MissionLine','Your vitals are critical. Break contact and find cover.'))
  def phase():
   g.if_(eq(g,g.get('Phase',d,cls(D)),4),lambda:g.set('MissionLine','More contacts inbound. Hold your position.'))
   def clear():
    g.set('MissionLine','Sector secured. Supply link is open. Refit and report ready.')
    g.set('MissionDetail','Supply link opens automatically   [Hold F] Load next round')
   g.if_(eq(g,g.get('Phase',d,cls(D)),2),clear)
  g.if_(g.valid(d),phase)
 g.if_(eq(g,flow,1),combat)
 def menu():
  g.set('MissionLine','Soldier, do you read? Link established. Awaiting your ready signal.')
  g.set('MissionDetail','[Enter] Confirm ready')
 g.if_(eq(g,flow,0),menu)
 g.if_(eq(g,flow,2),lambda:(g.set('MissionLine','Holding the link. Standing by for your signal.'),g.set('MissionDetail','[Esc] Resume')))
 def shop():
  g.set('MissionLine','Supply link established. Refit before you re-enter the sector.')
  g.set('MissionDetail','[Hold F] Load next round')
  s=g.get('AlphaShop',pc,cls(C))
  def feedback():
   msg=widget_string(g,'FeedbackText',s,SHOP)
   g.if_(g.pure(STR,'NotEqual_StrStr',A=msg,B=''),lambda:g.set('MissionDetail',msg))
  g.if_(g.valid(s),feedback)
 g.if_(eq(g,flow,3),shop)
 def dead():
  g.set('MissionLine','Soldier? Respond. Signal lost. Attempting to re-establish contact.')
  s=g.pure(STR,'BuildString_Int',AppendTo='',Prefix='[Enter] Re-establish link  |  Sector ',InInt=g.get('DeathStage',pc,cls(C)),Suffix='')
  s=g.pure(STR,'BuildString_Int',AppendTo=s,Prefix='  |  Confirmed kills ',InInt=g.get('DeathKills',pc,cls(C)),Suffix='')
  s=g.pure(STR,'BuildString_Int',AppendTo=s,Prefix='  |  Tokens ',InInt=g.get('DeathBalance',pc,cls(C)),Suffix='')
  g.set('MissionDetail',s)
 g.if_(eq(g,flow,4),dead)
 g.set('MissionLine',cat(g,'Mission Control: ',g.get('MissionLine')));g.set('MissionDetail',cat(g,'INTERFACE  /  ',g.get('MissionDetail')))
 g.build()

 g=Graph(H,'StyleSupplyTerminal');pc=g.get('RadarController');s=g.get('AlphaShop',pc,cls(C))
 def tint(widget):
  g.do(TB,'SetColorAndOpacity',self=widget,InColorAndOpacity='(SpecifiedColor=(R=0.62,G=0.84,B=1,A=1),ColorUseRule=UseColor_Specified)')
  g.do(TB,'SetShadowColorAndOpacity',self=widget,InShadowColorAndOpacity=color(.05,.3,1,.5))
  g.do(TB,'SetShadowOffset',self=widget,InShadowOffset='(X=0,Y=1)')
 def style():
  for name in ['Title','BalanceText','CloseText','NextStageText']:tint(g.get(name,s,cls(SHOP)))
  for name in ['FeedbackText','HintText']:g.do(WT,'SetRenderOpacity',self=g.get(name,s,cls(SHOP)),InOpacity=0)
  children=g.pure('/Script/UMG.PanelWidget','GetAllChildren',self=g.get('ItemList',s,cls(SHOP)))
  def row(a,i):
   r=g.cast(a,cls(ROW))
   for name in ['NameText','DescText','CostText','BuyText']:tint(g.get(name,r,cls(ROW)))
  g.each(children,row)
  g.set('NextShopTint',add(g,g.now(),.3))
 g.if_(AND(g,g.valid(s),g.op('GreaterEqual_DoubleDouble',g.now(),g.get('NextShopTint'))),style);g.build()

 g=Graph(H,'DrawMissionControl');g.set('MissionVisible',AND(g,g.get('RingEnabled'),g.op('NotEqual_IntInt',g.get('FlowState',g.get('RadarController'),cls(C)),3)))
 def draw():
  g.call('RefreshMissionControl');pc=g.get('RadarController');flow=g.get('MissionFlow')
  cx=mul(g,g.get('ViewWidth'),.5);cy=mul(g,g.get('ViewHeight'),.5);r=g.get('RingRadius')
  # A quiet top rail follows the circle. Everything below is actual source data.
  def combat_status():
   y=sub(g,sub(g,cy,r),scale(g,74))
   center(g,g.get('MissionStage'),y,.86)
   info=cat(g,cat(g,g.get('MissionEnemies'),'   /   '),g.get('MissionTokens'))
   center(g,info,add(g,y,scale(g,38)),.78,DIM)
   old=g.get('LegacyReadoutHUD')
   def popup():
    alpha=g.get('PopupAlpha',old,cls(OLD))
    g.if_(g.op('Greater_DoubleDouble',alpha,.01),lambda:center(g,widget_string(g,'TokensPopup',old),add(g,cy,add(g,r,scale(g,43))),.75,DIM))
   g.if_(g.valid(old),popup)
   progress=g.get('AlphaReadyProgress',pc,cls(C))
   def ready():
    g.set('ArcDrawSlot',6);g.call('DrawGlowArc',StartDegrees=205,EndDegrees=155,Radius=add(g,r,scale(g,10)),Fraction=progress,Tint=color(.42,.8,1,.85),Width=3)
   g.if_(g.op('Greater_DoubleDouble',progress,0),ready)
  g.if_(eq(g,flow,1),combat_status)
  def inactive():
   g.set('ArcDrawSlot',0);g.call('DrawGlowArc',StartDegrees=0,EndDegrees=360,Radius=r,Fraction=1,Tint=color(.12,.42,1,.12),Width=.8)
   label=select(g,eq(g,flow,0),'GHOST PROTOCOL',select(g,eq(g,flow,2),'LINK PAUSED','SIGNAL LOST'))
   center(g,label,sub(g,cy,add(g,r,scale(g,30))),1.5,TEXT)
  g.if_(g.op('BooleanOR',eq(g,flow,0),g.op('BooleanOR',eq(g,flow,2),eq(g,flow,4))),inactive)
  g.if_(eq(g,flow,3),lambda:g.call('StyleSupplyTerminal'))
  # Bottom safe area: no center-screen gameplay prompts, even at 1280 x 720.
  y=sub(g,g.get('ViewHeight'),scale(g,96));half=scale(g,480)
  line(g,sub(g,cx,half),sub(g,y,scale(g,10)),add(g,cx,half),sub(g,y,scale(g,10)),color(.1,.45,1,.1),5)
  line(g,sub(g,cx,half),sub(g,y,scale(g,10)),add(g,cx,half),sub(g,y,scale(g,10)),color(.28,.65,1,.48),.7)
  center(g,g.get('MissionLine'),y,.92,TEXT)
  center(g,g.get('MissionDetail'),add(g,y,scale(g,38)),.72,DIM)
  def controls():center(g,'INTERFACE  /  [WASD] Move  [Shift] Sprint  [Alt] Dash  [Space] Jump  [LMB] Fire  [RMB] Aim  [R] Reload  [Q] Switch',sub(g,y,scale(g,42)),.69,DIM)
  g.if_(eq(g,flow,0),controls)
  old=g.get('LegacyReadoutHUD')
  def crosshair():
   g.do(TB,'SetColorAndOpacity',self=g.get('AlphaCrosshair',old,cls(OLD)),InColorAndOpacity='(SpecifiedColor=(R=0.60,G=0.85,B=1,A=0.75),ColorUseRule=UseColor_Specified)')
   g.do(TB,'SetShadowColorAndOpacity',self=g.get('AlphaCrosshair',old,cls(OLD)),InShadowColorAndOpacity=color(.1,.45,1,.4))
  g.if_(g.valid(old),crosshair)
 g.if_(g.get('MissionVisible'),draw);g.build()

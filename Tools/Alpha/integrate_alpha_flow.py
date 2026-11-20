"""Coordinate the formal run through the source player, HUD, shop and director.

Source graphs and designer widgets remain. Alpha-specific entry guards select
new named functions; runtime remains entirely editable Blueprint logic.
"""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,param,signature,ACT,CHAR,PAWN,GAME,SYS,MATH,ARRAY,STR
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
PC='/Game/Variant_Shooter/Blueprints/BP_ShooterPlayerController';C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController'
GM='/Game/Variant_Shooter/Blueprints/BP_ShooterGameMode';AGM='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode'
D='/Game/GroupB/Waves/BP_WaveDirector';AD='/Game/GroupB/Waves/BP_AlphaWaveDirector'
H='/Game/GroupC/UI/WBP_GameplayHUD';S='/Game/GroupC/UI/WBP_ShopMenu';WALLET='/Game/GroupC/Core/BP_PlayerState'
CTRL='/Script/Engine.Controller';PLAYERCTRL='/Script/Engine.PlayerController';WIDGET='/Script/UMG.Widget';USER='/Script/UMG.UserWidget'
UI='/Script/UMG.WidgetBlueprintLibrary';TEXT='/Script/UMG.TextBlock';MAP='/Script/Engine.BlueprintMapLibrary';SLOT='/Script/UMG.CanvasPanelSlot'
TEXTLIB='/Script/Engine.KismetTextLibrary';LAYOUT='/Script/UMG.WidgetLayoutLibrary'
PICKUP='/Game/_Project/Props/Pickups/BP_WeaponPickupMaster'

# This is a one-time migration, not a generator to run after manual editing.
# A checked-in Alpha controller is the editable source of truth.
if unreal.EditorAssetLibrary.does_asset_exist(C):
 raise RuntimeError('Alpha flow already exists. Edit its Blueprint functions directly; do not overwrite teammate changes by rerunning this migration.')

def inspect(bp):return run('inspect',bp)
def var(bp,name,typ='bool',value='false',subtype='',container=''):
 run('var',bp,name=name,type=typ,default=str(value),subtype=subtype,container=container,category='Alpha | Run Flow')
def declare(bp,fn,inputs=(),outputs=()):
 if fn not in [g['name'] for g in inspect(bp)['graphs']]:signature(bp,fn,inputs,outputs)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def both(g,a,b):return g.op('BooleanAND',a,b)
def either(g,a,b):return g.op('BooleanOR',a,b)
def neg(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def cat(g,a,b):return g.pure(STR,'Concat_StrStr',A=a,B=b)
def number(g,value,prefix='',suffix='',append=''):
 return g.pure(STR,'BuildString_Int',AppendTo=append,Prefix=prefix,InInt=value,Suffix=suffix)
def text(g,name,value,target=None):
 g.do(TEXT,'SetText',self=g.get(name,target,cls(H) if target else ''),InText=g.pure(TEXTLIB,'Conv_StringToText',InString=value) if isinstance(value,Pin) else value)
def visible(g,name,show):
 g.do(WIDGET,'SetVisibility',self=g.get(name),InVisibility='SelfHitTestInvisible' if show else 'Collapsed')
def state(g,value):g.set('FlowState',value);g.call('RefreshAlphaDisplay')
def save(bp):
 file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset')
 if file.exists():file.chmod(file.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False),bp

def route_source(bp,graph_name,entry_id,pin,flag,function='',false_target=None):
 graph=next(g for g in inspect(bp)['graphs'] if g['name']==graph_name)
 marker='Alpha flow entry '+entry_id
 if any(n.get('comment')==marker or n.get('title')==marker for n in graph['nodes']):return
 # Node comments are exposed as comment by the inspector; GUID-based caller
 # stores completed routing in the migration checkpoint to avoid a second splice.
 entry=next(n for n in graph['nodes'] if n['id']==entry_id)
 old=next(e for e in entry['edges'] if e['direction']=='out' and e['pin']==pin)
 nodes=[dict(id=marker,kind='branch',x=-1800,y=-900),dict(id=marker+' flag',kind='get',name=flag,x=-2100,y=-650)]
 links=[[entry_id,pin,marker,'execute'],[marker+' flag',flag,marker,'Condition'],[marker,'else',old['node'],old['other_pin']]]
 if function:
  nodes.append(dict(id=marker+' function',kind='call',function=function,x=-1400,y=-900));links.append([marker,'then',marker+' function','execute'])
 if false_target:links.append([marker,'then',false_target[0],false_target[1]])
 run('graph',bp,graph=graph_name,clear=False,nodes=nodes,links=links)

report_path=ROOT/'Saved/Alpha/flow-authoring-originals.json'
if not report_path.exists():report_path.write_text(json.dumps({bp:inspect(bp) for bp in [PC,GM,H,S]}))
originals=json.loads(report_path.read_text())
run('create',C,parent=cls(PC))
for bp in [PC,GM]:var(bp,'AlphaFlowEnabled')
for name,typ,value,sub in [('FlowState','int',0,''),('AlphaReady','bool','false',''),('AlphaPlayer','object','None',cls(P)),('AlphaWallet','object','None',cls(WALLET)),('AlphaDirector','object','None',cls(D)),('AlphaHUD','object','None',cls(H)),('AlphaShop','object','None',cls(S)),('AlphaStart','object','None',ACT),('AlphaTerminal','object','None',ACT),('DeathStage','int',0,''),('DeathKills','int',0,''),('DeathBalance','int',0,''),('CanOpenSupply','bool','false','')]:var(C,name,typ,value,sub)
for fn in ['InitializeAlphaSession','StartAlphaRun','CreateAlphaPawn','StopAlphaWeapons','RefreshAlphaDisplay','PulseAlphaFlow','OpenAlphaShop','CloseAlphaShop','ToggleAlphaShop','ToggleAlphaPause','HandleAlphaEnter','EndAlphaRun','ConfigureAlphaMap']:
 declare(C,fn)
declare(C,'SetAlphaInput',[param('Enabled','bool')]);declare(C,'CanUseAlphaShop',outputs=[param('Allowed','bool')])
for name,typ,value,sub in [('AlphaHUDEnabled','bool','false',''),('AlphaFlowState','int',0,''),('AlphaPlayer','object','None',cls(P)),('AlphaCanShop','bool','false',''),('AlphaDeathStage','int',0,''),('AlphaDeathKills','int',0,''),('AlphaDeathBalance','int',0,'')]:var(H,name,typ,value,sub)
for fn in ['RefreshAlphaStatus','RefreshAlphaWeapon']:declare(H,fn)
declare(S,'ConfigureAlphaPreview',[param('StageDirector','object',cls(D))]);var(S,'AlphaPreview','string','');var(S,'AlphaPreviewStage','int',1)
# Only new widgets are added. Existing source designer positions stay intact.
if 'AlphaCrosshair' not in [w['name'] for w in inspect(H)['widgets']]:
 run('widget',H,widgets=[dict(name='AlphaCrosshair',**{'class':TEXT},text='+',font=22,x=-6,y=-14,w=20,h=30,props={'Visibility':'Collapsed'})])
if 'NextStageText' not in [w['name'] for w in inspect(S)['widgets']]:
 run('widget',S,widgets=[dict(name='NextStageText',**{'class':TEXT},text='',font=16,x=-296,y=-244,w=592,h=68,props={'Visibility':'Collapsed'})])

# Keep all original controller input mappings. Alpha suppresses only the old
# counter widget and automatic respawn; the source paths remain for other maps.
checkpoint=ROOT/'Saved/Alpha/flow-source-routing.json'
if not checkpoint.exists():
 route_source(PC,'EventGraph','00040107446EF4D6AD80BDA658DE23DE','then','AlphaFlowEnabled')
 route_source(PC,'EventGraph','A801285945E8F15F4C6D9F9436FE5141','then_1','AlphaFlowEnabled')
 route_source(GM,'EventGraph','480366D5407DA31ACB0424BA2E48453A','then','AlphaFlowEnabled',false_target=('A78A5C27412F77BCED9BA99364789C45','execute'))
 for original,fn in [('RefreshStatus','RefreshAlphaStatus'),('RefreshWeapon','RefreshAlphaWeapon')]:
  graph=next(g for g in originals[H]['graphs'] if g['name']==original);entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry')
  route_source(H,original,entry['id'],'then','AlphaHUDEnabled',fn)
 # The menu owns its close action; the controller observes removal and restores
 # input. This avoids introducing a dependency from Matthew's UI to our child PC.
 graph=next(g for g in inspect(S)['graphs'] if g['name']=='EventGraph')
 close=next(n for n in graph['nodes'] if n['title']=='Call On Alpha Close Requested')
 prev=next(e for e in close['edges'] if e['pin']=='execute' and e['direction']=='in')
 run('graph',S,graph='EventGraph',clear=False,nodes=[dict(id='Close Alpha menu through original widget lifecycle',kind='call',**{'class':WIDGET},function='RemoveFromParent',x=1100,y=2600)],links=[[prev['node'],prev['other_pin'],'Close Alpha menu through original widget lifecycle','execute'],['Close Alpha menu through original widget lifecycle','then',close['id'],'execute']])
 checkpoint.write_text(json.dumps(dict(applied=True)))

# Controller functions.
g=Graph(C,'StopAlphaWeapons')
def stop():
 values=g.do(MAP,'Map_Values',TargetMap=g.get('_Weapons',g.get('AlphaPlayer'),cls(P))).out('Values')
 g.each(values,lambda weapon,i:g.if_(g.valid(weapon),lambda:g.call('StopFiring',weapon,cls(W))))
g.if_(g.valid(g.get('AlphaPlayer')),stop);g.build()
g=Graph(C,'SetAlphaInput');g.call('StopAlphaWeapons')
def enable():
 g.do(ACT,'EnableInput',self=g.get('AlphaPlayer'),PlayerController=g.self)
 g.do(CTRL,'ResetIgnoreMoveInput');g.do(CTRL,'ResetIgnoreLookInput')
def disable():
 g.do(ACT,'DisableInput',self=g.get('AlphaPlayer'),PlayerController=g.self)
 g.do('/Script/Engine.MovementComponent','StopMovementImmediately',self=g.get('CharacterMovement',g.get('AlphaPlayer'),CHAR))
 g.call('SetAlphaSprinting',g.get('AlphaPlayer'),cls(P),Enabled=False)
 g.do(CTRL,'ResetIgnoreMoveInput');g.do(CTRL,'ResetIgnoreLookInput');g.do(CTRL,'SetIgnoreMoveInput',bNewMoveInput=True);g.do(CTRL,'SetIgnoreLookInput',bNewLookInput=True)
g.if_(g.valid(g.get('AlphaPlayer')),lambda:g.if_(g.inp('Enabled'),enable,disable));g.build()
g=Graph(C,'ConfigureAlphaMap')
starts=g.do(GAME,'GetAllActorsOfClass',ActorClass='/Script/Engine.PlayerStart').out('OutActors')
g.if_(g.op('Greater_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=starts),0),lambda:g.set('AlphaStart',g.pure(ARRAY,'Array_Get',TargetArray=starts,Index=0).out('Item')))
terminals=g.do(GAME,'GetAllActorsWithTag',Tag='AlphaSupplyTerminal').out('OutActors')
g.if_(g.op('Greater_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=terminals),0),lambda:g.set('AlphaTerminal',g.pure(ARRAY,'Array_Get',TargetArray=terminals,Index=0).out('Item')))
# Hide both original pickup families only in this Alpha session.
for pickup in ['/Game/_Project/Props/Pickups/BP_SKM_Pistol_Pickup','/Game/_Project/Props/Pickups/BP_KA47_X_Pickup']:
 actors=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(pickup)).out('OutActors')
 def hide(actor,i):g.do(ACT,'SetActorHiddenInGame',self=actor,bNewHidden=True);g.do(ACT,'SetActorEnableCollision',self=actor,bNewActorEnableCollision=False);g.do(ACT,'SetActorTickEnabled',self=actor,bEnabled=False)
 g.each(actors,hide)
g.build()
g=Graph(C,'InitializeAlphaSession')
def initialize():
 player=g.cast(g.pure(CTRL,'K2_GetPawn'),cls(P));g.set('AlphaPlayer',player)
 wallet=g.cast(g.get('PlayerState',owner=CTRL),cls(WALLET));g.set('AlphaWallet',wallet)
 director=g.cast(g.do(GAME,'GetActorOfClass',ActorClass=cls(AD)),cls(D));g.set('AlphaDirector',director)
 g.call('ConfigureAlphaMap');g.call('ResetRun',director,cls(D));g.call('ResetWallet',wallet,cls(WALLET))
 g.set('AlphaPurchases',True,wallet,cls(WALLET));g.set('Catalogue','/Game/GroupC/Data/DT_AlphaShopItems',wallet,cls(WALLET))
 g.set('AlphaWallet',wallet,director,cls(D));g.set('AlphaDirector',director,player,cls(P))
 hud=g.cast(g.do(UI,'Create',WidgetType=cls(H),OwningPlayer=g.self),cls(H));g.set('AlphaHUD',hud)
 g.set('AlphaHUDEnabled',True,hud,cls(H));g.set('Director',director,hud,cls(H));g.set('AlphaPlayer',player,hud,cls(H))
 g.do(USER,'AddToViewport',self=hud,ZOrder=0)
 g.set('AlphaReady',True);g.set('FlowState',0);g.call('SetAlphaInput',Enabled=False)
 g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=PLAYERCTRL)
 g.call('RefreshAlphaDisplay');g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName='InitializeAlphaSession')
 g.do(SYS,'K2_SetTimer',Object=g.self,FunctionName='PulseAlphaFlow',Time=.1,bLooping=True)
g.if_(neg(g,g.get('AlphaReady')),initialize);g.build()
g=Graph(C,'CreateAlphaPawn')
# Capture the old reference before unpossessing; source auto-respawn is gated.
g.if_(g.valid(g.get('AlphaPlayer')),lambda:(g.do(CTRL,'UnPossess'),g.do(ACT,'K2_DestroyActor',self=g.get('AlphaPlayer'))))
transform=g.pure(ACT,'GetTransform',self=g.get('AlphaStart'))
spawn=g.exec(g.bind(g.node('spawn'),{'Class':cls(P),'SpawnTransform':transform,'CollisionHandlingOverride':'AlwaysSpawn'}))
g.set('AlphaPlayer',spawn);g.do(CTRL,'Possess',InPawn=g.get('AlphaPlayer'))
g.do(CTRL,'SetControlRotation',NewRotation=g.pure(ACT,'K2_GetActorRotation',self=g.get('AlphaStart')));g.build()
g=Graph(C,'StartAlphaRun')
def start():
 g.do(GAME,'SetGamePaused',bPaused=False);g.call('CloseAlphaShop');g.call('ResetRun',g.get('AlphaDirector'),cls(D))
 g.if_(either(g,eq(g,g.get('FlowState'),4),neg(g,g.valid(g.get('AlphaPlayer')))),lambda:g.call('CreateAlphaPawn'))
 player=g.get('AlphaPlayer');wallet=g.get('AlphaWallet');director=g.get('AlphaDirector')
 g.call('ResetWallet',wallet,cls(WALLET));g.call('InitializeAlphaRun',player,cls(P))
 g.set('AlphaDirector',director,player,cls(P));g.set('AlphaWallet',wallet,director,cls(D))
 g.call('GrantComponentWeapon',player,cls(P),WeaponClass=cls('/Game/_Project/Props/Weapons/BP_SKM_Pistol'))
 g.call('StartRun',director,cls(D),TargetPlayer=player)
 g.set('FlowState',1);g.call('SetAlphaInput',Enabled=True)
 g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=PLAYERCTRL)
 g.set('AlphaPlayer',player,g.get('AlphaHUD'),cls(H));g.call('RefreshAlphaDisplay')
g.if_(both(g,g.get('AlphaReady'),either(g,eq(g,g.get('FlowState'),0),eq(g,g.get('FlowState'),4))),start);g.build()
g=Graph(C,'CanUseAlphaShop');g.set('CanOpenSupply',False)
def check():
 distance=g.pure(ACT,'GetDistanceTo',self=g.get('AlphaPlayer'),OtherActor=g.get('AlphaTerminal'))
 g.set('CanOpenSupply',both(g,eq(g,g.get('Phase',g.get('AlphaDirector'),cls(D)),2),both(g,g.get('Running',g.get('AlphaDirector'),cls(D)),g.op('LessEqual_DoubleDouble',distance,450))))
g.if_(both(g,eq(g,g.get('FlowState'),1),both(g,g.valid(g.get('AlphaTerminal')),g.valid(g.get('AlphaPlayer')))),check)
g.ret(Allowed=g.get('CanOpenSupply'));g.build()
g=Graph(C,'OpenAlphaShop')
def open_shop():
 menu=g.cast(g.do(UI,'Create',WidgetType=cls(S),OwningPlayer=g.self),cls(S));g.set('AlphaShop',menu)
 g.set('AlphaShopOpen',True,g.get('AlphaDirector'),cls(D));g.set('FlowState',3);g.call('SetAlphaInput',Enabled=False)
 g.do(USER,'AddToViewport',self=menu,ZOrder=10);g.call('ConfigureAlphaPreview',menu,cls(S),StageDirector=g.get('AlphaDirector'))
 g.do(UI,'SetInputMode_GameAndUIEx',PlayerController=g.self,InWidgetToFocus=g.get('CloseButton',menu,cls(S)),bHideCursorDuringCapture=False,bFlushInput=True)
 g.set('bShowMouseCursor',True,owner=PLAYERCTRL);g.call('RefreshAlphaDisplay')
g.if_(g.call('CanUseAlphaShop').out('Allowed'),open_shop);g.build()
g=Graph(C,'CloseAlphaShop')
def close_shop():
 g.if_(g.valid(g.get('AlphaShop')),lambda:g.do(WIDGET,'RemoveFromParent',self=g.get('AlphaShop')))
 g.set('AlphaShop','None');g.set('AlphaShopOpen',False,g.get('AlphaDirector'),cls(D));g.set('FlowState',1)
 g.call('SetAlphaInput',Enabled=True);g.do(UI,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True);g.set('bShowMouseCursor',False,owner=PLAYERCTRL);g.call('RefreshAlphaDisplay')
g.if_(eq(g,g.get('FlowState'),3),close_shop);g.build()
g=Graph(C,'ToggleAlphaShop');g.if_(eq(g,g.get('FlowState'),3),lambda:g.call('CloseAlphaShop'),lambda:g.call('OpenAlphaShop'));g.build()
g=Graph(C,'ToggleAlphaPause')
def resume():
 g.do(GAME,'SetGamePaused',bPaused=False);g.set('FlowState',1);g.call('SetAlphaInput',Enabled=True);g.call('RefreshAlphaDisplay')
def pause():
 g.call('SetAlphaInput',Enabled=False);g.set('FlowState',2);g.call('RefreshAlphaDisplay');g.do(GAME,'SetGamePaused',bPaused=True)
g.if_(eq(g,g.get('FlowState'),3),lambda:g.call('CloseAlphaShop'),lambda:g.if_(eq(g,g.get('FlowState'),2),resume,lambda:g.if_(eq(g,g.get('FlowState'),1),pause)));g.build()
g=Graph(C,'HandleAlphaEnter')
g.if_(either(g,eq(g,g.get('FlowState'),0),eq(g,g.get('FlowState'),4)),lambda:g.call('StartAlphaRun'),lambda:g.if_(eq(g,g.get('FlowState'),1),lambda:g.call('RequestNextStage',g.get('AlphaDirector'),cls(D))));g.build()
g=Graph(C,'EndAlphaRun')
def end():
 g.set('DeathStage',g.get('WaveIndex',g.get('AlphaDirector'),cls(D)));g.set('DeathKills',g.get('DeathNotifications',g.get('AlphaDirector'),cls(D)));g.set('DeathBalance',g.get('Balance',g.get('AlphaWallet'),cls(WALLET)))
 g.call('CloseAlphaShop');g.call('StopAlphaWeapons');g.call('StopRun',g.get('AlphaDirector'),cls(D))
 g.if_(g.valid(g.get('AlphaPlayer')),lambda:g.set('AlphaRunActive',False,g.get('AlphaPlayer'),cls(P)))
 g.set('FlowState',4);g.call('SetAlphaInput',Enabled=False);g.call('RefreshAlphaDisplay')
g.if_(either(g,eq(g,g.get('FlowState'),1),eq(g,g.get('FlowState'),3)),end);g.build()
g=Graph(C,'PulseAlphaFlow')
def active():
 g.if_(g.valid(g.get('AlphaPlayer')),lambda:g.if_(g.op('LessEqual_DoubleDouble',g.get('Current HP',g.get('AlphaPlayer'),cls(P)),0),lambda:g.call('EndAlphaRun')),lambda:g.call('EndAlphaRun'))
g.if_(either(g,eq(g,g.get('FlowState'),1),eq(g,g.get('FlowState'),3)),active)
g.if_(eq(g,g.get('FlowState'),3),lambda:g.if_(neg(g,g.pure(USER,'IsInViewport',self=g.get('AlphaShop'))),lambda:g.call('CloseAlphaShop')))
g.call('RefreshAlphaDisplay');g.build()
g=Graph(C,'RefreshAlphaDisplay')
def refresh():
 hud=g.get('AlphaHUD');g.set('AlphaFlowState',g.get('FlowState'),hud,cls(H));g.set('AlphaCanShop',g.call('CanUseAlphaShop').out('Allowed'),hud,cls(H))
 for target,source in [('AlphaDeathStage','DeathStage'),('AlphaDeathKills','DeathKills'),('AlphaDeathBalance','DeathBalance')]:g.set(target,g.get(source),hud,cls(H))
 g.call('RefreshAlphaStatus',hud,cls(H));g.call('RefreshAlphaWeapon',hud,cls(H))
g.if_(g.valid(g.get('AlphaHUD')),refresh);g.build()

# Source HUD status fields remain the UI. Currency popup bindings and cleanup
# continue to run in the unmodified Construct/Destruct paths.
g=Graph(H,'RefreshAlphaStatus');d=g.get('Director');flow=g.get('AlphaFlowState')
text(g,'ControlsText','WASD Move | Shift Sprint | Alt Dash | Space Jump\nLMB Fire | R Reload | Q Switch | B Fire Mode | E Shop | Esc Pause')
for name in ['InvincibleText','PromptText','RunOverText','BreakText']:visible(g,name,False)
visible(g,'DiagnosticText',True)
slot=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get('AlphaCrosshair'));g.do(SLOT,'SetAnchors',self=slot,InAnchors='(Minimum=(X=0.5,Y=0.5),Maximum=(X=0.5,Y=0.5))')
g.if_(eq(g,flow,1),lambda:visible(g,'AlphaCrosshair',True),lambda:visible(g,'AlphaCrosshair',False))
def stage_status():
 label=number(g,g.get('WaveIndex',d,cls(D)),'STAGE ');label=number(g,g.get('BatchIndex',d,cls(D)),'  |  BATCH ',append=label);label=number(g,g.get('BatchCount',d,cls(D)),'/',append=label);text(g,'WaveText',label)
 left=g.op('Add_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=g.get('ActiveEnemies',d,cls(D))),g.get('PendingSpawns',d,cls(D)));text(g,'EnemiesText',number(g,left,'ENEMIES '))
 phase=g.get('Phase',d,cls(D))
 def rest():
  text(g,'BreakText',number(g,g.pure(MATH,'FCeil',A=g.get('BreakRemaining',d,cls(D))),'NEXT STAGE IN ','s  |  Enter: start now'));visible(g,'BreakText',True)
  text(g,'PromptText',g.pure(MATH,'SelectString',A='[E] Open supply terminal',B='Return to the central platform for upgrades',bPickA=g.get('AlphaCanShop')));visible(g,'PromptText',True)
 g.if_(eq(g,phase,2),rest)
 def warning():
  text(g,'BreakText',number(g,g.pure(MATH,'FCeil',A=g.get('BatchWarningRemaining',d,cls(D))),'NEXT BATCH IN ','s'));visible(g,'BreakText',True)
 g.if_(eq(g,phase,4),warning)
g.if_(g.valid(d),stage_status)
def health():
 p=g.get('AlphaPlayer');line=number(g,g.pure(MATH,'FCeil',A=g.get('Current HP',p,cls(P))),'HP ');line=number(g,g.pure(MATH,'FCeil',A=g.get('Max HP',p,cls(P))),' / ',append=line);text(g,'DiagnosticText',line)
g.if_(g.valid(g.get('AlphaPlayer')),health,lambda:text(g,'DiagnosticText','HP 0'))
def title():
 text(g,'RunOverText','GHOST PROTOCOL\nALPHA PROTOTYPE\n\nPress Enter to start');visible(g,'RunOverText',True)
 text(g,'PromptText','Clear every batch. Buy upgrades between stages.\nEach kill grants tokens and +10 reserve rounds per carried weapon.\nStart with 500 HP, a pistol and zero tokens.');visible(g,'PromptText',True)
 text(g,'WaveText','READY');text(g,'EnemiesText','');text(g,'DiagnosticText','')
g.if_(eq(g,flow,0),title)
def paused():text(g,'RunOverText','PAUSED\nPress Esc to resume');visible(g,'RunOverText',True);visible(g,'PromptText',False)
g.if_(eq(g,flow,2),paused)
def dead():
 line=number(g,g.get('AlphaDeathStage'),'RUN OVER\nStage ');line=number(g,g.get('AlphaDeathKills'),'  |  Kills ',append=line);line=number(g,g.get('AlphaDeathBalance'),'  |  Tokens ',append=line);line=cat(g,line,'\n\nPress Enter to retry')
 text(g,'RunOverText',line);visible(g,'RunOverText',True);visible(g,'PromptText',False);text(g,'DiagnosticText','HP 0')
g.if_(eq(g,flow,4),dead)
g.if_(eq(g,flow,3),lambda:(visible(g,'PromptText',False),text(g,'BreakText','SUPPLY TERMINAL OPEN - STAGE COUNTDOWN PAUSED')));g.build()
g=Graph(H,'RefreshAlphaWeapon')
for name in ['WeaponText','ReloadText','ReloadBar']:visible(g,name,False)
def weapon_player():
 weapon=g.get('Active Weapon Component',g.get('AlphaPlayer'),cls(P))
 def update():
  label=g.pure(MATH,'SelectString',A='PISTOL',B='RIFLE',bPickA=g.op('EqualEqual_ClassClass',g.pure(GAME,'GetObjectClass',Object=weapon),cls('/Game/_Project/Props/Weapons/BP_SKM_Pistol')))
  mode=g.get('Fire Mode',weapon,cls(W));mode_name=g.pure(MATH,'SelectString',A='SINGLE',B=g.pure(MATH,'SelectString',A='BURST',B='AUTO',bPickA=eq(g,mode,1)),bPickA=eq(g,mode,0))
  label=cat(g,label,cat(g,' | ',mode_name));label=number(g,g.get('Magazine Ammo',weapon,cls(W)),' | ',append=label);label=number(g,g.get('Reserve Ammo',weapon,cls(W)),' / ',append=label);text(g,'WeaponText',label);visible(g,'WeaponText',True)
  def reload():
   text(g,'ReloadText','RELOADING');visible(g,'ReloadText',True)
  g.if_(g.get('Reloading',weapon,cls(W)),reload)
 g.if_(g.valid(weapon),update)
g.if_(g.valid(g.get('AlphaPlayer')),weapon_player);g.build()

# Read-only next-stage roster preview in the retained shop.
g=Graph(S,'ConfigureAlphaPreview');d=g.inp('StageDirector');stage=g.op('Add_IntInt',g.get('WaveIndex',d,cls(D)),1)
g.set('AlphaPreviewStage',stage);g.set('AlphaPreview',number(g,stage,'NEXT STAGE '))
for batch in [1,2,3]:
 roster=g.call('BuildAlphaRoster',d,cls(D),Stage=g.get('AlphaPreviewStage'),Batch=batch)
 def add_line(batch=batch,roster=roster):
  theme=g.pure(MATH,'SelectString',A='ASSAULT',B=g.pure(MATH,'SelectString',A='ARMORED',B=g.pure(MATH,'SelectString',A='SNIPER',B='BALANCED',bPickA=eq(g,roster.out('Theme'),2)),bPickA=eq(g,roster.out('Theme'),1)),bPickA=eq(g,roster.out('Theme'),0))
  theme=g.pure(MATH,'SelectString',A='INTRODUCTION',B=theme,bPickA=g.op('LessEqual_IntInt',g.get('AlphaPreviewStage'),3))
  line=cat(g,g.get('AlphaPreview'),f'\nBatch {batch} - ');line=cat(g,line,theme)
  for role in ['Basic','Fast','Tank','Sniper']:line=number(g,roster.out(role),'  ',f' {role}',line)
  g.set('AlphaPreview',line)
 g.if_(g.op('GreaterEqual_IntInt',roster.out('Batches'),batch),add_line)
text(g,'NextStageText',g.get('AlphaPreview'));visible(g,'NextStageText',True)
slot=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get('NextStageText'));g.do(SLOT,'SetAnchors',self=slot,InAnchors='(Minimum=(X=0.5,Y=0.5),Maximum=(X=0.5,Y=0.5))')
g.do(SLOT,'SetSize',self=slot,InSize='(X=592,Y=90)')
items=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get('ItemList'))
g.do(SLOT,'SetPosition',self=items,InPosition='(X=-296,Y=-140)');g.do(SLOT,'SetSize',self=items,InSize='(X=592,Y=300)')
for name,y in [('Title',-334),('BalanceText',-284)]:g.do(SLOT,'SetPosition',self=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get(name)),InPosition=f'(X=-296,Y={y})')
g.do(SLOT,'SetSize',self=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get('Panel')),InSize='(X=640,Y=700)')
text(g,'HintText','Countdown paused | E or Esc to close');g.build()

# Child event graph only; source parent graph is preserved.
g=Graph(C);g.event('ReceiveBeginPlay');g.exec(g.node('parent',**{'class':cls(PC)},function='ReceiveBeginPlay'))
g.do(SYS,'K2_SetTimer',Object=g.self,FunctionName='InitializeAlphaSession',Time=.2,bLooping=True)
for key,function in [('Enter','HandleAlphaEnter'),('E','ToggleAlphaShop'),('Escape','ToggleAlphaPause')]:
 event=g.node('key',key=key,paused=key=='Escape');g.tail=[event.out('Pressed')];g.call(function)
g.event('ReceiveEndPlay');g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName='PulseAlphaFlow');g.do(SYS,'K2_ClearTimer',Object=g.self,FunctionName='InitializeAlphaSession');g.build()
run('defaults',C,props={'AlphaFlowEnabled':'true'});run('defaults',AGM,props={'AlphaFlowEnabled':'true','PlayerControllerClass':cls(C),'Number of Local Players':'1'})
for bp in [PC,GM,C,AGM,H,S]:save(bp)
report={}
for bp,old in originals.items():
 new=inspect(bp)
 for graph in old['graphs']:
  current=next(g for g in new['graphs'] if g['name']==graph['name'])
  assert {n['id'] for n in graph['nodes']}.issubset({n['id'] for n in current['nodes']}),(bp,graph['name'])
 old_widgets={w['name']:w for w in old.get('widgets',[])};new_widgets={w['name']:w for w in new.get('widgets',[])}
 assert all(new_widgets[name]==w for name,w in old_widgets.items()),bp
 report[bp]=dict(original_nodes_retained=sum(len(g['nodes']) for g in old['graphs']),original_widgets_retained=len(old_widgets))
(ROOT/'Saved/Alpha/flow-authoring.json').write_text(json.dumps(dict(preservation=report,runtime_acceptance='pending'),indent=2))

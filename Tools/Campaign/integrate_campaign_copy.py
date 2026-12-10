from common import *
from campaign_copy import *
from blueprint_patches import after_node
IN='/Script/Engine.KismetInputLibrary'
signature(H,'ApplyCampaignComms');g=Graph(H,'ApplyCampaignComms');pc=g.get('RadarController');state=g.get('CampaignState',pc,cls(C));mode=g.get('CampaignMode',pc,cls(C))
def apply():
 stage=g.get('Stage',state,cls(G));local=g.op('Add_IntInt',g.op('Percent_IntInt',g.op('Subtract_IntInt',stage,1),2),1)
 g.set('MissionStage',cat(g,cat(g,g.get('CampaignMapTitle',pc,cls(C)),'  /  ROUND '),cat(g,num(g,stage),cat(g,' OF 12  /  LOCAL ',cat(g,num(g,local),' OF 2')))))
 def prologue():g.set('MissionLine',PROLOGUE);g.set('MissionDetail',PROLOGUE_HINT);g.set('MissionStage','TRAINING LINK ESTABLISHED  /  STANDBY');g.set('MissionEnemies','NO ACTIVE CONTACTS')
 g.if_(eq(g,mode,9),prologue)
 def active():g.set('MissionLine',g.get('CampaignMessage',pc,cls(C)))
 g.if_(both(g,eq(g,mode,2),g.op('Less_DoubleDouble',g.now(),g.get('CampaignMessageUntil',pc,cls(C)))),active)
 for i,line in enumerate(CLEAR_LINES,1):
  g.if_(both(g,eq(g,mode,11),eq(g,stage,i)),lambda line=line:(g.set('MissionLine','Mission Control: '+line),g.set('MissionDetail','INTERFACE  /  Supply link opens automatically  /  Hold [F] to load next round')))
g.if_(g.valid(state),apply);g.build();hook(H,'RefreshMissionControl','ApplyCampaignComms');compile_save(H)
# Keep evidence fragments oblique until the explicit final record release.
cdo=u.get_default_object(u.load_class(None,cls(LORE)))
cdo.set_editor_property('RevealStage',99);cdo.set_editor_property('RevealLine',REVEAL);cdo.set_editor_property('StageLines',INTERCEPTS);cdo.set_editor_property('DeathLines',['Mission Control: Soldier? Respond.','Mission Control: Combat link lost. Telemetry received.','Mission Control: No extraction response. Stand by.'])
compile_save(LORE)
# Supply key events are handled by the focused widget; UI-only input never reaches PC key polling.
for bp in [SHOP,HOST]:run('override',bp,name='OnKeyUp')
old=inspect_graph(SHOP,'HandleSupplyKey')
if not any(n.get('function')=='SetCampaignReadyKey' for n in old['nodes']):
 def press(g):
  key=g.pure(IN,'GetKey',Input=g.inp('KeyEvent'));pc=g.cast(g.pure(WT,'GetOwningPlayer'),cls(C))
  def held():g.call('SetCampaignReadyKey',pc,cls(C),Held=True)
  g.if_(g.pure(IN,'EqualEqual_KeyKey',A=key,B='F'),held)
 prefix(SHOP,'HandleSupplyKey',press)
for bp in [SHOP,HOST]:
 g=Graph(bp,'OnKeyUp');key=g.pure(IN,'GetKey',Input=g.inp('InKeyEvent'))
 def release():g.call('SetCampaignReadyKey',g.cast(g.pure(WT,'GetOwningPlayer'),cls(C)),cls(C),Held=False)
 g.if_(g.pure(IN,'EqualEqual_KeyKey',A=key,B='F'),release);g.ret(ReturnValue=g.pure(UI,'Handled'));g.build()
signature(SHOP,'RefreshCampaignReady');g=Graph(SHOP,'RefreshCampaignReady');pc=g.cast(g.pure(WT,'GetOwningPlayer'),cls(C));progress=g.get('CampaignFProgress',pc,cls(C));hint=cat(g,'INTERFACE  /  Hold [F] to authorize transfer  ',cat(g,num(g,g.pure(MATH,'Round',A=mul(g,progress,100))),'%   /   Release [F] to cancel'))
# Existing hint widget name is resolved from the authored widget tree.
names={w['name'] for w in run('inspect',SHOP)['widgets']};hintname='Hint' if 'Hint' in names else 'HintText'
g.do(TB,'SetText',self=g.get(hintname),InText=g.pure(TXT,'Conv_StringToText',InString=hint));g.build();hook(SHOP,'RefreshTerminal','RefreshCampaignReady')
for fn in ['PurchaseItem','EquipWeapon']:
 if not any(n.get('function')=='SaveSupplyCheckpoint' for n in inspect_graph(SHOP,fn)['nodes']):
  persist=lambda g:g.call('SaveSupplyCheckpoint',g.cast(g.pure(WT,'GetOwningPlayer'),cls(C)),cls(C))
  if fn=='PurchaseItem':append(SHOP,fn,persist)
  else:after_node(SHOP,fn,next(n for n in inspect_graph(SHOP,fn)['nodes'] if n.get('function')=='ClearDrag'),persist)
for bp in [SHOP,HOST]:compile_save(bp)

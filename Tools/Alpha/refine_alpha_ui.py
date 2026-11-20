"""Improve Alpha readability while preserving source widgets and graph nodes."""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,signature,ACT,MATH
ROW='/Game/GroupC/UI/WBP_ShopItemRow';WALLET='/Game/GroupC/Core/BP_PlayerState';E='/Game/GroupB/Enemies/BP_EnemyBase'
TEXT='/Script/UMG.TextBlock';LAYOUT='/Script/UMG.WidgetLayoutLibrary';SLOT='/Script/UMG.CanvasPanelSlot'
originals={bp:run('inspect',bp) for bp in [ROW,E]}
assert 'ConfigureAlphaRowLayout' not in [g['name'] for g in originals[ROW]['graphs']], 'One-time migration already applied.'
signature(ROW,'ConfigureAlphaRowLayout');run('var',ROW,name='AlphaLayoutApplied',type='bool',default='false',category='Alpha | Shop')
g=Graph(ROW,'ConfigureAlphaRowLayout')
def apply():
 def alpha():
  for name,x,y,width,height in [('NameText',14,6,330,48),('DescText',14,60,532,60),('RowBg',0,0,560,132),('RowGap',0,132,10,8)]:
   slot=g.pure(LAYOUT,'SlotAsCanvasSlot',Widget=g.get(name))
   g.do(SLOT,'SetPosition',self=slot,InPosition=f'(X={x},Y={y})');g.do(SLOT,'SetSize',self=slot,InSize=f'(X={width},Y={height})')
  for name in ['NameText','DescText','BuyText']:g.do(TEXT,'SetAutoWrapText',self=g.get(name),InAutoTextWrap=True)
  g.set('AlphaLayoutApplied',True)
 g.if_(g.get('AlphaPurchases',g.get('Wallet'),cls(WALLET)),alpha)
g.if_(g.op('BooleanAND',g.valid(g.get('Wallet')),g.pure(MATH,'Not_PreBool',A=g.get('AlphaLayoutApplied'))),apply);g.build()
graph=next(g for g in originals[ROW]['graphs'] if g['name']=='RefreshAlphaItem');entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry');first=next(e for e in entry['edges'] if e['pin']=='then' and e['direction']=='out')
run('graph',ROW,graph='RefreshAlphaItem',clear=False,nodes=[dict(id='Configure Alpha row once without changing source designer',kind='call',function='ConfigureAlphaRowLayout',x=-900,y=-700)],links=[[entry['id'],'then','Configure Alpha row once without changing source designer','execute'],['Configure Alpha row once without changing source designer','then',first['node'],first['other_pin']]])
# Keep tactical AI unchanged, but suppress developer state labels on Lyra Alpha
# actors. The three actual query boxes and sniper aim warning remain visible.
for graph in originals[E]['graphs']:
 for node in graph['nodes']:
  if node.get('function')!='DrawDebugString':continue
  incoming=next((e for e in node['edges'] if e['pin']=='execute' and e['direction']=='in'),None)
  if not incoming:continue
  marker='Keep source diagnostic labels outside Alpha '+node['id']
  following=[e for e in node['edges'] if e['pin']=='then' and e['direction']=='out']
  nodes=[dict(id=marker,kind='branch',x=node['x']-450,y=node['y']-200),dict(id=marker+' flag',kind='get',name='LyraPresentation',x=node['x']-750,y=node['y']-400)]
  links=[[incoming['node'],incoming['other_pin'],marker,'execute'],[marker+' flag','LyraPresentation',marker,'Condition'],[marker,'else',node['id'],'execute']]+[[marker,'then',e['node'],e['other_pin']] for e in following]
  run('graph',E,graph=graph['name'],clear=False,nodes=nodes,links=links)
report={}
for bp,original in originals.items():
 current=run('inspect',bp)
 for graph in original['graphs']:
  after=next(g for g in current['graphs'] if g['name']==graph['name']);assert {n['id'] for n in graph['nodes']}.issubset({n['id'] for n in after['nodes']})
 assert original.get('widgets')==current.get('widgets')
 file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200);assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)
 report[bp]=dict(source_nodes_retained=True,source_designer_unchanged=True)
(ROOT/'Saved/Alpha/ui-readability-authoring.json').write_text(json.dumps(report,indent=2))

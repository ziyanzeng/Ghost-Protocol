"""Adapt Matthew's existing shop and row Blueprints to the Alpha catalogue.

Keep every original graph node and designer widget. Reuse original construction,
purchase, affordability, feedback and delegate cleanup paths. One row per upgrade
category advances its item ID without running Setup or binding events again.
"""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,param,signature,SYS,MATH,ARRAY
MENU='/Game/GroupC/UI/WBP_ShopMenu';ROW='/Game/GroupC/UI/WBP_ShopItemRow'
WALLET='/Game/GroupC/Core/BP_PlayerState';PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
TABLE='/Game/GroupC/Data/DT_ShopItems';WIDGET='/Script/UMG.Widget';USER='/Script/UMG.UserWidget'
TEXT='/Script/UMG.TextBlock';PS='/Script/Engine.PlayerState';PC='/Script/Engine.Controller'
def var(bp,name,typ='bool',value='false',subtype=''):
 run('var',bp,name=name,type=typ,default=str(value),subtype=subtype,category='Alpha | Shop')
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def item(g,array,index):return g.pure(ARRAY,'Array_Get',TargetArray=array,Index=index).out('Item')
def inspect_graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def edge(node,pin,direction='out'):return next(e for e in node['edges'] if e['pin']==pin and e['direction']==direction)
def save(bp):
 file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)

def main():
 originals={bp:run('inspect',bp) for bp in [MENU,ROW]}
 assert 'ConfigureAlphaCatalogue' not in [g['name'] for g in originals[MENU]['graphs']], 'One-time migration already applied.'
 for bp in [MENU,ROW]:var(bp,'Catalogue','object',TABLE,'/Script/Engine.DataTable')
 var(MENU,'AlphaShopUI');var(MENU,'AlphaDisplayRow');var(ROW,'AlphaMaxLevel')
 signature(MENU,'OnAlphaCloseRequested',delegate=True)
 signature(MENU,'ConfigureAlphaCatalogue');signature(MENU,'ShouldDisplayCatalogueRow',[param('ItemId','name')],[param('Display','bool')])
 signature(ROW,'RefreshAlphaItem')

 g=Graph(MENU,'ConfigureAlphaCatalogue')
 pc=g.pure(WIDGET,'GetOwningPlayer');wallet=g.cast(g.get('PlayerState',pc,PC),cls(WALLET))
 g.set('Wallet',wallet);g.set('AlphaShopUI',g.get('AlphaPurchases',wallet,cls(WALLET)))
 g.set('Catalogue',g.get('Catalogue',wallet,cls(WALLET)));g.build()

 g=Graph(MENU,'ShouldDisplayCatalogueRow');g.set('AlphaDisplayRow',True)
 def alpha_filter():
  g.set('AlphaDisplayRow',False)
  wallet=g.get('Wallet');index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('AlphaItemIds',wallet,cls(WALLET)),ItemToFind=g.inp('ItemId'))
  def known():
   level=item(g,g.get('AlphaItemLevels',wallet,cls(WALLET)),index)
   g.set('AlphaDisplayRow',g.op('BooleanOR',eq(g,index,0),eq(g,level,1)))
  g.if_(g.op('GreaterEqual_IntInt',index,0),known)
 g.if_(g.get('AlphaShopUI'),alpha_filter);g.ret(Display=g.get('AlphaDisplayRow'));g.build()

 g=Graph(ROW,'RefreshAlphaItem');g.set('AlphaMaxLevel',False)
 def valid_wallet():
  wallet=g.get('Wallet')
  def alpha():
   index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('AlphaItemIds',wallet,cls(WALLET)),ItemToFind=g.get('ItemId'))
   def upgrade():
    kind=item(g,g.get('AlphaItemKinds',wallet,cls(WALLET)),index)
    player=g.cast(g.pure(PS,'GetPawn',self=wallet),cls(PLAYER))
    level=g.call('GetAlphaUpgradeLevel',player,cls(PLAYER),Index=kind).out('Level')
    cap=item(g,g.get('AlphaUpgradeCaps',wallet,cls(WALLET)),kind)
    g.set('AlphaMaxLevel',g.op('GreaterEqual_IntInt',level,cap))
    next_level=g.pure(MATH,'Min',A=g.op('Add_IntInt',level,1),B=cap)
    offset=item(g,g.get('AlphaUpgradeOffsets',wallet,cls(WALLET)),kind)
    target=g.op('Add_IntInt',offset,g.op('Subtract_IntInt',next_level,1))
    g.set('ItemId',item(g,g.get('AlphaItemIds',wallet,cls(WALLET)),target))
   g.if_(g.op('Greater_IntInt',index,0),upgrade)
  g.if_(g.get('AlphaPurchases',wallet,cls(WALLET)),alpha)
 g.if_(g.valid(g.get('Wallet')),valid_wallet);g.build()

 # Parameterize only the original data-table pins; keep existing struct breaks.
 for bp,original in originals.items():
  for graph in original['graphs']:
   readers=[n for n in graph['nodes'] if n['node_class']=='K2Node_GetDataTableRow' or n.get('function')=='GetDataTableRowNames']
   if readers:
    run('graph',bp,graph=graph['name'],clear=False,nodes=[dict(id='Configured catalogue',kind='get',name='Catalogue',x=-700,y=-450)],links=[['Configured catalogue','Catalogue',n['id'],'Table' if n.get('function')=='GetDataTableRowNames' else 'DataTable'] for n in readers])

 graph=next(g for g in originals[MENU]['graphs'] if g['name']=='EventGraph')
 construct=next(n for n in graph['nodes'] if n['title']=='Event Construct');first=edge(construct,'then')
 reader=next(n for n in graph['nodes'] if n['node_class']=='K2Node_GetDataTableRow');loop=edge(reader,'execute','in');name=edge(reader,'RowName','in')
 setup=next(n for n in graph['nodes'] if n.get('function')=='Setup');previous=edge(setup,'execute','in');target=edge(setup,'self','in')
 close_cast=next(n for n in graph['nodes'] if n['title']=='Cast To BP_ShopTest_PlayerController');close_prev=edge(close_cast,'execute','in')
 run('graph',MENU,graph='EventGraph',clear=False,nodes=[
  dict(id='Use wallet catalogue before source construction',kind='call',function='ConfigureAlphaCatalogue',x=-1000,y=-900),
  dict(id='One row for rifle and each upgrade category',kind='call',function='ShouldDisplayCatalogueRow',x=-500,y=-900),
  dict(id='Display category placeholder',kind='branch',x=-100,y=-900),
  dict(id='Pass configured catalogue to source row',kind='set',name='Catalogue',**{'class':cls(ROW)},x=700,y=-900),
  dict(id='Catalogue for item row',kind='get',name='Catalogue',x=350,y=-650),
  dict(id='Alpha close uses coordinator delegate',kind='branch',x=700,y=2500),
  dict(id='Alpha shop active',kind='get',name='AlphaShopUI',x=350,y=2700),
  dict(id='Request Alpha close',kind='delegate',name='OnAlphaCloseRequested',x=1100,y=2400),
  dict(id='Source shop remains authoritative',kind='comment',text='Original designer tree and graph nodes retained. Alpha supplies the wallet catalogue, filters category placeholders and routes close to its coordinator. Source wallet notifications and Destruct unbindings remain in place.',x=-1100,y=-1200,w=2500,h=150),
 ],links=[
  [construct['id'],'then','Use wallet catalogue before source construction','execute'],['Use wallet catalogue before source construction','then',first['node'],first['other_pin']],
  [loop['node'],loop['other_pin'],'One row for rifle and each upgrade category','execute'],[name['node'],name['other_pin'],'One row for rifle and each upgrade category','ItemId'],['One row for rifle and each upgrade category','then','Display category placeholder','execute'],['One row for rifle and each upgrade category','Display','Display category placeholder','Condition'],['Display category placeholder','then',reader['id'],'execute'],
  [previous['node'],previous['other_pin'],'Pass configured catalogue to source row','execute'],[target['node'],target['other_pin'],'Pass configured catalogue to source row','self'],['Catalogue for item row','Catalogue','Pass configured catalogue to source row','Catalogue'],['Pass configured catalogue to source row','then',setup['id'],'execute'],
  [close_prev['node'],close_prev['other_pin'],'Alpha close uses coordinator delegate','execute'],['Alpha shop active','AlphaShopUI','Alpha close uses coordinator delegate','Condition'],['Alpha close uses coordinator delegate','then','Request Alpha close','execute'],['Alpha close uses coordinator delegate','else',close_cast['id'],'execute'],
 ])
 graph=next(g for g in originals[ROW]['graphs'] if g['name']=='Refresh')
 entry=next(n for n in graph['nodes'] if n['node_class']=='K2Node_FunctionEntry');first=edge(entry,'then')
 reader=next(n for n in graph['nodes'] if n['node_class']=='K2Node_GetDataTableRow');found=edge(reader,'then')
 struct=next(n for n in graph['nodes'] if n['node_class']=='K2Node_BreakStruct')
 name_pin=next(p['name'] for p in struct['pins'] if p['name'].startswith('DisplayName_'))
 desc_pin=next(p['name'] for p in struct['pins'] if p['name'].startswith('Description_'))
 run('graph',ROW,graph='Refresh',clear=False,nodes=[
  dict(id='Advance to next purchasable level without rebinding',kind='call',function='RefreshAlphaItem',x=-800,y=-1000),
  dict(id='Existing name widget',kind='get',name='NameText',x=-400,y=-650),
  dict(id='Existing description widget',kind='get',name='DescText',x=0,y=-650),
  dict(id='Existing buy label',kind='get',name='BuyText',x=400,y=-650),
  dict(id='Refresh level name',kind='call',**{'class':TEXT},function='SetText',x=-400,y=-1000),
  dict(id='Refresh before and after description',kind='call',**{'class':TEXT},function='SetText',x=0,y=-1000),
  dict(id='Refresh capped purchase label',kind='call',**{'class':TEXT},function='SetText',x=800,y=-1000),
  dict(id='Maximum level reached',kind='get',name='AlphaMaxLevel',x=400,y=-450),
  dict(id='Buy or maximum level text',kind='call',**{'class':MATH},function='SelectText',defaults={'A':'MAX LEVEL','B':'BUY'},x=800,y=-650),
 ],links=[[entry['id'],'then','Advance to next purchasable level without rebinding','execute'],['Advance to next purchasable level without rebinding','then',first['node'],first['other_pin']],
  [reader['id'],'then','Refresh level name','execute'],['Existing name widget','NameText','Refresh level name','self'],[struct['id'],name_pin,'Refresh level name','InText'],['Refresh level name','then','Refresh before and after description','execute'],['Existing description widget','DescText','Refresh before and after description','self'],[struct['id'],desc_pin,'Refresh before and after description','InText'],['Refresh before and after description','then','Refresh capped purchase label','execute'],['Existing buy label','BuyText','Refresh capped purchase label','self'],['Maximum level reached','AlphaMaxLevel','Buy or maximum level text','bPickA'],['Buy or maximum level text','ReturnValue','Refresh capped purchase label','InText'],['Refresh capped purchase label','then',found['node'],found['other_pin']]])
 graph=next(g for g in originals[ROW]['graphs'] if g['name']=='EventGraph')
 old_cast=next(n for n in graph['nodes'] if n['title']=='Cast To BP_ShopTest_PlayerController')
 old_block=next(n for n in graph['nodes'] if n.get('function')=='SetShopInputBlocked');refresh=edge(old_block,'then')
 run('graph',ROW,graph='EventGraph',clear=False,nodes=[],links=[[old_cast['id'],'CastFailed',refresh['node'],refresh['other_pin']]])
 report={}
 for bp,original in originals.items():
  current=run('inspect',bp)
  for graph in original['graphs']:
   updated=next(g for g in current['graphs'] if g['name']==graph['name'])
   assert {n['id'] for n in graph['nodes']}.issubset({n['id'] for n in updated['nodes']})
  assert original['widgets']==current['widgets'], 'Designer widgets must be unchanged.'
  report[bp]=dict(original_graph_nodes_retained=sum(len(g['nodes']) for g in original['graphs']),original_designer_widgets_retained=len(original['widgets']))
  save(bp)
 (ROOT/'Saved/Alpha/shop-widget-authoring.json').write_text(json.dumps(dict(preservation=report,runtime_acceptance='pending'),indent=2))
main()

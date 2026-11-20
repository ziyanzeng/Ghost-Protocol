"""Extend Matthew's catalogue and transaction graph without replacing it.

Each upgrade level has a normal data-table row. The existing spend / deliver /
refund / ownership / result-event chain remains authoritative. Alpha adds only
request eligibility and a component-weapon or attribute delivery branch.
"""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,run,cls,param,signature,ACT,PAWN,SYS,GAME,MATH,ARRAY
from rules import UPGRADES,price
WALLET='/Game/GroupC/Core/BP_PlayerState';PLAYER='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
DIRECTOR='/Game/GroupB/Waves/BP_WaveDirector';MASTER='/Game/_Project/Props/Weapons/BP_WeaponMaster'
TABLE='/Game/GroupC/Data/DT_ShopItems';ALPHA_TABLE='/Game/GroupC/Data/DT_AlphaShopItems'
ENUM='/Game/GroupC/Data/E_PurchaseResult';PS='/Script/Engine.PlayerState';SET='/Script/Engine.BlueprintSetLibrary'
LEVELS=['DamageLevel','HealthLevel','SpeedLevel','FireRateLevel','ReloadLevel','HealLevel','BounceLevel','PierceLevel','VitalityLevel']
def var(bp,name,typ='int',value=0,subtype='',container=''):
 run('var',bp,name=name,type=typ,default=str(value),subtype=subtype,container=container,category='Alpha | Shop')
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def item(g,array,index):return g.pure(ARRAY,'Array_Get',TargetArray=array,Index=index).out('Item')
def literal(g,v):return g.pure(SYS,'MakeLiteralInt',Value=v)
def graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def save(bp):
 file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset')
 if file.exists():file.chmod(file.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False),bp

def description(index,level):
 before=level-1
 if index==0:return f'Damage: {100+12*before}% -> {100+12*level}% of weapon base.'
 if index==1:return f'Maximum health: {500+100*before} -> {500+100*level} HP. Restore 100 HP on purchase.'
 if index==2:return f'Walk and sprint speed: {100+5*before}% -> {100+5*level}% of base.'
 if index==3:return f'Fire rate: {100+10*before}% -> {100+10*level}% of base.'
 if index==4:return f'Reload speed: {100+15*before}% -> {100+15*level}% of base.'
 if index==5:return f'Healing per confirmed kill: {before*.5:g}% -> {level*.5:g}% of maximum health.'
 if index==6:return f'Extra ricochet targets: {before} -> {level}. Each hop retains {[50,55,60][before]}% damage; 6 m range and clear sight required.'
 if index==8:return f'Recoil: {100-8*before}% -> {100-8*level}% of base. Regeneration: {before} -> {level} HP/s.'
 return f'Shield penetration: {[0,25,40][before]}% -> {[25,40,55][before]}% of the same hit damage.'

def main():
 originals={bp:run('inspect',bp) for bp in [WALLET,PLAYER]}
 assert 'CanPurchaseAlphaCatalogueItem' not in [g['name'] for g in originals[WALLET]['graphs']], 'Already migrated; preserve later edits.'
 source=json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset(TABLE)))
 assert len(source)==1 and source[0]['Name']=='Rifle'
 rows=[dict(source[0])];rows[0]['Description']='KA47 rifle: 40-round magazine and 400 reserve. Q switches carried weapons.'
 kinds=[-1];levels=[0];offsets=[]
 for index,(name,label,base,cap,step) in enumerate(UPGRADES):
  offsets.append(len(rows))
  for level in range(1,cap+1):
   rows.append(dict(Name=f'{name}_L{level:02}',DisplayName=f'{label} | Level {level}/{cap}',Description=description(index,level),Cost=price(base,level-1,name),Enabled=True,WeaponClass='None'))
   kinds.append(index);levels.append(level)
 table=unreal.load_asset(ALPHA_TABLE) if unreal.EditorAssetLibrary.does_asset_exist(ALPHA_TABLE) else unreal.EditorAssetLibrary.duplicate_asset(TABLE,ALPHA_TABLE)
 assert table
 assert unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table,json.dumps(rows),table.get_editor_property('row_struct'))
 save(ALPHA_TABLE)
 var(WALLET,'Catalogue','object',TABLE,'/Script/Engine.DataTable')
 var(WALLET,'AlphaPurchases','bool','false')
 var(WALLET,'AlphaRifleClass','class',cls('/Game/_Project/Props/Weapons/BP_KA47_X'),cls(MASTER))
 for name,typ,values in [('AlphaItemIds','name',[r['Name'] for r in rows]),('AlphaItemKinds','int',kinds),('AlphaItemLevels','int',levels),('AlphaUpgradeOffsets','int',offsets),('AlphaUpgradeCaps','int',[u[3] for u in UPGRADES])]:var(WALLET,name,typ,'('+','.join(map(str,values))+')',container='array')
 for name in ['AlphaRequestAllowed','AlphaDeliverySucceeded']:var(WALLET,name,'bool','false')
 var(PLAYER,'AlphaUpgradeApplied','bool','false');var(PLAYER,'AlphaPreviousMaxHealth','float',500)
 signature(PLAYER,'GetAlphaUpgradeLevel',[param('Index','int')],[param('Level','int')])
 signature(PLAYER,'ApplyAlphaUpgrade',[param('Index','int'),param('TargetLevel','int')],[param('Applied','bool')])
 signature(WALLET,'CanPurchaseAlphaCatalogueItem',[param('ItemId','name')],[param('Allowed','bool')])
 signature(WALLET,'GrantAlphaCatalogueItem',[param('ItemId','name')],[param('Success','bool')])

 g=Graph(PLAYER,'GetAlphaUpgradeLevel');value=literal(g,0)
 for index,name in enumerate(LEVELS):value=g.pure(MATH,'SelectInt',A=g.get(name),B=value,bPickA=eq(g,g.inp('Index'),index))
 g.ret(Level=value);g.build()
 g=Graph(PLAYER,'ApplyAlphaUpgrade');g.set('AlphaUpgradeApplied',False);g.set('AlphaPreviousMaxHealth',g.get('Max HP'))
 def apply():
  for index,(name,upgrade) in enumerate(zip(LEVELS,UPGRADES)):
   target=g.inp('TargetLevel');next_level=g.op('Add_IntInt',g.get(name),1)
   allowed=both(g,eq(g,g.inp('Index'),index),both(g,eq(g,target,next_level),g.op('LessEqual_IntInt',target,upgrade[3])))
   g.if_(allowed,lambda name=name:(g.set(name,target),g.set('AlphaUpgradeApplied',True)))
  def recalculate():
   g.call('RecalculateAlphaAttributes')
   def heal():
    increase=g.op('Subtract_DoubleDouble',g.get('Max HP'),g.get('AlphaPreviousMaxHealth'))
    g.set('Current HP',g.pure(MATH,'FMin',A=g.get('Max HP'),B=g.op('Add_DoubleDouble',g.get('Current HP'),increase)))
   g.if_(eq(g,g.inp('Index'),1),heal)
  g.if_(g.get('AlphaUpgradeApplied'),recalculate)
 g.if_(both(g,g.get('AlphaRunActive'),g.op('Greater_DoubleDouble',g.get('Current HP'),0)),apply)
 g.ret(Applied=g.get('AlphaUpgradeApplied'));g.build()

 g=Graph(WALLET,'CanPurchaseAlphaCatalogueItem');g.set('AlphaRequestAllowed',g.pure(MATH,'Not_PreBool',A=g.get('AlphaPurchases')))
 def validate():
  pawn=g.pure(PS,'GetPawn')
  def player_ready():
   player=g.cast(pawn,cls(PLAYER));director=g.get('AlphaDirector',player,cls(PLAYER))
   def run_ready():
    ready=both(g,g.get('AlphaRunActive',player,cls(PLAYER)),both(g,g.op('Greater_DoubleDouble',g.get('Current HP',player,cls(PLAYER)),0),both(g,g.get('Running',director,cls(DIRECTOR)),eq(g,g.get('Phase',director,cls(DIRECTOR)),2))))
    index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('AlphaItemIds'),ItemToFind=g.inp('ItemId'))
    def known():
     owned=g.pure(SET,'Set_Contains',TargetSet=g.get('OwnedItemsIds'),ItemToFind=g.inp('ItemId'))
     def upgrade():
      kind=item(g,g.get('AlphaItemKinds'),index);target=item(g,g.get('AlphaItemLevels'),index)
      current=g.call('GetAlphaUpgradeLevel',player,cls(PLAYER),Index=kind).out('Level')
      g.set('AlphaRequestAllowed',eq(g,target,g.op('Add_IntInt',current,1)))
     g.if_(g.op('BooleanOR',eq(g,index,0),owned),lambda:g.set('AlphaRequestAllowed',True),upgrade)
    g.if_(both(g,ready,g.op('GreaterEqual_IntInt',index,0)),known)
   g.if_(g.valid(director),run_ready)
  g.if_(g.valid(pawn),player_ready)
 g.if_(g.get('AlphaPurchases'),validate);g.ret(Allowed=g.get('AlphaRequestAllowed'));g.build()

 g=Graph(WALLET,'GrantAlphaCatalogueItem');g.set('AlphaDeliverySucceeded',False)
 eligible=g.call('CanPurchaseAlphaCatalogueItem',ItemId=g.inp('ItemId')).out('Allowed')
 def deliver():
  player=g.cast(g.pure(PS,'GetPawn'),cls(PLAYER));index=g.pure(ARRAY,'Array_Find',TargetArray=g.get('AlphaItemIds'),ItemToFind=g.inp('ItemId'))
  def rifle():
   g.if_(g.pure(SYS,'IsValidClass',Class=g.get('AlphaRifleClass')),lambda:g.set('AlphaDeliverySucceeded',g.call('GrantComponentWeapon',player,cls(PLAYER),WeaponClass=g.get('AlphaRifleClass')).out('Granted')))
  def upgrade():
   kind=item(g,g.get('AlphaItemKinds'),index);target=item(g,g.get('AlphaItemLevels'),index)
   g.set('AlphaDeliverySucceeded',g.call('ApplyAlphaUpgrade',player,cls(PLAYER),Index=kind,TargetLevel=target).out('Applied'))
  g.if_(eq(g,index,0),rifle,lambda:g.if_(g.op('Greater_IntInt',index,0),upgrade))
 g.if_(both(g,g.get('AlphaPurchases'),eligible),deliver);g.ret(Success=g.get('AlphaDeliverySucceeded'));g.build()

 # The source table is still the default for every historical caller.
 current=graph(WALLET,'TryBuyItem');nodes={n['id']:n for n in current['nodes']}
 table_node=next(n for n in current['nodes'] if n['node_class']=='K2Node_GetDataTableRow')
 entry=next(n for n in current['nodes'] if n['node_class']=='K2Node_FunctionEntry')
 first=next(e for e in entry['edges'] if e['pin']=='then' and e['direction']=='out')
 run('graph',WALLET,graph='TryBuyItem',clear=False,nodes=[
  dict(id='Configured source or Alpha catalogue',kind='get',name='Catalogue',x=-900,y=-250),
  dict(id='Check Alpha shop eligibility',kind='call',function='CanPurchaseAlphaCatalogueItem',x=-1100,y=-700),
  dict(id='Eligible request uses original transaction',kind='branch',x=-700,y=-700),
  dict(id='Reject unavailable Alpha purchase',kind='delegate',name='OnPurchaseResult',defaults={'Result':'NewEnumerator3','Cost':'0'},x=-300,y=-1100),
  dict(id='Unavailable request result',kind='return',outputs=[param('Result','byte',ENUM)],defaults={'Result':'NewEnumerator3'},x=100,y=-1100),
 ],links=[['Configured source or Alpha catalogue','Catalogue',table_node['id'],'DataTable'],[entry['id'],'then','Check Alpha shop eligibility','execute'],[entry['id'],'ItemId','Check Alpha shop eligibility','ItemId'],['Check Alpha shop eligibility','then','Eligible request uses original transaction','execute'],['Check Alpha shop eligibility','Allowed','Eligible request uses original transaction','Condition'],['Eligible request uses original transaction','then',first['node'],first['other_pin']],['Eligible request uses original transaction','else','Reject unavailable Alpha purchase','execute'],[entry['id'],'ItemId','Reject unavailable Alpha purchase','ItemId'],['Reject unavailable Alpha purchase','then','Unavailable request result','execute']])
 delivery=next(n for n in current['nodes'] if n.get('function')=='GiveWeaponToPlayer');previous=next(e for e in delivery['edges'] if e['pin']=='execute' and e['direction']=='in');following=next(e for e in delivery['edges'] if e['pin']=='then' and e['direction']=='out')
 run('graph',WALLET,graph='TryBuyItem',clear=False,nodes=[
  dict(id='Alpha catalogue delivery enabled',kind='get',name='AlphaPurchases',x=1000,y=2400),
  dict(id='Choose Alpha or original delivery',kind='branch',x=1400,y=2200),
  dict(id='Deliver component weapon or next upgrade level',kind='call',function='GrantAlphaCatalogueItem',x=1800,y=2400),
  dict(id='Alpha delivery result',kind='branch',x=2200,y=2400),
  dict(id='Preserved Matthew transaction',kind='comment',text='Keep original affordability, spend, delivery-result, refund, ownership and purchase-result nodes. Alpha only validates a request and supplies delivery success. Each upgrade level is a normal catalogue row.',x=700,y=2800,w=2100,h=150),
 ],links=[[previous['node'],previous['other_pin'],'Choose Alpha or original delivery','execute'],['Alpha catalogue delivery enabled','AlphaPurchases','Choose Alpha or original delivery','Condition'],['Choose Alpha or original delivery','then','Deliver component weapon or next upgrade level','execute'],['Choose Alpha or original delivery','else',delivery['id'],'execute'],[entry['id'],'ItemId','Deliver component weapon or next upgrade level','ItemId'],['Deliver component weapon or next upgrade level','then','Alpha delivery result','execute'],['Deliver component weapon or next upgrade level','Success','Alpha delivery result','Condition']]+[
  ['Alpha delivery result',edge['pin'],edge['node'],edge['other_pin']]
  for edge in nodes[following['node']]['edges'] if edge['direction']=='out' and edge['pin'] in ['then','else']])

 for bp,original in originals.items():
  after=run('inspect',bp)
  for old in original['graphs']:
   new=next(g for g in after['graphs'] if g['name']==old['name'])
   assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in new['nodes']}),(bp,old['name'])
 for bp in [PLAYER,WALLET]:save(bp)
 (ROOT/'Saved/Alpha/shop-transaction-authoring.json').write_text(json.dumps(dict(original_player_wallet_nodes_retained=True,original_spend_refund_ownership_nodes_retained=True,catalogue_rows=rows,source_table_unchanged=True,runtime_acceptance='pending'),indent=2))
main()

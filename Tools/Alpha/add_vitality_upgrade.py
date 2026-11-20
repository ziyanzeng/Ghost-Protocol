"""Append Vitality to Matthew's existing catalogue/transaction/UMG contract.

Additive player state and tick healing; all existing purchase/refund nodes and
widget designer nodes remain. Reprice all categories from named Decimal rules.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,signature,param,SYS,MATH
from blueprint_patches import prefix,append,after_node,inspect_graph,preserve,save
from rules import UPGRADES,PRICE_GROWTH,price
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';WALLET='/Game/GroupC/Core/BP_PlayerState'
D='/Game/GroupB/Waves/BP_WaveDirector';TABLE='/Game/GroupC/Data/DT_AlphaShopItems'
before={a:run('inspect',a) for a in [P,WALLET]}
assert 'UpdateAlphaVitality' not in [g['name'] for g in before[P]['graphs']],'Already migrated.'
for name,typ,value in [('VitalityLevel','int',0),('AlphaRegenPerSecond','float',0)]:
    run('var',P,name=name,type=typ,default=str(value),category='Alpha | Vitality')
signature(P,'ResetAlphaVitality');signature(P,'RecalculateAlphaVitality');signature(P,'UpdateAlphaVitality',[param('DeltaSeconds')])
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
g=Graph(P,'ResetAlphaVitality');g.set('VitalityLevel',0);g.set('AlphaRegenPerSecond',0);g.set('AlphaRecoilMultiplier',1);g.build()
g=Graph(P,'RecalculateAlphaVitality')
level=g.pure(MATH,'Clamp',Value=g.get('VitalityLevel'),Min=0,Max=5)
g.set('AlphaRecoilMultiplier',g.op('Subtract_DoubleDouble',1,g.op('Multiply_DoubleDouble',level,.08)))
g.set('AlphaRegenPerSecond',level)
g.node('comment',text='Derive from level each time: recoil multiplier = 1 - 0.08 * level; regeneration = level HP/s. Cap 5 gives 60 percent recoil and 5 HP/s. Recalculation never stacks bonuses or grants immediate healing.',x=-400,y=-440,w=2400,h=150);g.build()
g=Graph(P,'UpdateAlphaVitality');director=g.get('AlphaDirector')
alive=both(g,g.get('AlphaRunActive'),both(g,g.op('Greater_DoubleDouble',g.get('Current HP'),0),g.op('Greater_IntInt',g.get('VitalityLevel'),0)))
def active():
    def heal():
        gain=g.op('Multiply_DoubleDouble',g.get('AlphaRegenPerSecond'),g.pure(MATH,'FMax',A=g.inp('DeltaSeconds'),B=0))
        g.set('Current HP',g.pure(MATH,'FMin',A=g.get('Max HP'),B=g.op('Add_DoubleDouble',g.get('Current HP'),gain)))
    g.if_(g.get('Running',director,cls(D)),heal)
g.if_(both(g,alive,g.valid(director)),active)
g.node('comment',text='Game-time regeneration during a living active run, including breaks and shopping. Ordinary pause freezes Tick. Clamp at maximum HP; never revive a dead player or heal a stopped run. Independent of kill-heal rewards and weapon ownership.',x=-400,y=-440,w=2400,h=150);g.build()
prefix(P,'InitializeAlphaRun',lambda g:g.call('ResetAlphaVitality'))
append(P,'RecalculateAlphaAttributes',lambda g:g.call('RecalculateAlphaVitality'))
tick=next(n for n in inspect_graph(P,'EventGraph')['nodes'] if n['title']=='Event Tick')
update=next(n for n in inspect_graph(P,'EventGraph')['nodes'] if n.get('function')=='UpdateAlphaRecoil')
after_node(P,'EventGraph',update,lambda g:g.call('UpdateAlphaVitality',DeltaSeconds=Pin(tick['id'],'DeltaSeconds')))

# Extend the level lookup's return wire without replacing its original eight selectors.
original=inspect_graph(P,'GetAlphaUpgradeLevel');result=next(n for n in original['nodes'] if n['node_class']=='K2Node_FunctionResult')
edge=next(e for e in result['edges'] if e['direction']=='in' and e['pin']=='Level')
g=Graph(P,'GetAlphaUpgradeLevel');g.tail=[]
selected=g.pure(MATH,'SelectInt',A=g.get('VitalityLevel'),B=Pin(edge['node'],edge['other_pin']),bPickA=eq(g,g.inp('Index'),8))
g.links.append([selected.node,selected.name,result['id'],'Level']);g.build(clear=False)

# Handle only the new ninth attribute before the original eight upgrade paths.
original=inspect_graph(P,'ApplyAlphaUpgrade');entry=next(n for n in original['nodes'] if n['node_class']=='K2Node_FunctionEntry')
edges=[e for e in entry['edges'] if e['direction']=='out' and e['pin']=='then']
g=Graph(P,'ApplyAlphaUpgrade');g.tail=[Pin(entry['id'],'then')]
branch=g.exec(g.bind(g.node('branch'),{'Condition':eq(g,g.inp('Index'),8)}));g.tail=[branch.out('then')]
g.set('AlphaUpgradeApplied',False)
target=g.inp('TargetLevel')
allowed=both(g,g.get('AlphaRunActive'),both(g,g.op('Greater_DoubleDouble',g.get('Current HP'),0),both(g,eq(g,target,g.op('Add_IntInt',g.get('VitalityLevel'),1)),g.op('LessEqual_IntInt',target,5))))
g.if_(allowed,lambda:(g.set('VitalityLevel',target),g.set('AlphaUpgradeApplied',True),g.call('RecalculateAlphaAttributes')))
g.ret(Applied=g.get('AlphaUpgradeApplied'));g.tail=[branch.out('else')]
g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges];g.build(clear=False)

table=u.load_asset(TABLE);old_rows=json.loads(u.DataTableFunctionLibrary.export_data_table_to_json_string(table))
lookup={r['Name']:r for r in old_rows};assert not any(n.startswith('Vitality_') for n in lookup)
rows=[dict(lookup['Rifle'])];kinds=[-1];levels=[0];offsets=[];changes=[]
for index,(name,label,base,cap,step) in enumerate(UPGRADES):
    offsets.append(len(rows))
    for level in range(1,cap+1):
        ident=f'{name}_L{level:02}'
        if name=='Vitality':
            row=dict(Name=ident,DisplayName=f'{label} | Level {level}/{cap}',Description=f'Recoil: {100-8*(level-1)}% -> {100-8*level}% of base. Regeneration: {level-1} -> {level} HP/s.',Cost=0,Enabled=True,WeaponClass='None')
        else:row=dict(lookup[ident])
        previous=row['Cost'];row['Cost']=price(base,level-1,name)
        changes.append(dict(item=ident,previous=previous if name!='Vitality' else None,current=row['Cost']))
        rows.append(row);kinds.append(index);levels.append(level)
assert len(rows)==52
assert u.DataTableFunctionLibrary.fill_data_table_from_json_string(table,json.dumps(rows),table.get_editor_property('row_struct'))
props={name:'('+','.join(map(str,values))+')' for name,values in [
 ('AlphaItemIds',[r['Name'] for r in rows]),('AlphaItemKinds',kinds),('AlphaItemLevels',levels),('AlphaUpgradeOffsets',offsets),('AlphaUpgradeCaps',[r[3] for r in UPGRADES])]}
run('defaults',WALLET,props=props);save(TABLE)
report=preserve(before)
(ROOT/'Saved/Alpha/vitality-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,original_row_ids_retained=all(n in {r['Name'] for r in rows} for n in lookup),source_widget_graphs_unchanged=True,catalogue_rows=len(rows),display_categories=10,price_growth=PRICE_GROWTH,prices=changes,compilation=report),indent=2))

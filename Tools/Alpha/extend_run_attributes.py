"""Add readable run attributes and one confirmed-kill settlement path.

Uses Michael's component inventory and Matthew's currency wallet. Existing
Blueprint nodes and public death/weapon functions remain intact.
"""
import json
from pathlib import Path
import sys
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,param,signature,ACT,CHAR,PAWN,GAME,SYS,MATH,ARRAY
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
D='/Game/GroupB/Waves/BP_WaveDirector';WALLET='/Game/GroupC/Core/BP_PlayerState'
GM='/Game/Variant_Shooter/Blueprints/BP_ShooterGameMode';ALPHA_GM='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaGameMode'
MOVE='/Script/Engine.CharacterMovementComponent';CTRL='/Script/Engine.Controller';MAP='/Script/Engine.BlueprintMapLibrary'
LEVELS=['DamageLevel','HealthLevel','SpeedLevel','FireRateLevel','ReloadLevel','HealLevel','BounceLevel','PierceLevel','VitalityLevel']
def var(bp,name,typ='float',value=0,subtype='',container=''):
 run('var',bp,name=name,type=typ,default=str(value),subtype=subtype,container=container,category='Alpha | Run Attributes')
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def graph(bp,name):return next(g for g in run('inspect',bp)['graphs'] if g['name']==name)
def save(bp):
 p=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset')
 if p.exists():p.chmod(p.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False),bp

def main():
 before={bp:run('inspect',bp) for bp in [P,D]}
 assert 'InitializeAlphaRun' not in [g['name'] for g in before[P]['graphs']], 'Already migrated; preserve manual edits.'
 for n in LEVELS:var(P,n,'int',0)
 for n in ['AlphaRunActive','AlphaSprinting']:var(P,n,'bool','false')
 for n,v in [('AlphaBaseHealth',500),('AlphaBaseWalkSpeed',600),('AlphaSprintMultiplier',1.5)]:var(P,n,'float',v)
 var(P,'AlphaDirector','object','None',cls(D))
 for fn in ['InitializeAlphaRun','RecalculateAlphaAttributes','ApplyAlphaWeaponStats','SupplyCarriedWeapons','HealFromConfirmedKill','UpdateAlphaMovement']:signature(P,fn)
 signature(P,'SetAlphaSprinting',[param('Enabled','bool')])
 var(D,'AlphaWallet','object','None',cls(WALLET));var(D,'RewardedEnemyIds','int','',container='array');var(D,'RewardRunId','int',0)
 var(D,'KillRewards','int','(30,35,60,45)',container='array')
 signature(D,'SettleAlphaKill',[param('RunNumber','int'),param('Number','int'),param('EnemyKind','int'),param('Killer','object',CTRL)])

 g=Graph(P,'InitializeAlphaRun')
 g.set('AlphaBaseWalkSpeed',g.get('MaxWalkSpeed',g.get('CharacterMovement',owner=CHAR),MOVE))
 for n in LEVELS:g.set(n,0)
 g.set('AlphaRunActive',True);g.set('AlphaSprinting',False);g.set('Max HP',g.get('AlphaBaseHealth'));g.set('Current HP',g.get('AlphaBaseHealth'))
 g.call('RecalculateAlphaAttributes');g.build()
 g=Graph(P,'RecalculateAlphaAttributes')
 def recalculate():
  max_hp=g.op('Multiply_DoubleDouble',g.get('AlphaBaseHealth'),g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',g.get('HealthLevel'),.2)))
  g.set('Max HP',max_hp);g.set('Current HP',g.pure(MATH,'FMin',A=g.get('Current HP'),B=g.get('Max HP')))
  g.call('UpdateAlphaMovement');g.call('ApplyAlphaWeaponStats')
 g.if_(g.get('AlphaRunActive'),recalculate);g.build()
 g=Graph(P,'UpdateAlphaMovement')
 def movement():
  speed=g.op('Multiply_DoubleDouble',g.get('AlphaBaseWalkSpeed'),g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',g.get('SpeedLevel'),.05)))
  speed=g.op('Multiply_DoubleDouble',speed,g.pure(MATH,'SelectFloat',A=g.get('AlphaSprintMultiplier'),B=1,bPickA=g.get('AlphaSprinting')))
  g.set('MaxWalkSpeed',speed,g.get('CharacterMovement',owner=CHAR),MOVE)
 g.if_(g.get('AlphaRunActive'),movement);g.build()
 g=Graph(P,'SetAlphaSprinting');g.set('AlphaSprinting',g.inp('Enabled'));g.call('UpdateAlphaMovement');g.build()
 g=Graph(P,'ApplyAlphaWeaponStats')
 def apply():
  values=g.do(MAP,'Map_Values',TargetMap=g.get('_Weapons')).out('Values')
  def one(weapon,i):
   def valid():
    for target,level,step in [('Damage Multiplier','DamageLevel',.12),('Fire Rate Multiplier','FireRateLevel',.1),('Reload Speed Multiplier','ReloadLevel',.15)]:
     g.set(target,g.op('Add_DoubleDouble',1,g.op('Multiply_DoubleDouble',g.get(level),step)),weapon,cls(W))
   g.if_(g.valid(weapon),valid)
  g.each(values,one)
 g.if_(g.get('AlphaRunActive'),apply);g.build()
 g=Graph(P,'SupplyCarriedWeapons')
 values=g.do(MAP,'Map_Values',TargetMap=g.get('_Weapons')).out('Values')
 g.each(values,lambda weapon,i:g.if_(g.valid(weapon),lambda:g.call('AddReserveAmmo',weapon,cls(W),Amount=10)));g.build()
 g=Graph(P,'HealFromConfirmedKill')
 def heal():
  gain=g.op('Multiply_DoubleDouble',g.get('Max HP'),g.op('Multiply_DoubleDouble',g.get('HealLevel'),.005))
  g.set('Current HP',g.pure(MATH,'FMin',A=g.get('Max HP'),B=g.op('Add_DoubleDouble',g.get('Current HP'),gain)))
 g.if_(g.op('Greater_DoubleDouble',g.get('Current HP'),0),heal);g.build()

 g=Graph(D,'SettleAlphaKill')
 def validate():
  player=g.cast(g.get('Player'),cls(P))
  alive=both(g,g.get('AlphaRunActive',player,cls(P)),g.op('Greater_DoubleDouble',g.get('Current HP',player,cls(P)),0))
  killer=g.op('EqualEqual_ObjectObject',g.inp('Killer'),g.pure(PAWN,'GetController',self=player))
  runmatch=both(g,eq(g,g.inp('RunNumber'),g.get('RunId')),eq(g,g.inp('RunNumber'),g.get('RewardRunId')))
  kind=both(g,g.op('GreaterEqual_IntInt',g.inp('EnemyKind'),0),g.op('Less_IntInt',g.inp('EnemyKind'),4))
  unseen=g.pure(MATH,'Not_PreBool',A=g.pure(ARRAY,'Array_Contains',TargetArray=g.get('RewardedEnemyIds'),ItemToFind=g.inp('Number')))
  valid_id=both(g,g.op('Greater_IntInt',g.inp('Number'),0),unseen)
  def settle():
   g.do(ARRAY,'Array_AddUnique',TargetArray=g.get('RewardedEnemyIds'),NewItem=g.inp('Number'))
   reward=g.pure(ARRAY,'Array_Get',TargetArray=g.get('KillRewards'),Index=g.inp('EnemyKind')).out('Item')
   g.call('AddCurrency',g.get('AlphaWallet'),cls(WALLET),Amount=reward)
   g.call('SupplyCarriedWeapons',player,cls(P));g.call('HealFromConfirmedKill',player,cls(P))
  g.if_(both(g,alive,both(g,killer,both(g,runmatch,both(g,kind,valid_id)))),settle)
 ready=both(g,g.get('AlphaStages'),both(g,g.get('Running'),both(g,g.valid(g.get('Player')),g.valid(g.get('AlphaWallet')))))
 g.if_(ready,validate)
 g.node('comment',text='Called only after the original ReportEnemyDeath authentication and active-list removal. Record the current-run enemy ID before currency, all-carried reserve and healing. No reward for destruction/cleanup, stale IDs, stopped runs or dead players.',x=-400,y=-420,w=2400,h=150);g.build()

 # Append settlement after the original unique death notification, retaining it.
 current=graph(D,'ReportEnemyDeath');notice=next(n for n in current['nodes'] if n['title']=='Call On Enemy Died')
 entry=next(n for n in current['nodes'] if n['node_class']=='K2Node_FunctionEntry')
 links=[[notice['id'],'then','Settle confirmed Alpha kill','execute']]
 for name in ['Number','EnemyKind','Killer']:links.append([entry['id'],name,'Settle confirmed Alpha kill',name])
 links.append([entry['id'],'EnemyRun','Settle confirmed Alpha kill','RunNumber'])
 run('graph',D,graph='ReportEnemyDeath',clear=False,nodes=[dict(id='Settle confirmed Alpha kill',kind='call',function='SettleAlphaKill',x=2400,y=2500)],links=links)
 # Reset ledger at stage one only, after StartRun has incremented the run ID.
 current=graph(D,'StartAlphaStage');first=next(n for n in current['nodes'] if n.get('function')=='PrepareAlphaBatch')
 incoming=next(e for e in first['edges'] if e['pin']=='execute' and e['direction']=='in')
 signature(D,'InitializeAlphaRewardLedger');g=Graph(D,'InitializeAlphaRewardLedger')
 def reset():g.do(ARRAY,'Array_Clear',TargetArray=g.get('RewardedEnemyIds'));g.set('RewardRunId',g.get('RunId'))
 g.if_(eq(g,g.get('WaveIndex'),1),reset);g.build()
 run('graph',D,graph='StartAlphaStage',clear=False,nodes=[dict(id='Initialize run reward ledger once',kind='call',function='InitializeAlphaRewardLedger',x=1200,y=1800)],links=[[incoming['node'],incoming['other_pin'],'Initialize run reward ledger once','execute'],['Initialize run reward ledger once','then',first['id'],'execute']])
 # New purchases inherit the existing run's attributes; changing equipment is
 # otherwise the source SpawnWeaponPickup function's responsibility.
 current=graph(P,'GrantComponentWeapon');grant=next(n for n in current['nodes'] if n.get('function')=='SpawnWeaponPickup')
 following=next(e for e in grant['edges'] if e['pin']=='then' and e['direction']=='out')
 run('graph',P,graph='GrantComponentWeapon',clear=False,nodes=[dict(id='Apply current attributes to carried guns',kind='call',function='ApplyAlphaWeaponStats',x=1200,y=900)],links=[[grant['id'],'then','Apply current attributes to carried guns','execute'],['Apply current attributes to carried guns','then',following['node'],following['other_pin']]])
 run('graph',P,graph='EventGraph',clear=False,nodes=[dict(id='Alpha sprint key',kind='key',key='LeftShift',x=-6000,y=6500),dict(id='Start Alpha sprint',kind='call',function='SetAlphaSprinting',defaults={'Enabled':'true'},x=-5500,y=6500),dict(id='End Alpha sprint',kind='call',function='SetAlphaSprinting',defaults={'Enabled':'false'},x=-5500,y=6800)],links=[['Alpha sprint key','Pressed','Start Alpha sprint','execute'],['Alpha sprint key','Released','End Alpha sprint','execute']])
 run('create',ALPHA_GM,parent=cls(GM));run('defaults',ALPHA_GM,props={'PlayerStateClass':cls(WALLET)})
 report=[]
 for bp,original in before.items():
  after=run('inspect',bp)
  for old in original['graphs']:
   new=next(g for g in after['graphs'] if g['name']==old['name'])
   assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in new['nodes']}),(bp,old['name'])
  report.append(dict(asset=bp,original_nodes_retained=True))
 for bp in [P,D,ALPHA_GM]:save(bp)
 (ROOT/'Saved/Alpha/run-attributes-authoring.json').write_text(json.dumps(report,indent=2))
main()

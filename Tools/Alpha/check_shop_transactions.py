"""Exercise the preserved wallet transaction against the Alpha catalogue in PIE.

Fixture currency is explicit. This verifies transaction boundaries and growth;
it is not a normal-economy playthrough or a visual shop acceptance test.
"""
import json,sys,time,traceback
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from rules import UPGRADES,price
OUT=ROOT/'Saved/Alpha/shop-transaction-checks.json';OUT.unlink(missing_ok=True)
class ShopTransactionCheck:
 def __init__(self):
  self.started=time.time();self.results=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);self.actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.settings=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
  self.previous_mode=self.settings.get_editor_property('default_game_mode')
  self.settings.set_editor_property('default_game_mode',unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/Alpha/Tests/BP_AlphaMechanicsTestGameMode.BP_AlphaMechanicsTestGameMode_C'))
  self.kind=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
  self.fixture=self.actors.spawn_actor_from_class(self.kind,unreal.Vector());self.fixture.set_actor_label('TemporaryShopTransactionFixture')
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def balance(self):return self.wallet.get_editor_property('Balance')
 def owned(self):return {str(v) for v in self.wallet.get_editor_property('OwnedItemsIds')}
 def buy(self,name):return str(self.wallet.call_method('TryBuyItem',(unreal.Name(name),)))
 def level(self,index):return self.p.call_method('GetAlphaUpgradeLevel',(index,))
 def cleanup(self):
  self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
  self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
 def finish_cleanup(self,dt):
  if unreal.EditorLevelLibrary.get_game_world():return
  self.actors.destroy_actor(self.fixture);self.settings.set_editor_property('default_game_mode',self.previous_mode)
  unreal.unregister_slate_post_tick_callback(self.cleanup_handle)
 def tick(self,dt):
  try:
   if time.time()-self.started>40:raise TimeoutError('Shop transaction fixture timed out')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world or unreal.GameplayStatics.get_time_seconds(world)<1:return
   self.p=unreal.GameplayStatics.get_player_pawn(world,0);self.pc=unreal.GameplayStatics.get_player_controller(world,0)
   self.d=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,self.kind) if a.get_name()==self.fixture.get_name())
   self.wallet=self.pc.player_state;self.wallet.call_method('ResetWallet');self.p.call_method('InitializeAlphaRun')
   self.d.set_editor_property('Player',self.p);self.d.set_editor_property('Running',True);self.d.set_editor_property('Phase',2)
   self.p.set_editor_property('AlphaDirector',self.d)
   self.wallet.set_editor_property('AlphaPurchases',True)
   self.wallet.set_editor_property('Catalogue',unreal.load_asset('/Game/GroupC/Data/DT_AlphaShopItems'))
   pistol=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C')
   self.p.call_method('GrantComponentWeapon',(pistol,));self.pistol=self.p.get_editor_property('Active Weapon Component')
   result=self.buy('Rifle');self.check('zero balance refuses rifle without ownership',self.balance()==0 and not self.owned(),result)
   self.wallet.call_method('AddCurrency',(149,));result=self.buy('Rifle')
   self.check('149 tokens cannot buy the 150-token rifle',self.balance()==149 and not self.owned(),result)
   self.wallet.call_method('AddCurrency',(1,))
   rifle_class=self.wallet.get_editor_property('AlphaRifleClass');self.wallet.set_editor_property('AlphaRifleClass',None)
   result=self.buy('Rifle');self.check('delivery failure refunds all 150 tokens and records no ownership',self.balance()==150 and not self.owned(),result)
   self.wallet.set_editor_property('AlphaRifleClass',rifle_class)
   result=self.buy('MissingItem');self.check('unknown item cannot debit currency',self.balance()==150 and not self.owned(),result)
   result=self.buy('Damage_L02');self.check('skipping an upgrade level is refused',self.balance()==150 and self.level(0)==0,result)
   self.d.set_editor_property('Phase',1);result=self.buy('Rifle')
   self.check('combat purchase is refused',self.balance()==150 and not self.owned(),result)
   self.d.set_editor_property('Phase',2)
   result=self.buy('Damage_L01');self.check('first damage upgrade debits exact catalogue price',self.balance()==150-price(UPGRADES[0][2],0,'Damage') and self.level(0)==1 and self.owned()=={'Damage_L01'},result)
   self.check('existing pistol receives damage growth',abs(self.pistol.get_editor_property('Damage Multiplier')-1.12)<.001,self.pistol.get_editor_property('Damage Multiplier'))
   self.wallet.call_method('AddCurrency',(price(UPGRADES[0][2],0,'Damage'),));result=self.buy('Rifle');self.rifle=self.p.get_editor_property('Active Weapon Component')
   self.check('successful purchase delivers Michael component rifle and records ownership',self.balance()==0 and 'Rifle' in self.owned() and self.rifle.get_class()==rifle_class,result)
   self.check('newly purchased rifle inherits growth and starts with 40 plus 400',abs(self.rifle.get_editor_property('Damage Multiplier')-1.12)<.001 and self.rifle.get_editor_property('Magazine Ammo')==40 and self.rifle.get_editor_property('Reserve Ammo')==400)
   result=self.buy('Rifle');self.check('duplicate rifle cannot charge or replace its component',self.balance()==0 and self.p.get_editor_property('Active Weapon Component')==self.rifle,result)
   self.wallet.call_method('AddCurrency',(100000,))
   unreal.GameplayStatics.apply_damage(self.p,150,self.pc,self.p,None)
   result=self.buy('Health_L01');self.check('health purchase raises maximum and current by exactly one hundred',self.p.get_editor_property('Max HP')==600 and self.p.get_editor_property('Current HP')==450,result)
   rows=json.loads(unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset('/Game/GroupC/Data/DT_AlphaShopItems')))
   costs={r['Name']:r['Cost'] for r in rows}
   for index,(name,label,base,cap,step) in enumerate(UPGRADES):
    for level in range(self.level(index)+1,cap+1):
     row=f'{name}_L{level:02}';before=self.balance();result=self.buy(row)
     self.check(f'{row} applies once at the approved escalating price',self.level(index)==level and before-self.balance()==price(base,level-1,name)==costs[row] and row in self.owned(),dict(result=result,level=self.level(index),cost=before-self.balance()))
    before=self.balance();result=self.buy(f'{name}_L{cap:02}')
    self.check(f'{name} cap and repeat ownership prevent another charge',self.level(index)==cap and self.balance()==before,result)
    applied=self.p.call_method('ApplyAlphaUpgrade',(index,cap+1))
    self.check(f'{name} direct delivery also enforces the cap',not applied and self.level(index)==cap)
   self.check('all nine upgrade categories coexist',list(map(self.level,range(len(UPGRADES))))==[u[3] for u in UPGRADES],list(map(self.level,range(len(UPGRADES)))))
   before=[self.p.get_editor_property('Current HP'),self.rifle.get_editor_property('Damage Multiplier'),self.rifle.get_editor_property('Fire Rate Multiplier'),self.rifle.get_editor_property('Reload Speed Multiplier')]
   self.p.call_method('RecalculateAlphaAttributes');self.p.call_method('RecalculateAlphaAttributes')
   after=[self.p.get_editor_property('Current HP'),self.rifle.get_editor_property('Damage Multiplier'),self.rifle.get_editor_property('Fire Rate Multiplier'),self.rifle.get_editor_property('Reload Speed Multiplier')]
   self.check('recalculation cannot compound purchased growth or refill health',before==after,after)
   balance=self.balance();self.d.set_editor_property('Running',False);result=self.buy('Rifle')
   self.check('stopped run cannot purchase',self.balance()==balance,result)
   self.d.set_editor_property('Running',True);unreal.GameplayStatics.apply_damage(self.p,999999,self.pc,self.p,None)
   result=self.buy('Rifle');self.check('dead player cannot purchase or revive',self.balance()==balance and self.p.get_editor_property('Current HP')==0,result)
   self.wallet.call_method('ResetWallet');self.p.call_method('InitializeAlphaRun')
   self.check('reset clears wallet ownership and all growth',self.balance()==0 and not self.owned() and list(map(self.level,range(len(UPGRADES))))==[0]*len(UPGRADES))
   OUT.write_text(json.dumps(dict(passed=True,fixture='Explicit fixture currency; real TryBuyItem spend/delivery/refund/ownership flow; no UI or normal-economy acceptance claimed',results=self.results),indent=2));self.cleanup()
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()
shop_transaction_check=ShopTransactionCheck()

"""Focused real enemy-death, wallet and component-ammunition PIE fixture.

Weapons/levels are explicitly configured; this is not normal economy acceptance.
The source ReportEnemyDeath validates real damage/death events before settlement.
"""
import json
from pathlib import Path
import time,traceback
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/kill-settlement-checks.json';OUT.unlink(missing_ok=True)
class KillSettlementCheck:
 def __init__(self):
  self.started=time.time();self.results=[];self.phase=0;self.due=0;self.spawned=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);self.actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.settings=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
  self.previous_mode=self.settings.get_editor_property('default_game_mode')
  self.settings.set_editor_property('default_game_mode',unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/Alpha/Tests/BP_AlphaMechanicsTestGameMode.BP_AlphaMechanicsTestGameMode_C'))
  self.kind=unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C')
  self.fixture=self.actors.spawn_actor_from_class(self.kind,unreal.Vector());self.fixture.set_actor_label('TemporaryKillSettlementFixture')
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def get(self,name):return self.d.get_editor_property(name)
 def set(self,name,value):self.d.set_editor_property(name,value)
 def ammo(self,w):return [w.get_editor_property('Magazine Ammo'),w.get_editor_property('Reserve Ammo')]
 def balance(self):return self.wallet.get_editor_property('Balance')
 def enemy(self,kind=0):
  enemy=self.d.call_method('SpawnKind',(kind,unreal.Vector(-540+len(self.spawned)%4*360,950,110)))
  assert enemy,'Spawn failed'
  self.spawned.append(enemy);return enemy
 def kill(self,enemy):
  unreal.GameplayStatics.apply_damage(enemy,999999,self.pc,self.p,None)
 def clean_corpses(self):
  for e in self.spawned:
   if unreal.SystemLibrary.is_valid(e):e.destroy_actor()
  self.spawned=[]
 def cleanup(self):
  self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
  self.cleanup_handle=unreal.register_slate_post_tick_callback(self.finish_cleanup)
 def finish_cleanup(self,dt):
  if unreal.EditorLevelLibrary.get_game_world():return
  self.actors.destroy_actor(self.fixture)
  self.settings.set_editor_property('default_game_mode',self.previous_mode)
  unreal.unregister_slate_post_tick_callback(self.cleanup_handle)
 def tick(self,dt):
  try:
   if time.time()-self.started>40:raise TimeoutError('Kill settlement fixture timed out')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world or unreal.GameplayStatics.get_time_seconds(world)<max(self.due,1):return
   if self.phase==0:
    self.p=unreal.GameplayStatics.get_player_pawn(world,0);self.pc=unreal.GameplayStatics.get_player_controller(world,0)
    self.d=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,self.kind) if a.get_name()==self.fixture.get_name())
    self.wallet=self.pc.player_state;self.wallet.call_method('ResetWallet')
    self.p.call_method('InitializeAlphaRun');self.set('Player',self.p);self.set('AlphaWallet',self.wallet)
    self.set('Running',True);self.set('RunId',123);self.set('RewardRunId',123);self.set('WaveIndex',1)
    self.pistol_class=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C')
    self.rifle_class=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_KA47_X.BP_KA47_X_C')
    self.p.call_method('GrantComponentWeapon',(self.pistol_class,));self.pistol=self.p.get_editor_property('Active Weapon Component')
    self.check('initial health and wallet',self.p.get_editor_property('Current HP')==500 and self.balance()==0,[self.p.get_editor_property('Current HP'),self.balance()])
    enemy=self.enemy();self.kill(enemy)
    self.check('one real Basic kill supplies pistol reserve and currency',self.ammo(self.pistol)==[18,190] and self.balance()==30,[self.ammo(self.pistol),self.balance()])
    self.d.call_method('ReportEnemyDeath',(enemy,self.pc,123,enemy.get_editor_property('EnemyId'),0));self.kill(enemy)
    self.check('duplicate notification and corpse damage give no second reward',self.ammo(self.pistol)==[18,190] and self.balance()==30,[self.ammo(self.pistol),self.balance()])
    self.p.set_editor_property('DamageLevel',3);self.p.set_editor_property('FireRateLevel',2);self.p.set_editor_property('ReloadLevel',2);self.p.set_editor_property('SpeedLevel',2);self.p.set_editor_property('HealthLevel',2);self.p.set_editor_property('HealLevel',4)
    self.p.call_method('RecalculateAlphaAttributes');self.p.call_method('RecalculateAlphaAttributes')
    self.check('recalculation does not compound or heal',self.p.get_editor_property('Max HP')==700 and self.p.get_editor_property('Current HP')==500 and abs(self.pistol.get_editor_property('Damage Multiplier')-1.36)<.001,[self.p.get_editor_property('Max HP'),self.p.get_editor_property('Current HP'),self.pistol.get_editor_property('Damage Multiplier')])
    self.p.call_method('GrantComponentWeapon',(self.rifle_class,));self.rifle=self.p.get_editor_property('Active Weapon Component')
    self.check('new rifle has initial ammo without past kill credit',self.ammo(self.rifle)==[40,400],self.ammo(self.rifle))
    self.check('new rifle inherits current run attributes',abs(self.rifle.get_editor_property('Damage Multiplier')-1.36)<.001 and abs(self.rifle.get_editor_property('Fire Rate Multiplier')-1.2)<.001 and abs(self.rifle.get_editor_property('Reload Speed Multiplier')-1.3)<.001,[self.rifle.get_editor_property(n) for n in ['Damage Multiplier','Fire Rate Multiplier','Reload Speed Multiplier']])
    for _ in range(20):self.p.call_method('HealFromConfirmedKill')
    unreal.GameplayStatics.apply_damage(self.p,5,self.pc,self.p,None);self.kill(self.enemy(1))
    self.check('both carried weapons receive ten reserve each',self.ammo(self.pistol)==[18,200] and self.ammo(self.rifle)==[40,410],[self.ammo(self.pistol),self.ammo(self.rifle)])
    self.check('Fast reward and heal cap',self.balance()==65 and self.p.get_editor_property('Current HP')==700,[self.balance(),self.p.get_editor_property('Current HP')])
    unreal.GameplayStatics.apply_damage(self.p,100,self.pc,self.p,None)
    self.check('normal damage leaves player alive at six hundred',self.p.get_editor_property('Current HP')==600,self.p.get_editor_property('Current HP'))
    self.rifle.call_method('TryFire');self.rifle.call_method('BeginReload')
    self.check('reload starts before enemy death',self.rifle.get_editor_property('Reloading'),{n:self.rifle.get_editor_property(n) for n in ['Reloading','Magazine Ammo','Magazine Capacity','Reserve Ammo','Base Reload Seconds','Reload Speed Multiplier']})
    sniper=self.enemy(3);self.kill(sniper)
    self.check('Sniper death authenticated',sniper.get_editor_property('Dead'),dict(dead=sniper.get_editor_property('Dead'),health=sniper.get_editor_property('Health'),stopped=sniper.get_editor_property('Stopped'),active=sniper.get_editor_property('CombatActive'),notifications=self.get('DeathNotifications')))
    self.check('kill during reload enters reserve only',self.ammo(self.rifle)==[39,420] and self.rifle.get_editor_property('Reloading'),[self.ammo(self.rifle),self.rifle.get_editor_property('Reloading')])
    self.check('heal amount follows current max health',abs(self.p.get_editor_property('Current HP')-614)<.001,self.p.get_editor_property('Current HP'))
    self.phase=1;self.due=unreal.GameplayStatics.get_time_seconds(world)+1.8
   elif self.phase==1:
    self.check('reload uses reserve added during reload',self.ammo(self.rifle)==[40,419],self.ammo(self.rifle))
    self.clean_corpses();before=[self.balance(),self.ammo(self.pistol),self.ammo(self.rifle),self.p.get_editor_property('Current HP')]
    enemy=self.enemy(2);enemy.destroy_actor();self.set('ActiveEnemies',[])
    self.check('actor cleanup grants no reward',before==[self.balance(),self.ammo(self.pistol),self.ammo(self.rifle),self.p.get_editor_property('Current HP')],before)
    self.clean_corpses();enemy=self.enemy();self.set('Running',False);self.kill(enemy)
    self.check('stopped run grants no reward',before==[self.balance(),self.ammo(self.pistol),self.ammo(self.rifle),self.p.get_editor_property('Current HP')],before)
    self.set('ActiveEnemies',[]);self.clean_corpses();self.set('Running',True)
    enemy=self.enemy();unreal.GameplayStatics.apply_damage(self.p,999999,self.pc,enemy,None);self.kill(enemy)
    self.check('dead player receives neither ammo nor currency nor revival',self.balance()==before[0] and self.ammo(self.pistol)==before[1] and self.ammo(self.rifle)==before[2] and self.p.get_editor_property('Current HP')==0,[self.balance(),self.ammo(self.pistol),self.ammo(self.rifle),self.p.get_editor_property('Current HP')])
    base=self.p.get_editor_property('AlphaBaseWalkSpeed')
    self.p.call_method('InitializeAlphaRun')
    self.check('attribute reset restores immutable walking base',abs(self.p.character_movement.max_walk_speed-base)<.001 and self.p.get_editor_property('AlphaBaseWalkSpeed')==base,[self.p.character_movement.max_walk_speed,base])
    self.check('attribute reset removes gun growth without refilling ammo',self.rifle.get_editor_property('Damage Multiplier')==1 and self.ammo(self.rifle)==before[2],[self.rifle.get_editor_property('Damage Multiplier'),self.ammo(self.rifle)])
    self.d.call_method('ResetRun')
    self.check('reset clears the reward ledger',self.get('RewardRunId')==0 and len(self.get('RewardedEnemyIds'))==0,[self.get('RewardRunId'),list(self.get('RewardedEnemyIds'))])
    self.d.call_method('StartRun',(self.p,))
    self.check('new run records its new identity',self.get('RunId')==124 and self.get('RewardRunId')==124,[self.get('RunId'),self.get('RewardRunId')])
    self.d.call_method('SettleAlphaKill',(123,1,0,self.pc))
    self.check('old run identity cannot grant rewards',self.balance()==before[0] and self.ammo(self.rifle)==before[2],[self.balance(),self.ammo(self.rifle)])
    self.kill(self.enemy())
    self.check('new run may reward enemy one again',self.balance()==before[0]+30 and self.ammo(self.rifle)==[40,before[2][1]+10],[self.balance(),self.ammo(self.rifle)])
    before_balance=self.balance();before_ammo=self.ammo(self.rifle)
    other=self.enemy();unreal.GameplayStatics.apply_damage(other,999999,None,self.p,None)
    self.check('unattributed death does not reward player',self.balance()==before_balance and self.ammo(self.rifle)==before_ammo,[self.balance(),self.ammo(self.rifle)])
    OUT.write_text(json.dumps(dict(passed=True,fixture='Explicit equipment/upgrade setup; actual source enemy death and wallet/ammo/heal settlement; not normal economy playthrough',results=self.results),indent=2));self.cleanup()
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()
kill_settlement_check=KillSettlementCheck()

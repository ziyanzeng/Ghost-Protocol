"""Exercise formal lifecycle using input keys and explicit fixture damage.

Stage one is cleared with marked test damage to reach its shop. An explicit
250-token grant tests PR5's unlock independently of the earned rifle purchase.
This is flow/input acceptance, not normal combat acceptance.
"""
import json,time,traceback
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/alpha-flow-checks.json';OUT.unlink(missing_ok=True)
class AlphaFlowCheck:
 def __init__(self):
  self.started=time.monotonic();self.due=self.started+1;self.actions=None;self.results=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
  assert self.levels.load_level('/Game/FirstPerson/Lvl_AlphaPrototype')
  unreal.GroupBEditorLibrary.run('{"action":"play"}');self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def get(self,obj,name):return obj.get_editor_property(name)
 def input(self,key,event='press'):
  result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))))
  assert not result.get('error'),result
 def tap(self,key):
  self.input(key);yield .12;self.input(key,'release');yield .3
 def ammo(self):return [self.get(self.weapon,n) for n in ['Magazine Ammo','Reserve Ammo']]
 def screenshot(self,name):unreal.SystemLibrary.execute_console_command(self.world,'HighResShot 1 filename='+str(ROOT/'Saved/Alpha'/name),self.pc)
 def cases(self):
  self.check('formal map selects source-derived Alpha controller',self.pc.get_class().get_name()=='BP_AlphaPlayerController_C',self.pc.get_class().get_path_name())
  self.check('title is ready without starting enemies',self.get(self.pc,'AlphaReady') and self.get(self.pc,'FlowState')==0 and not self.get(self.director,'Running'))
  self.check('title retains source gameplay HUD',self.get(self.pc,'AlphaHUD').get_class().get_name()=='WBP_GameplayHUD_C')
  self.check('formal fresh pawn starts with purchased double jump locked',not self.get(self.player,'DoubleJumpUnlocked'))
  self.check('initial player health and wallet are 500 and zero',[self.get(self.player,'Current HP'),self.get(self.wallet,'Balance')]==[500,0])
  self.check('title blocks pawn firing and movement',self.pc.is_move_input_ignored() and self.pc.is_look_input_ignored())
  self.screenshot('alpha-title.png');yield .5
  yield from self.tap('Enter');yield 1
  self.player=unreal.GameplayStatics.get_player_pawn(self.world,0);self.weapon=self.get(self.player,'Active Weapon Component')
  self.check('Enter begins one stage with five enemies',self.get(self.pc,'FlowState')==1 and self.get(self.director,'WaveIndex')==1 and len(self.get(self.director,'ActiveEnemies'))==5,[self.get(self.pc,'FlowState'),self.get(self.director,'Phase'),len(self.get(self.director,'ActiveEnemies'))])
  self.check('first run starts with pistol only and exact ammunition',len([w for w in self.get(self.player,'_Weapons').values() if unreal.SystemLibrary.is_valid(w)])==1 and self.weapon.get_class().get_name()=='BP_SKM_Pistol_C' and self.ammo()==[18,180],[self.ammo(),str(self.get(self.player,'_Weapons')),self.weapon.get_class().get_name()])
  hud=self.get(self.pc,'AlphaHUD')
  self.check('ported vitals and ammo panels read source values',str(self.get(hud,'AlphaFieldLoaded').get_text())=='18' and str(self.get(hud,'AlphaFieldReserve').get_text())=='180' and str(self.get(hud,'AlphaFieldHitPoints').get_text())==str(int(self.get(self.player,'Current HP'))),[str(self.get(hud,n).get_text()) for n in ['AlphaFieldLoaded','AlphaFieldReserve','AlphaFieldHitPoints']])
  self.check('starting clears movement and look suppression',not self.pc.is_move_input_ignored() and not self.pc.is_look_input_ignored())
  self.input('LeftMouseButton');yield .3;self.input('LeftMouseButton','release')
  self.check('formal source LMB fires pistol',self.ammo()[0]==17,self.ammo())
  yield from self.tap('Escape')
  self.check('Escape pauses through the formal controller',self.get(self.pc,'FlowState')==2 and unreal.GameplayStatics.is_game_paused(self.world))
  pause_time=unreal.GameplayStatics.get_time_seconds(self.world);ammo=self.ammo();self.input('LeftMouseButton');yield .6
  self.check('pause freezes world time and prevents shots',unreal.GameplayStatics.get_time_seconds(self.world)==pause_time and self.ammo()==ammo)
  self.input('LeftMouseButton','release');yield from self.tap('Escape')
  self.check('Escape works while paused and resumes',self.get(self.pc,'FlowState')==1 and not unreal.GameplayStatics.is_game_paused(self.world))
  self.screenshot('alpha-combat-flow.png');yield .2
  for enemy in list(self.get(self.director,'ActiveEnemies')):unreal.GameplayStatics.apply_damage(enemy,999999,self.pc,self.player,None)
  yield .4
  self.check('confirmed fixture kills earn stage-one currency and reserves',self.get(self.wallet,'Balance')==150 and self.ammo()[1]==230,[self.get(self.wallet,'Balance'),self.ammo()])
  self.check('only full stage completion opens the break',self.get(self.director,'Phase')==2 and self.get(self.director,'StageClearEvents')==1)
  yield from self.tap('E')
  self.check('E opens preserved shop during break',self.get(self.pc,'FlowState')==3 and self.get(self.pc,'AlphaShop').is_in_viewport())
  menu=self.get(self.pc,'AlphaShop');preview=str(self.get(menu,'NextStageText').get_text())
  self.check('shop previews actual next-stage composition','NEXT STAGE 2' in preview and '6 Basic' in preview and '2 Fast' in preview,preview)
  remaining=self.get(self.director,'BreakRemaining');ammo=self.ammo();self.input('LeftMouseButton');yield .8
  self.check('shopping freezes stage countdown and pawn firing',self.get(self.director,'BreakRemaining')==remaining and self.ammo()==ammo,[self.get(self.director,'BreakRemaining'),self.ammo()]);self.input('LeftMouseButton','release')
  self.screenshot('alpha-shop-flow.png');yield .3
  self.wallet.call_method('AddCurrency',(250,))
  result=self.wallet.call_method('TryBuyItem',(unreal.Name('DoubleJump'),));yield .1
  self.check('formal shop unlock consumes only fixture funds leaving stage-one rifle earnings',self.get(self.player,'DoubleJumpUnlocked') and self.get(self.wallet,'Balance')==150,str(result))
  result=self.wallet.call_method('TryBuyItem',(unreal.Name('Rifle'),));yield .3
  self.check('stage-one earnings purchase source rifle',self.get(self.wallet,'Balance')==0 and len([w for w in self.get(self.player,'_Weapons').values() if unreal.SystemLibrary.is_valid(w)])==2,[str(result),self.get(self.wallet,'Balance')])
  self.check('shop purchase retains pistol reserve',self.ammo()==ammo,self.ammo())
  # Exercise menu-owned removal observed by the coordinator; actual close-button
  # mouse acceptance is separate from this programmatic lifecycle check.
  menu.remove_from_parent();yield .4
  self.check('source menu removal restores input and countdown ownership',self.get(self.pc,'FlowState')==1 and not self.get(self.director,'AlphaShopOpen') and not self.pc.is_move_input_ignored())
  yield from self.tap('E');yield from self.tap('E')
  self.check('E can reopen and close without duplicate ownership',self.get(self.pc,'FlowState')==1 and not self.get(self.director,'AlphaShopOpen'))
  origin=self.player.get_actor_location();self.player.set_actor_location(origin+unreal.Vector(1100,0,0),False,True)
  yield from self.tap('E')
  self.check('shop opens far from the old terminal',self.get(self.pc,'FlowState')==3,self.get(self.pc,'FlowState'))
  self.input('F');yield 1.4;self.input('F','release')
  self.check('holding F in shop cannot start a stage',self.get(self.director,'WaveIndex')==1,self.get(self.director,'WaveIndex'))
  yield from self.tap('E');self.player.set_actor_location(origin,False,True)
  yield from self.tap('Enter')
  self.check('Enter no longer bypasses ready confirmation',self.get(self.director,'WaveIndex')==1)
  self.input('F');yield .5
  self.check('hold progress is visible before confirmation',0<self.get(self.pc,'AlphaReadyProgress')<1,dict(progress=self.get(self.pc,'AlphaReadyProgress'),armed=self.get(self.pc,'AlphaReadyArmed'),holding=self.get(self.pc,'AlphaReadyHolding'),flow=self.get(self.pc,'FlowState'),phase=self.get(self.director,'Phase'),allowed=self.get(self.pc,'CanOpenSupply')))
  self.input('F','release');yield .25
  self.check('release cancels hold without starting stage',self.get(self.pc,'AlphaReadyProgress')==0 and self.get(self.director,'WaveIndex')==1)
  self.input('F');yield .4;yield from self.tap('Escape')
  self.check('pause cancels partial ready progress',self.get(self.pc,'AlphaReadyProgress')==0 and self.get(self.pc,'FlowState')==2)
  yield from self.tap('Escape');yield .3
  self.check('held F cannot carry confirmation through pause',self.get(self.director,'WaveIndex')==1 and self.get(self.pc,'AlphaReadyProgress')==0)
  self.input('F','release');yield .25
  self.input('F');yield 1.5;self.input('F','release');yield .8
  self.check('full F hold starts stage two without resetting inventory',self.get(self.director,'WaveIndex')==2 and len([w for w in self.get(self.player,'_Weapons').values() if unreal.SystemLibrary.is_valid(w)])==2)
  self.check('next stage preserves purchased double jump',self.get(self.player,'DoubleJumpUnlocked'))
  old=self.player;controller=self.pc;self.pc.set_deprecated_input_yaw_scale(1.3)
  unreal.GameplayStatics.apply_damage(self.player,999999,None,None,None);yield .4
  self.check('death stops run and presents retry instead of automatic respawn',self.get(self.pc,'FlowState')==4 and not self.get(self.director,'Running'))
  self.screenshot('alpha-death-flow.png');yield 5.3
  self.check('source five-second destruction does not auto-respawn',unreal.GameplayStatics.get_player_pawn(self.world,0) is None and self.get(self.pc,'FlowState')==4)
  yield from self.tap('Enter');yield 1
  self.player=unreal.GameplayStatics.get_player_pawn(self.world,0);self.weapon=self.get(self.player,'Active Weapon Component')
  self.check('retry keeps controller and input sensitivity',self.pc==controller and abs(self.pc.get_deprecated_input_yaw_scale()-1.3)<1e-6,self.pc.get_deprecated_input_yaw_scale())
  self.check('retry creates a fresh source pawn with initial ammunition and 500 maximum health',self.player!=old and len([w for w in self.get(self.player,'_Weapons').values() if unreal.SystemLibrary.is_valid(w)])==1 and self.ammo()==[18,180] and self.get(self.player,'Max HP')==500 and 0<self.get(self.player,'Current HP')<=500,[self.ammo(),self.get(self.player,'Current HP')])
  self.check('retry clears old ledger currency growth and enemies',self.get(self.wallet,'Balance')==0 and self.get(self.player,'DamageLevel')==0 and self.get(self.director,'DeathNotifications')==0 and len(self.get(self.director,'ActiveEnemies'))==5 and self.get(self.director,'WaveIndex')==1)
  self.check('death and Enter retry revoke purchased double jump',not self.get(self.player,'DoubleJumpUnlocked') and 'DoubleJump' not in [str(x) for x in self.get(self.wallet,'OwnedItemsIds')])
  OUT.write_text(json.dumps(dict(passed=True,fixture='Actual formal map and input lifecycle; marked damage clears stage one and kills player; 250 fixture tokens purchase double jump; earned stage-one currency buys rifle; not normal combat or mouse UI acceptance',results=self.results),indent=2));self.cleanup()
 def cleanup(self):
  if unreal.EditorLevelLibrary.get_game_world():unreal.GameplayStatics.set_game_paused(unreal.EditorLevelLibrary.get_game_world(),False)
  self.levels.editor_request_end_play();unreal.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>65:raise TimeoutError('Alpha flow fixture exceeded 65 seconds')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world or time.monotonic()<self.due:return
   if self.actions is None:
    self.world=world;self.pc=unreal.GameplayStatics.get_player_controller(world,0);self.player=unreal.GameplayStatics.get_player_pawn(world,0);self.wallet=self.pc.player_state
    self.director=unreal.GameplayStatics.get_actor_of_class(world,unreal.load_class(None,'/Game/GroupB/Waves/BP_AlphaWaveDirector.BP_AlphaWaveDirector_C'));self.actions=self.cases()
   try:self.due=time.monotonic()+next(self.actions)
   except StopIteration:pass
  except Exception:
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2));self.cleanup()
alpha_flow_check=AlphaFlowCheck()

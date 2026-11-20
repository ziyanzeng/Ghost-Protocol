"""Capture the new row in the formal shop with explicit fixture kills/currency.

Keyboard events use the real controller. Programmatic scrolling and purchases
are not native mouse acceptance or a normal-economy playthrough.
"""
import json,time,traceback
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Alpha/vitality-shop-preview.json'
class VitalityShopPreview:
 def __init__(self):
  OUT.unlink(missing_ok=True);self.started=time.monotonic();self.due=self.started+1;self.actions=None
  self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem);assert self.levels.load_level('/Game/FirstPerson/Lvl_AlphaPrototype')
  self.levels.editor_request_begin_play();self.handle=u.register_slate_post_tick_callback(self.tick)
 def key(self,key,event):
  r=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))));assert not r.get('error'),r
 def cases(self):
  pc=u.GameplayStatics.get_player_controller(self.world,0);self.key('Enter','press');yield .12;self.key('Enter','release');yield .7
  player=u.GameplayStatics.get_player_pawn(self.world,0)
  director=player.get_editor_property('AlphaDirector')
  for enemy in list(director.get_editor_property('ActiveEnemies')):u.GameplayStatics.apply_damage(enemy,999999,pc,player,None)
  yield .5
  assert director.get_editor_property('Phase')==2
  pc.player_state.call_method('AddCurrency',(1000,));self.key('E','press');yield .12;self.key('E','release');yield .5
  menu=pc.get_editor_property('AlphaShop');assert menu.is_in_viewport()
  panel=menu.get_editor_property('ItemList')
  while panel and not isinstance(panel,u.ScrollBox):panel=panel.get_parent()
  assert panel;panel.scroll_to_end();yield .6
  u.SystemLibrary.execute_console_command(self.world,'Shot SHOWUI filename='+str(ROOT/'Saved/Alpha/vitality-shop.png')+' -nosuffix',pc);yield .7
  pc.player_state.call_method('TryBuyItem',(u.Name('Vitality_L01'),));yield .3
  assert player.get_editor_property('VitalityLevel')==1 and pc.player_state.get_editor_property('Balance')==950
  u.SystemLibrary.execute_console_command(self.world,'Shot SHOWUI filename='+str(ROOT/'Saved/Alpha/vitality-shop-purchased.png')+' -nosuffix',pc);yield .7
  self.finish(True)
 def finish(self,passed,error=''):
  OUT.write_text(json.dumps(dict(passed=passed,error=error,fixture='Formal map/controller/HUD/shop; injected Enter/E keys, explicit fixture kills, 1000 added tokens, programmatic scroll and wallet purchase. Screenshot inspection is separate from native mouse and normal gameplay.'),indent=2))
  self.levels.editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>40:raise TimeoutError('Shop preview timeout')
   world=u.EditorLevelLibrary.get_game_world()
   if not world or time.monotonic()<self.due:return
   if self.actions is None:self.world=world;self.actions=self.cases()
   try:self.due=time.monotonic()+next(self.actions)
   except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
vitality_shop_preview=VitalityShopPreview()

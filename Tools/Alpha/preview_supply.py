"""Open NewMap supply terminal with explicitly labelled fixture currency."""
import unreal as u,time,json,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation';OUT.mkdir(parents=True,exist_ok=True)
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class SupplyPreview:
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+1;self.seq=None;self.results=[];u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,actual=None):
  self.results.append(dict(check=n,passed=bool(b),actual=actual));assert b,(n,actual)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .5
  self.p=u.GameplayStatics.get_player_pawn(self.world,0);self.d=get(self.pc,'AlphaDirector');self.w=self.pc.player_state
  for e in list(get(self.d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.d,'ActiveEnemies',[]);put(self.d,'Phase',2);put(self.d,'PendingSpawns',0);self.w.call_method('AddCurrency',(10000,));self.pc.call_method('OpenAlphaShop');yield .7
  self.host=get(self.pc,'AlphaShop');self.ui=get(self.host,'SupplyV2');self.check('New native shop is hosted by existing controller contract',u.SystemLibrary.is_valid(self.ui))
  self.check('Initial communications address the operator',str(get(self.ui,'Message').get_text())=='Mission Control: Supply link is open. Refit and report ready.')
  self.check('Host legacy panel is collapsed',get(self.host,'Panel').get_visibility()==u.SlateVisibility.COLLAPSED)
  starter=get(self.p,'Active Weapon Component')
  for i,name in enumerate(['Rifle','Shotgun','MachineGun'],1):
   self.ui.call_method('PurchaseItem',(u.Name(name),));yield .25
   card=get(self.ui,'WeaponCard'+str(i));weapon=get(card,'Weapon');self.check(name+' card reflects real owned weapon',u.SystemLibrary.is_valid(weapon))
   self.check(name+' purchase retains starter in hand',get(self.p,'Active Weapon Component')==starter and not get(weapon,'AlphaViewShown'))
  rifle=get(get(self.ui,'WeaponCard1'),'Weapon');self.ui.call_method('EquipWeapon',(rifle,2));yield .3
  self.check('Right slot 2 reads the rifle component',get(get(self.ui,'Slot2'),'Weapon')==rifle)
  self.ui.call_method('PurchaseItem',(u.Name('Damage_L01'),));yield .3
  self.check('Damage stat immediately reflects purchased upgrade','+12%' in str(get(self.ui,'Combat').get_text()),str(get(self.ui,'Combat').get_text()))
  self.check('Slot damage includes purchased modifier',('HEAD '+format(get(rifle,'Damage')*get(rifle,'Damage Multiplier')*2,'.1f').rstrip('0').rstrip('.')) in str(get(get(self.ui,'Slot2'),'Damage').get_text()),str(get(get(self.ui,'Slot2'),'Damage').get_text()))
  self.ui.call_method('ShowTab',(True,));yield .25
  self.check('Upgrades tab reveals ten real categories',get(self.ui,'UpgradesPanel').get_visibility()==u.SlateVisibility.VISIBLE and get(self.ui,'WeaponsPanel').get_visibility()==u.SlateVisibility.COLLAPSED)
  self.check('Upgrade descriptions render text without serialization syntax',all('NSLOCTEXT' not in str(get(get(self.ui,'UpgradeCard'+str(i)),'Description').get_text()) for i in range(10)))
  self.check('Next upgrade price comes from source catalogue',get(get(self.ui,'UpgradeCard0'),'Price')==150,get(get(self.ui,'UpgradeCard0'),'Price'))
  self.check('English String Table supplies labels',str(get(get(self.ui,'UpgradeCard0'),'Name').get_text())=='DAMAGE',str(get(get(self.ui,'UpgradeCard0'),'Name').get_text()))
  self.ui.call_method('PurchaseItem',(u.Name('Vitality_L01'),));yield .3
  self.check('Regeneration and recoil show actual effect','REGEN  1 HP/s' in str(get(self.ui,'Vitals').get_text()) and 'RECOIL REDUCTION  8%' in str(get(self.ui,'Combat').get_text()))
  self.check('Communications address the operator without UI tutorial text','telemetry synchronized' in str(get(self.ui,'Message').get_text()) and 'Player stats' not in str(get(self.ui,'Message').get_text()))
  card=get(self.ui,'WeaponCard2');sg=get(card,'Weapon');slot=get(self.ui,'Slot2')
  drag=card.call_method('OnDragDetected',(u.Geometry(),u.PointerEvent()))
  self.check('Native drag event carries the existing owned weapon',drag.payload==sg)
  accepted=slot.call_method('OnDrop',(u.Geometry(),u.PointerEvent(),drag));yield .2
  self.check('Native drop event equips only the chosen slot',accepted and get(self.p,'CarriedSlot2')==sg and get(self.p,'CarriedSlot1')==starter)
  drag=slot.call_method('OnDragDetected',(u.Geometry(),u.PointerEvent()))
  accepted=get(self.ui,'Slot1').call_method('OnDrop',(u.Geometry(),u.PointerEvent(),drag));yield .2
  self.check('Native slot-to-slot drop swaps two carried weapons',accepted and get(self.p,'CarriedSlot1')==sg and get(self.p,'CarriedSlot2')==starter)
  drag=get(self.ui,'WeaponCard3').call_method('OnDragDetected',(u.Geometry(),u.PointerEvent()))
  get(self.ui,'WeaponCard3').call_method('OnDragCancelled',(u.PointerEvent(),drag));yield .2
  self.check('Native cancelled drag preserves the existing loadout',get(self.p,'CarriedSlot1')==sg and get(self.p,'CarriedSlot2')==starter and not u.SystemLibrary.is_valid(get(self.ui,'DraggingWeapon')))
  self.ui.call_method('EquipWeapon',(starter,1));self.ui.call_method('EquipWeapon',(rifle,2));yield .2
  self.shot('shop-upgrades');yield .2
  self.ui.call_method('ShowTab',(False,));yield .2;self.shot('shop-weapons');yield .2
  self.finish(True)
 def shot(self,n):u.SystemLibrary.execute_console_command(self.world,f'HighResShot 1 filename={OUT/(n+".png")}',self.pc)
 def finish(self,ok,error=None):
  (OUT/'supply-runtime.json').write_text(json.dumps(dict(passed=ok,fixture='NewMap with 10000 explicit fixture tokens. Real retained wallet and UMG entry points. Native UMG drag/drop event entry points tested with real payloads; physical pointer gestures require visual testing.',results=self.results,error=error),indent=2));u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>75:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
supply_preview=SupplyPreview()

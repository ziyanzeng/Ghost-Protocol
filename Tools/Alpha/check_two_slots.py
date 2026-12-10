import unreal as u,time,json,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve()
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class SlotCheck:
 def __init__(self):
  self.results=[];self.start=time.monotonic();self.due=self.start+1;self.seq=None;u.GroupBEditorLibrary.run('{"action":"play"}');self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,n,b,v=None):
  self.results.append(dict(check=n,passed=bool(b),actual=v));assert b,(n,v)
 def cases(self):
  self.pc.call_method('HandleAlphaEnter');yield .5
  p=u.GameplayStatics.get_player_pawn(self.world,0);d=get(self.pc,'AlphaDirector');w=self.pc.player_state
  for e in list(get(d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(d,'ActiveEnemies',[]);put(d,'PendingSpawns',0);put(d,'Phase',2)
  starter=get(p,'Active Weapon Component');self.check('Starting pistol occupies slot 1 only',get(p,'CarriedSlot1')==starter and get(p,'CarriedSlot2') is None)
  w.call_method('AddCurrency',(10000,));self.pc.call_method('OpenAlphaShop');yield .2
  self.check('Shop opens during break',get(self.pc,'FlowState')==3)
  owned={1:starter};types={}
  for ix,n in enumerate(['BP_SKM_Pistol','BP_KA47_X','BP_Shotgun','BP_MachineGun'],1):types[ix]=u.get_default_object(u.load_class(None,f'/Game/_Project/Props/Weapons/{n}.{n}_C')).get_editor_property('Weapon Class')
  for ix,item in enumerate(['Rifle','Shotgun','MachineGun'],2):
   b=get(w,'Balance');r=w.call_method('TryBuyItem',(u.Name(item),));yield .2
   owned[ix]=p.call_method('Get Weapon of Type',(types[ix],))[0]
   self.check(item+' purchase is stored without changing either slot',owned[ix] is not None and get(p,'Active Weapon Component')==starter and get(p,'CarriedSlot1')==starter and get(p,'CarriedSlot2') is None,str(r))
   self.check(item+' debits wallet once',get(w,'Balance')<b)
  self.check('Assign owned rifle to slot 2',p.call_method('AssignCarriedSlot',(2,owned[2])) and get(p,'CarriedSlot2')==owned[2])
  p.call_method('SelectCarriedSlot',(2,));self.check('Slot 2 selects rifle',get(p,'Active Weapon Component')==owned[2])
  put(owned[2],'Magazine Ammo',13)
  self.check('Dragging slot 2 onto slot 1 swaps both references',p.call_method('AssignCarriedSlot',(1,owned[2])) and get(p,'CarriedSlot1')==owned[2] and get(p,'CarriedSlot2')==starter)
  self.check('Replacing slot retains displaced gun in owned inventory',p.call_method('AssignCarriedSlot',(2,owned[4])) and p.call_method('Get Weapon of Type',(types[1],))[0]==starter)
  self.check('Slot change preserves rifle magazine',get(owned[2],'Magazine Ammo')==13)
  self.check('Invalid slot rejected',not p.call_method('AssignCarriedSlot',(3,owned[3])))
  self.pc.call_method('CloseAlphaShop');yield .2
  self.check('Closed shop cannot mutate loadout',not p.call_method('AssignCarriedSlot',(1,owned[3])))
  p.call_method('SelectCarriedSlot',(1,));yield .5
  p.call_method('CycleAlphaOwnedWeapons');self.check('Switch starts by holstering',get(p,'SwitchingWeapon') and get(p,'Active Weapon Component')==owned[2]);yield .5
  self.check('Q source path selects only slot 2',get(p,'Active Weapon Component')==owned[4]);p.call_method('CycleAlphaOwnedWeapons');yield .5
  self.check('Q source path wraps to slot 1',get(p,'Active Weapon Component')==owned[2])
  for key in ['Three','Four']:
   u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event='press')));yield .1
   u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event='release')));self.check(key+' does not equip a backpack gun',get(p,'Active Weapon Component')==owned[2])
  self.finish(True)
 def finish(self,ok,error=None):
  (ROOT/'Saved/Presentation/two-slot-runtime.json').write_text(json.dumps(dict(passed=ok,results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.start>65:raise TimeoutError()
   if time.monotonic()<self.due:return
   self.world=u.EditorLevelLibrary.get_game_world()
   if not self.world:return
   if self.seq is None:self.pc=u.GameplayStatics.get_player_controller(self.world,0);self.seq=self.cases()
   self.due=time.monotonic()+next(self.seq)
  except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
slot_check=SlotCheck()

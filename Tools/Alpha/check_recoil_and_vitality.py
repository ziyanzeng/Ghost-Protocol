"""Controlled actual-view recoil and real-wallet Vitality regression in PIE."""
import json,sys,time
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class RecoilVitalityCheck(AlphaPIEFixture):
 def __init__(self):super().__init__('Recoil and Vitality fixture','recoil-vitality-checks.json');self.actions=None
 def step(self):
  if self.actions is None:self.phase=1;self.actions=self.cases()
  try:self.due=u.GameplayStatics.get_time_seconds(self.world)+next(self.actions)
  except StopIteration:self.finish('Explicit fixture funds/ammo, airborne player and controlled view/input; real component shots, camera recovery, wallet purchases and game-time HP regeneration. Not normal gameplay or subjective recoil feel.')
 def pitch(self):return (self.controller.get_control_rotation().pitch+180)%360-180
 def neutral(self):
  self.controller.set_control_rotation(u.Rotator());self.player.call_method('ResetAlphaRecoil')
 def key(self,key,event):
  r=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))));assert not r.get('error'),r
 def cases(self):
  self.player.character_movement.disable_movement();self.player.set_actor_location(u.Vector(0,0,5000),False,True)
  self.wallet.call_method('AddCurrency',(50000,))
  self.check('Vitality starts at zero with neutral recoil multiplier',get(self.player,'VitalityLevel')==0 and get(self.player,'AlphaRecoilMultiplier')==1 and get(self.player,'AlphaRegenPerSecond')==0)
  for name,expected in [('BP_SKM_Pistol',1.2),('BP_KA47_X',.65)]:
   self.player.call_method('GrantComponentWeapon',(u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C'),));yield .2
   w=get(self.player,'Active Weapon Component');put(w,'Fire Mode',0);self.neutral()
   shots=get(w,'Shots Fired');w.call_method('TryFire')
   self.check(name+' accepted shot moves actual view by tested single-shot pitch',get(w,'Shots Fired')==shots+1 and abs(self.pitch()-expected)<.02,[self.pitch(),get(self.player,'AlphaLastRecoilPitch')])
   self.check(name+' first trace uses pre-kick aim',abs(get(w,'AlphaShotAimDirection').z)<.001,str(get(w,'AlphaShotAimDirection')))
   self.check(name+' spread remains within source angular cone',get(w,'AlphaShotAimDirection').dot(get(w,'AlphaShotSpreadDirection'))>.99998)
   recoil=get(self.player,'AlphaRecoilDebtPitch');w.call_method('TryFire')
   self.check(name+' cooldown rejection cannot add recoil',get(self.player,'AlphaRecoilDebtPitch')==recoil)
   yield .7
   self.check(name+' released shot returns to original aim without overshoot',abs(self.pitch())<.02 and abs(get(self.player,'AlphaRecoilDebtPitch'))<.001,self.pitch())
   put(w,'Magazine Ammo',0);put(w,'Reserve Ammo',0);self.neutral();w.call_method('TryFire')
   self.check(name+' dry trigger cannot kick view',abs(self.pitch())<.001)
   put(w,'Magazine Ammo',10);put(w,'Reserve Ammo',100)
   kicks=[]
   for sensitivity in [.1,2.]:
    put(self.player,'MouseSensitivityY',sensitivity);self.neutral();w.call_method('TryFire');kicks.append(self.pitch());yield .7
   self.check(name+' recoil is independent of mouse scale',all(abs(v-expected)<.02 for v in kicks),kicks)
   put(self.player,'MouseSensitivityY',.1)
  # Real automatic input accumulates; the next shot follows the raised view.
  self.neutral();put(w,'Magazine Ammo',40);put(w,'Fire Mode',2)
  self.key('LeftMouseButton','press')
  for _ in range(20):
   yield .1
   if get(self.player,'AlphaShotStreak')>=4:break
  self.key('LeftMouseButton','release')
  self.check('automatic fire accumulates source streak recoil',get(self.player,'AlphaShotStreak')>=4 and self.pitch()>3 and get(w,'AlphaShotAimDirection').z>.01,dict(streak=get(self.player,'AlphaShotStreak'),pitch=self.pitch(),aim=str(get(w,'AlphaShotAimDirection'))))
  # Input injection is queued until the next engine frame. Let release reach
  # Enhanced Input before forcing the view, so a pending shot cannot contaminate
  # the counter-steering test. Keep the original recovery tolerances.
  yield .08
  self.check('release reaches Enhanced Input before counter-steering',not get(w,'Trigger Held'))
  # Simulate deliberate counter-steering, then verify no double recovery.
  self.controller.set_control_rotation(u.Rotator(0,0,0));self.player.call_method('UpdateAlphaRecoil',(0.,));yield .8
  self.check('manual counter-steering removes debt without recovery overshoot',abs(self.pitch())<.02 and abs(get(self.player,'AlphaRecoilDebtPitch'))<.001,self.pitch())
  self.neutral();put(w,'Fire Mode',0)
  balance=get(self.wallet,'Balance');hp=get(self.player,'Current HP')
  self.wallet.call_method('TryBuyItem',(u.Name('Vitality_L01'),))
  self.check('Vitality buys through original wallet for 200 and does not instantly heal',get(self.wallet,'Balance')==balance-200 and get(self.player,'VitalityLevel')==1 and get(self.player,'Current HP')==hp)
  self.check('Vitality level one derives both effects once',abs(get(self.player,'AlphaRecoilMultiplier')-.92)<.0001 and get(self.player,'AlphaRegenPerSecond')==1)
  for _ in range(3):self.player.call_method('RecalculateAlphaAttributes')
  self.check('repeated recalculation cannot stack Vitality',abs(get(self.player,'AlphaRecoilMultiplier')-.92)<.0001 and get(self.player,'AlphaRegenPerSecond')==1)
  for level in range(2,6):self.wallet.call_method('TryBuyItem',(u.Name(f'Vitality_L{level:02}'),))
  self.check('level five caps recoil at sixty percent and regeneration at five',get(self.player,'VitalityLevel')==5 and abs(get(self.player,'AlphaRecoilMultiplier')-.6)<.0001 and get(self.player,'AlphaRegenPerSecond')==5)
  balance=get(self.wallet,'Balance');self.wallet.call_method('TryBuyItem',(u.Name('Vitality_L05'),));self.wallet.call_method('TryBuyItem',(u.Name('Vitality_L06'),))
  self.check('capped and unknown Vitality rows cannot debit again',get(self.wallet,'Balance')==balance and get(self.player,'VitalityLevel')==5)
  # Both already-carried components read the shared multiplier; no copied buffs.
  for name,expected in [('BP_SKM_Pistol',.72),('BP_KA47_X',.39)]:
   self.player.call_method('GrantComponentWeapon',(u.load_class(None,f'/Game/_Project/Props/Weapons/{name}.{name}_C'),));yield .25
   if get(self.player,'Active Weapon Component').get_class().get_name()!=name+'_C':self.player.call_method('SwapComponentWeapon');yield .15
   weapon=get(self.player,'Active Weapon Component');put(weapon,'Fire Mode',0);self.neutral();weapon.call_method('TryFire')
   self.check(name+' inherits the same Vitality recoil reduction',abs(self.pitch()-expected)<.02,self.pitch());yield .7
  u.GameplayStatics.apply_damage(self.player,200,self.controller,self.player,None)
  hp=get(self.player,'Current HP');start=u.GameplayStatics.get_time_seconds(self.world);yield 1.2
  elapsed=u.GameplayStatics.get_time_seconds(self.world)-start
  self.check('regeneration equals rate times actual game time',abs(get(self.player,'Current HP')-hp-5*elapsed)<.15,dict(gain=get(self.player,'Current HP')-hp,elapsed=elapsed))
  hp=get(self.player,'Current HP');paused_at=time.monotonic();self.pause_unchanged=False
  u.GameplayStatics.set_game_paused(self.world,True)
  def resume_after_wall_time(dt):
   if time.monotonic()-paused_at<.35:return
   self.pause_unchanged=get(self.player,'Current HP')==hp
   u.GameplayStatics.set_game_paused(self.world,False)
   u.unregister_slate_post_tick_callback(self.pause_handle)
  self.pause_handle=u.register_slate_post_tick_callback(resume_after_wall_time)
  yield .15
  self.check('paused game time cannot regenerate health',self.pause_unchanged)
  # A stopped run must suppress otherwise valid passive regeneration.
  hp=get(self.player,'Current HP');put(self.director,'Running',False);yield .4
  self.check('stopped run cannot regenerate',get(self.player,'Current HP')==hp)
  put(self.director,'Running',True);put(self.director,'AlphaShopOpen',True);hp=get(self.player,'Current HP');yield .3
  self.check('active shopping break still regenerates over time',get(self.player,'Current HP')>hp)
  put(self.director,'AlphaShopOpen',False)
  self.player.call_method('UpdateAlphaVitality',(1000.,))
  self.check('regeneration clamps at maximum HP',get(self.player,'Current HP')==get(self.player,'Max HP'))
  # Kill healing and passive healing remain separate and coexist.
  self.wallet.call_method('TryBuyItem',(u.Name('Heal_L01'),));u.GameplayStatics.apply_damage(self.player,50,self.controller,self.player,None)
  hp=get(self.player,'Current HP');self.player.call_method('HealFromConfirmedKill')
  self.check('kill healing coexists with Vitality at the unchanged amount',abs(get(self.player,'Current HP')-hp-get(self.player,'Max HP')*.005)<.001)
  u.GameplayStatics.apply_damage(self.player,100000,self.controller,self.player,None);yield .3
  self.check('passive regeneration cannot revive death',get(self.player,'Current HP')<=0)
  self.player.call_method('InitializeAlphaRun')
  self.check('retry initialization clears Vitality and recoil debt',get(self.player,'VitalityLevel')==0 and get(self.player,'AlphaRegenPerSecond')==0 and get(self.player,'AlphaRecoilMultiplier')==1 and get(self.player,'AlphaRecoilDebtPitch')==0)
recoil_vitality_check=RecoilVitalityCheck()

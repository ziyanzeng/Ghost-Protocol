"""PIE integration checks with real Unreal input routing and explicit fixtures.

Grants/ammo/position are controlled setup; this is not a normal economy run.
"""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/Alpha')]
from pie_fixture import AlphaPIEFixture
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class TeamMergeCheck(AlphaPIEFixture):
 def __init__(self):super().__init__('Team feature merge fixture','team-merge-checks.json');self.started-=0;self.actions=None
 def step(self):
  if self.actions is None:self.phase=1;self.actions=self.cases()
  try:self.due=u.GameplayStatics.get_time_seconds(self.world)+next(self.actions)
  except StopIteration:self.finish('Isolated PIE: explicit grants, ammo and controlled movement. Actual Space/Alt/1/2/Q/LMB/R input routing. Not a human play-feel or normal-economy acceptance run.')
 def button(self,key,event='press'):
  r=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))));assert not r.get('error'),r
 def ammo(self,w):return [get(w,'Magazine Ammo'),get(w,'Reserve Ammo')]
 def cases(self):
  yield .7
  self.check('double jump is locked until purchased',not get(self.player,'DoubleJumpUnlocked'))
  self.wallet.call_method('AddCurrency',(250,))
  self.wallet.call_method('TryBuyItem',(u.Name('DoubleJump'),))
  self.check('movement fixture purchases double jump through wallet',get(self.player,'DoubleJumpUnlocked') and get(self.wallet,'Balance')==0)
  self.check('alpha mouse sensitivity is tuned 0.15',all(abs(get(self.player,'MouseSensitivity'+axis)-.15)<1e-6 for axis in ['X','Y']))
  self.check('starts grounded for jump fixture',self.player.character_movement.is_moving_on_ground(),str(self.player.get_actor_location()))
  self.button('SpaceBar');yield .12;self.button('SpaceBar','release')
  first=self.player.get_velocity().z
  self.check('Space starts ground jump',first>0,first);yield .2
  self.button('SpaceBar');yield .06;self.button('SpaceBar','release')
  second=self.player.get_velocity().z
  self.check('second Space consumes teammate double jump',get(self.player,'DoubleJumpUsed') and second>200,[get(self.player,'DoubleJumpUsed'),second])
  yield .12;before=self.player.get_velocity().z
  self.button('SpaceBar');yield .06;self.button('SpaceBar','release')
  self.check('third airborne press cannot add another impulse',get(self.player,'DoubleJumpUsed') and self.player.get_velocity().z<before,[before,self.player.get_velocity().z])
  yield 2.
  self.check('lands after double jump',self.player.character_movement.is_moving_on_ground(),str(self.player.get_actor_location()))
  self.button('SpaceBar');yield .35
  self.check('holding Space does not consume second jump',not get(self.player,'DoubleJumpUsed'),get(self.player,'DoubleJumpUsed'))
  self.button('SpaceBar','release');yield .1
  self.button('SpaceBar');yield .06;self.button('SpaceBar','release')
  self.check('double jump resets for the next grounded cycle',get(self.player,'DoubleJumpUsed') and self.player.get_velocity().z>200,self.player.get_velocity().z)
  yield 2.
  self.button('LeftAlt');yield .08;self.button('LeftAlt','release')
  self.check('Alt consumes one dash charge',get(self.player,'DashesUsed')==1,get(self.player,'DashesUsed'))
  yield .1;self.button('LeftAlt');yield .08;self.button('LeftAlt','release')
  self.check('second Alt consumes second dash charge',get(self.player,'DashesUsed')==2,get(self.player,'DashesUsed'))
  yield .1;self.button('LeftAlt');yield .08;self.button('LeftAlt','release')
  self.check('third dash is bounded',get(self.player,'DashesUsed')==2,get(self.player,'DashesUsed'))
  yield 2.1
  self.check('dash charges recover',get(self.player,'DashesUsed')==0,get(self.player,'DashesUsed'))
  # Airborne placement isolates weapons from level obstructions and AI.
  self.player.character_movement.disable_movement();self.player.set_actor_location(u.Vector(0,0,5000),False,True)
  self.player.call_method('GrantComponentWeapon',(u.load_class(None,'/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C'),));yield .1
  pistol=get(self.player,'Active Weapon Component')
  self.check('source pistol enum and alpha initial ammo agree','PISTOL' in str(get(pistol,'Weapon Class')) and self.ammo(pistol)==[18,180],[str(get(pistol,'Weapon Class')),self.ammo(pistol)])
  self.button('Two');yield .1;self.button('Two','release')
  self.check('2 cannot grant an unowned rifle',get(self.player,'Active Weapon Component')==pistol)
  self.button('LeftMouseButton');yield .5;self.button('LeftMouseButton','release')
  self.check('held pistol remains semi automatic',self.ammo(pistol)==[17,180],self.ammo(pistol))
  self.check('CurrPistolAmmo mirrors the component',get(self.player,'CurrPistolAmmo')==17,get(self.player,'CurrPistolAmmo'))
  wt=get(self.player,'Current Weapon Type');ammo=self.ammo(pistol)
  for _ in range(3):self.player.call_method('Ammo Manager',(wt,))
  self.check('ammo query cannot double debit',self.ammo(pistol)==ammo and get(self.player,'CurrPistolAmmo')==17)
  self.check('source current weapon helper resolves equipped component',self.player.call_method('Get Current Weapon')==pistol)
  put(pistol,'Magazine Ammo',3);put(pistol,'Reserve Ammo',5)
  self.player.call_method('Ammo Reload',(wt,));yield .1
  self.check('source reload adapter starts a timer without instant refill',get(pistol,'Reloading') and self.ammo(pistol)==[3,5],self.ammo(pistol))
  yield 1.7
  self.check('source reload respects finite reserve',self.ammo(pistol)==[8,0] and get(self.player,'CurrPistolAmmo')==8,[self.ammo(pistol),get(self.player,'CurrPistolAmmo')])
  self.player.call_method('GrantComponentWeapon',(u.load_class(None,'/Game/_Project/Props/Weapons/BP_KA47_X.BP_KA47_X_C'),));yield .5
  rifle=get(self.player,'Active Weapon Component')
  self.check('source rifle enum maps to a distinct inventory slot','ASSAULT_RIFLE' in str(get(rifle,'Weapon Class')) and rifle!=pistol,str(get(rifle,'Weapon Class')))
  self.check('rifle starts full automatic',get(rifle,'Fire Mode')==2,get(rifle,'Fire Mode'))
  self.button('LeftMouseButton');yield .45;self.button('LeftMouseButton','release')
  shots=get(rifle,'Shots Fired');mag=get(rifle,'Magazine Ammo')
  self.check('held rifle produces multiple real shots',3<=shots<=7,[shots,mag])
  self.check('CurrArAmmo matches actual rifle ammo',get(self.player,'CurrArAmmo')==mag,[get(self.player,'CurrArAmmo'),mag])
  yield .08
  shots=get(rifle,'Shots Fired')
  self.check('release input clears held trigger',not get(rifle,'Trigger Held'))
  yield .25;self.check('releasing LMB stops full automatic fire',get(rifle,'Shots Fired')==shots,[shots,get(rifle,'Shots Fired')])
  # Capture the retained magazine after the release has reached the engine.
  # A final scheduled shot may occur in the earlier release frame.
  mag=get(rifle,'Magazine Ammo')
  self.button('One');yield .1;self.button('One','release')
  self.check('1 selects retained pistol and preserves both magazines',get(self.player,'Active Weapon Component')==pistol and self.ammo(pistol)==[8,0] and get(rifle,'Magazine Ammo')==mag,dict(selected=get(self.player,'Active Weapon Component').get_name(),pistol=self.ammo(pistol),rifle=get(rifle,'Magazine Ammo'),expected_rifle=mag))
  self.check('source visibility helper hides only holstered gun',pistol.is_visible() and not rifle.is_visible())
  self.button('Two');yield .1;self.button('Two','release')
  self.check('2 selects retained rifle',get(self.player,'Active Weapon Component')==rifle and rifle.is_visible() and not pistol.is_visible())
  self.button('Q');yield .1;self.button('Q','release')
  self.check('Q swap remains compatible with new enum slots',get(self.player,'Active Weapon Component')==pistol)
  self.button('Two');yield .1;self.button('Two','release')
  # Fresh editors lazily generate the Python enum wrapper when this function's
  # signature is first reflected. Rejecting None warms reflection without
  # executing the Blueprint or changing a weapon value.
  enum=u.load_object(None,'/Game/_Project/Props/Weapons/Enum_FireMode.Enum_FireMode')
  mode_type=u.get_type_from_enum(enum)
  if not hasattr(mode_type,'SEMI_AUTO'):
   try:rifle.call_method('SetTeamFireMode',(None,))
   except TypeError:pass
   mode_type=u.get_type_from_enum(enum)
  rifle.call_method('SetTeamFireMode',(mode_type.SEMI_AUTO,));self.check('Semi enum selects single fire',get(rifle,'Fire Mode')==0)
  rifle.call_method('SetTeamFireMode',(mode_type.FULL_AUTO,));self.check('Full enum selects full automatic',get(rifle,'Fire Mode')==2)
team_merge_check=TeamMergeCheck()

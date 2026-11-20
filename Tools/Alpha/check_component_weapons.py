"""Focused PIE fixture for the team component weapons and real input routing.

This is NOT an Alpha playthrough. The fixture grants guns explicitly, then uses
LMB/R/Q/B input to exercise their source module. It records actual ammo state.
"""
import json
from pathlib import Path
import time
import traceback
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
OUT=ROOT/'Saved/Alpha/component-weapon-checks.json'
ERR=ROOT/'Saved/Alpha/component-weapon-checks-error.txt'
OUT.unlink(missing_ok=True);ERR.unlink(missing_ok=True)

class ComponentWeaponCheck:
 def __init__(self):
  self.phase=0;self.due=0;self.started=time.time();self.results=[]
  self.levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
  self.levels.load_level('/Game/FirstPerson/Lvl_FirstPerson')
  self.levels.editor_request_begin_play()
  self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def input(self,key,event='press'):
  result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='test_input',key=key,event=event))))
  assert not result.get('error'),result
 def ammo(self,weapon):return [weapon.get_editor_property('Magazine Ammo'),weapon.get_editor_property('Reserve Ammo')]
 def later(self,seconds):self.phase+=1;self.due=unreal.GameplayStatics.get_time_seconds(unreal.EditorLevelLibrary.get_game_world())+seconds
 def tick(self,delta):
  try:
   if time.time()-self.started>50:raise TimeoutError('Component weapon fixture exceeded 50 seconds')
   world=unreal.EditorLevelLibrary.get_game_world()
   if not world:return
   if unreal.GameplayStatics.get_time_seconds(world)<self.due:return
   if self.phase==0:
    if unreal.GameplayStatics.get_time_seconds(world)<1:return
    self.pawn=unreal.GameplayStatics.get_player_pawn(world,0)
    self.pc=unreal.GameplayStatics.get_player_controller(world,0)
    pistol_class=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C')
    self.pawn.call_method('GrantComponentWeapon',(pistol_class,))
    self.pistol=self.pawn.get_editor_property('Active Weapon Component')
    self.check('pistol initial ammunition',self.ammo(self.pistol)==[18,180],self.ammo(self.pistol))
    self.check('pistol source component class',self.pistol.get_class()==pistol_class,self.pistol.get_class().get_path_name())
    self.input('LeftMouseButton');self.later(.45)
   elif self.phase==1:
    self.check('held single fire consumes exactly one round',self.ammo(self.pistol)==[17,180],self.ammo(self.pistol))
    self.input('LeftMouseButton','release');self.input('R');self.later(.15)
   elif self.phase==2:
    self.input('R','release')
    self.check('R starts timed reload',self.pistol.get_editor_property('Reloading'),self.pistol.get_editor_property('Reloading'))
    self.pistol.call_method('AddReserveAmmo',(10,))
    self.check('resupply during reload leaves magazine unchanged',self.ammo(self.pistol)==[17,190],self.ammo(self.pistol))
    self.later(1.7)
   elif self.phase==3:
    self.check('reload uses current reserve and deficit',self.ammo(self.pistol)==[18,189],self.ammo(self.pistol))
    rifle_class=unreal.load_class(None,'/Game/_Project/Props/Weapons/BP_KA47_X.BP_KA47_X_C')
    self.pawn.call_method('GrantComponentWeapon',(rifle_class,))
    self.rifle=self.pawn.get_editor_property('Active Weapon Component')
    self.check('rifle initial ammunition',self.ammo(self.rifle)==[40,400],self.ammo(self.rifle))
    self.check('pistol retained and hidden on purchase',unreal.SystemLibrary.is_valid(self.pistol) and not self.pistol.is_visible(),self.pistol.is_visible())
    self.phase=3.5;self.due=unreal.GameplayStatics.get_time_seconds(world)+.8
   elif self.phase==3.5:
    self.input('LeftMouseButton');self.phase=3;self.later(.38)
   elif self.phase==4:
    self.input('LeftMouseButton','release')
    self.rifle_mag=self.ammo(self.rifle)[0]
    self.check('automatic LMB consumes rounds at weapon cadence',34<=self.rifle_mag<=37,self.ammo(self.rifle))
    self.input('Q');self.later(.15)
   elif self.phase==5:
    self.input('Q','release')
    self.check('Q equips retained pistol component',self.pawn.get_editor_property('Active Weapon Component')==self.pistol,str(self.pawn.get_editor_property('Active Weapon Component')))
    self.check('switch preserves pistol ammo',self.ammo(self.pistol)==[18,189],self.ammo(self.pistol))
    self.check('holstered rifle stops firing',not self.rifle.get_editor_property('Trigger Held'),self.rifle.get_editor_property('Trigger Held'))
    for weapon in [self.pistol,self.rifle]:weapon.call_method('AddReserveAmmo',(10,))
    self.check('each carried component receives reserve only',self.ammo(self.pistol)==[18,199] and self.ammo(self.rifle)==[self.rifle_mag,410],[self.ammo(self.pistol),self.ammo(self.rifle)])
    self.phase=5.5;self.due=unreal.GameplayStatics.get_time_seconds(world)+.1
   elif self.phase==5.5:
    self.input('Q');self.phase=5;self.later(.15)
   elif self.phase==6:
    self.input('Q','release');self.input('B');self.later(.15)
   elif self.phase==7:
    self.input('B','release')
    self.check('B cycles rifle automatic to single',self.rifle.get_editor_property('Fire Mode')==0,self.rifle.get_editor_property('Fire Mode'))
    self.input('R');self.later(.15)
   elif self.phase==8:
    self.input('R','release');self.input('Q');self.later(.15)
   elif self.phase==9:
    self.input('Q','release');self.later(2.0)
   elif self.phase==10:
    self.check('holstered reload finishes without refill',self.ammo(self.rifle)==[40,410-(40-self.rifle_mag)],self.ammo(self.rifle))
    self.check('pistol source socket preserved',str(self.pistol.get_attach_socket_name())=='SKM_Pistol_Socket',str(self.pistol.get_attach_socket_name()))
    self.check('rifle source socket preserved',str(self.rifle.get_attach_socket_name())=='KA47_X_Socket',str(self.rifle.get_attach_socket_name()))
    self.check('both guns retain the source character-mesh attachment',all(c.get_attach_parent().get_name()=='CharacterMesh0' for c in [self.pistol,self.rifle]),[c.get_attach_parent().get_name() for c in [self.pistol,self.rifle]])
    OUT.write_text(json.dumps(dict(fixture='Explicit grants; real LMB/R/Q/B; resupply calls are not enemy-death acceptance',results=self.results,passed=True),indent=2))
    unreal.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(ROOT/'Saved/Alpha/team-pistol-component.png'),self.pc)
    unreal.unregister_slate_post_tick_callback(self.handle)
  except Exception:
   for key in ['LeftMouseButton','R','Q','B']:
    try:self.input(key,'release')
    except Exception:pass
   ERR.write_text(traceback.format_exc())
   OUT.write_text(json.dumps(dict(passed=False,results=self.results,error=traceback.format_exc()),indent=2))
   unreal.unregister_slate_post_tick_callback(self.handle)

component_weapon_check=ComponentWeaponCheck()

"""NewMap presentation integration checks; explicit spawn and damage fixtures."""
import unreal as u,json,time,traceback
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve();OUT=ROOT/'Saved/Presentation'
def get(o,n):return o.get_editor_property(n)
def put(o,n,v):o.set_editor_property(n,v,u.PropertyAccessChangeNotifyMode.NEVER)
class PresentationCheck:
 def __init__(self):
  self.started=time.monotonic();self.due=self.started+1;self.actions=None;self.results=[]
  self.report=OUT/'runtime.json';self.report.unlink(missing_ok=True);self.levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
  if not u.EditorLevelLibrary.get_game_world():u.GroupBEditorLibrary.run('{"action":"play"}')
  self.handle=u.register_slate_post_tick_callback(self.tick)
 def check(self,label,ok,actual=None):
  self.results.append(dict(check=label,passed=bool(ok),actual=actual))
  if not ok:raise AssertionError(f'{label}: {actual}')
 def shot(self,label):u.SystemLibrary.execute_console_command(self.world,f'HighResShot 1 filename={OUT/(label+".png")}',self.pc)
 def clear(self):
  for e in list(get(self.d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.d,'ActiveEnemies',[]);put(self.d,'Phase',2);put(self.d,'PendingSpawns',0)
 def message(self,flow):
  return get(self.h,'MissionVisible') and get(self.h,'MissionFlow')==flow and get(self.h,'MissionLine').startswith('Mission Control: ') and get(self.h,'MissionDetail').startswith('INTERFACE  /  ') and '[' not in get(self.h,'MissionLine')
 def cases(self):
  self.h=self.pc.get_hud();self.legacy=get(self.pc,'AlphaHUD');self.d=get(self.pc,'AlphaDirector')
  self.check('Title uses Mission Control bottom guidance',self.message(0),get(self.h,'MissionLine'));self.shot('mission-title');yield .2
  self.pc.call_method('HandleAlphaEnter');yield .7
  self.p=u.GameplayStatics.get_player_pawn(self.world,0);self.clear();yield .2
  self.check('Legacy center and corner text is suppressed',all(get(self.legacy,n).get_render_opacity()==0 for n in ['WaveText','EnemiesText','TokensText','PromptText','RunOverText','ControlsText','AlphaFieldReadyFill']))
  self.check('Circular status reads real stage and wallet text',get(self.h,'MissionStage')==str(get(self.legacy,'WaveText').get_text()) and get(self.h,'MissionTokens')==str(get(self.legacy,'TokensText').get_text()))
  self.check('Stage-clear guidance is in Mission Control',self.message(1) and '[Hold F]' in get(self.h,'MissionDetail') and 'Sector secured' in get(self.h,'MissionLine'))
  weapon=get(self.p,'Active Weapon Component');self.enemies=[]
  nav=get(self.d,'StandardNav');base=u.NavigationSystemV1.project_point_to_navigation(self.world,u.Vector(-4180,2820,40),nav,None,u.Vector(500,500,150));assert base
  self.p.character_movement.stop_movement_immediately();self.p.character_movement.disable_movement();self.p.set_actor_location(base+u.Vector(-480,0,100),False,True);self.pc.set_control_rotation(u.Rotator(pitch=-4,yaw=0,roll=0))
  for kind in range(4):
   e=self.d.call_method('SpawnKind',(kind,base+u.Vector(0,kind*180-180,95)));assert e;self.enemies.append(e)
   e.character_movement.disable_movement();ai=e.get_controller()
   if ai and ai.brain_component:ai.brain_component.stop_logic('Presentation fixture')
   e.set_actor_rotation(u.Rotator(yaw=180,pitch=0,roll=0),True)
  yield .5
  for kind,e in enumerate(self.enemies):
   self.check(f'Role {kind} has hidden, query-enabled hit regions',not get(e,'ShowHitRegionDebug') and all(get(get(e,n),'hidden_in_game') and not get(e,n).is_visible() and get(e,n).get_collision_enabled()==u.CollisionEnabled.QUERY_ONLY for n in ['HeadHit','TorsoHit','LegsHit']))
   baton=get(e,'MeleeBaton');self.check(f'Role {kind} selects the correct prop',baton.is_visible()==(kind<3) and (kind==3 or not get(e,'TacticalGun').is_visible() and not get(e,'TacticalKnife').is_visible()))
   if kind<3:
    self.check(f'Role {kind} baton follows its right hand',baton.get_attach_parent()==e.mesh and str(baton.get_attach_socket_name())=='hand_r' and baton.get_world_location().distance(e.mesh.get_socket_location('hand_r'))<15)
    self.check(f'Role {kind} uses melee locomotion',get(e.mesh.get_anim_instance(),'AlphaMeleeLocomotion'))
   for region,mult in [('HeadHit','HeadMultiplier'),('TorsoHit','TorsoMultiplier'),('LegsHit','LegMultiplier')]:
    e.call_method('UpdateLyraHitBoxes');comp=get(e,region);center=comp.get_world_location()
    hit=u.SystemLibrary.line_trace_single(self.world,center+u.Vector(-150,0,0),center+u.Vector(15,0,0),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[self.p],u.DrawDebugTrace.NONE)
    actual=u.get_default_object(u.GameplayStatics.static_class()).call_method('BreakHitResult',(hit,)) if hit else None
    self.check(f'Role {kind} {region} still receives real traces',actual is not None and actual[10]==comp,str(actual[10]) if actual else None)
    hp=get(e,'Health');weapon.call_method('ResolveProjectileHit',(e,comp,center,5.0));loss=hp-get(e,'Health')
    self.check(f'Role {kind} {region} preserves damage multiplier',abs(loss-5*get(e,mult))<.02,loss)
  tank=self.enemies[2];tank.call_method('TacticalDeployShield');yield .25
  shield=get(tank,'ShieldActor');self.check('Tank retains its shield before break',u.SystemLibrary.is_valid(shield) and get(tank,'RobotShielding'))
  panel=get(shield,'Panel');weapon.call_method('ResolveProjectileHit',(shield,panel,panel.get_world_location(),get(shield,'ShieldHealth')));yield .35
  self.check('Real shield destruction leaves Tank in melee locomotion',get(tank,'ShieldBroken') and not get(tank,'RobotShielding') and get(tank.mesh.get_anim_instance(),'AlphaMeleeLocomotion'))
  for kind,e in enumerate(self.enemies[:3]):
   put(e,'AttackState',1);put(e,'RobotPreviousAttack',0);e.call_method('RobotTick');yield .12
   self.check(f'Role {kind} plays an attack montage with baton',e.mesh.get_anim_instance().is_any_montage_playing() and get(e,'MeleeBaton').is_visible())
   put(e,'AttackState',0);yield .9
  self.shot('enemy-batons');yield .2
  self.pc.call_method('ToggleAlphaPause');yield .25;self.check('Pause uses prefixed guidance and hides combat ring',self.message(2) and not get(self.h,'CombatReadoutVisible'));self.shot('mission-pause')
  self.pc.call_method('ToggleAlphaPause');yield .2
  self.clear();self.pc.call_method('OpenAlphaShop');yield .5
  self.check('Shop uses prefixed bottom guidance',not get(self.h,'MissionVisible') and str(get(get(get(self.pc,'AlphaShop'),'SupplyV2'),'Message').get_text()).startswith('Mission Control: '),get(self.h,'MissionLine'))
  shop=get(self.pc,'AlphaShop');self.check('Shop duplicate hints are hidden',get(shop,'HintText').get_visibility()==u.SlateVisibility.COLLAPSED and get(shop,'FeedbackText').get_visibility()==u.SlateVisibility.COLLAPSED);self.shot('mission-shop');yield .2
  self.pc.call_method('CloseAlphaShop');yield .2
  put(self.h,'RingEnabled',False);yield .2;self.check('Disabling ring restores legacy UI',get(self.legacy,'WaveText').get_render_opacity()==1 and not get(self.h,'MissionVisible'))
  put(self.h,'RingEnabled',True);yield .2;self.check('Enabling ring restores unified UI',get(self.legacy,'WaveText').get_render_opacity()==0 and self.message(1))
  self.pc.call_method('EndAlphaRun');yield .25;self.check('Run end preserves results with Mission Control guidance',self.message(4) and 'Confirmed kills' in get(self.h,'MissionDetail'));self.shot('mission-run-end');yield .2
  self.finish(True)
 def finish(self,passed,error=None):
  self.report.write_text(json.dumps(dict(passed=passed,fixture='NewMap explicit presentation and actual component damage-chain checks; menu, combat, shop, pause, death.',results=self.results,error=error),indent=2));u.GameplayStatics.set_game_paused(self.world,False);self.levels.editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>120:raise TimeoutError('Presentation fixture timed out')
   if time.monotonic()<self.due:return
   world=u.EditorLevelLibrary.get_game_world()
   if not world:return
   if self.actions is None:self.world=world;self.pc=u.GameplayStatics.get_player_controller(world,0);self.actions=self.cases()
   try:self.due=time.monotonic()+next(self.actions)
   except StopIteration:pass
  except Exception:self.finish(False,traceback.format_exc())
presentation_check=PresentationCheck()

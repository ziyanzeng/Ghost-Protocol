from check_campaign_route import Route,get,put,ROOT,OUT,ROSTERS
import unreal as u,time,json,traceback
class MetricsSave(Route):
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2);yield .4;self.refs()
  for e in list(get(self.d,'ActiveEnemies')):
   e.set_actor_tick_enabled(False);e.character_movement.disable_movement();ai=e.get_controller()
   if ai and ai.brain_component:ai.brain_component.stop_logic('Statistics fixture')
  enemies=list(get(self.d,'ActiveEnemies'));w=self.weapon('BP_SKM_Pistol')
  put(self.p,'can_be_damaged',True);before=get(self.p,'Current HP');received=get(self.s,'DamageTaken');u.GameplayStatics.apply_damage(self.p,13,self.pc,self.p,None)
  self.check('Received damage uses actual health loss',abs(get(self.s,'DamageTaken')-received-13)<.001 and abs(get(self.p,'Current HP')-before+13)<.001,[get(self.s,'DamageTaken'),get(self.p,'Current HP')]);put(self.p,'can_be_damaged',False)
  for short,bp in [('PST','BP_SKM_Pistol'),('AR','BP_KA47_X'),('SG','BP_Shotgun'),('MG','BP_MachineGun')]:
   if short!='PST':self.p.call_method('GrantComponentWeapon',(u.load_class(None,f'/Game/_Project/Props/Weapons/{bp}.{bp}_C'),))
   weapon=self.weapon(bp);base=get(self.s,'Damage'+short);hp=get(enemies[0],'Health');weapon.call_method('ApplyAlphaHit',(enemies[0],get(enemies[0],'TorsoHit'),5.,True))
   self.check(short+' tracks its own effective damage',abs(get(self.s,'Damage'+short)-base-(hp-get(enemies[0],'Health')))<.001 and get(self.s,'Damage'+short)>base)
  shots=get(self.s,'ShotsFired');accepted=get(w,'Shots Fired');w.call_method('TryFire');self.check('Accepted shots increment statistic once',get(self.s,'ShotsFired')==shots+1 and get(w,'Shots Fired')==accepted+1)
  put(w,'Magazine Ammo',0);w.call_method('TryFire');self.check('Empty trigger adds no shot statistic',get(self.s,'ShotsFired')==shots+1);w.call_method('StopFiring')
  tank=self.d.call_method('SpawnKind',(2,u.Vector(0,0,5000)));tank.set_actor_tick_enabled(False);tank.character_movement.disable_movement();tank.call_method('TacticalDeployShield');shield=get(tank,'ShieldActor');self.check('Fixture has real tank shield',u.SystemLibrary.is_valid(shield))
  put(w,'ChainPierce',0.);base=get(self.s,'DamagePST');shbase=get(self.s,'ShieldDamage');hits=get(self.s,'ConfirmedHits');shieldhp=get(shield,'ShieldHealth');w.call_method('ApplyAlphaHit',(shield,get(shield,'Panel'),30.,True))
  self.check('Shield damage contributes once to weapon total',abs(get(self.s,'ShieldDamage')-shbase-30)<.001 and abs(get(self.s,'DamagePST')-base-30)<.001)
  self.check('Shield hits excluded from head hit denominator',get(self.s,'ConfirmedHits')==hits)
  put(self.pc,'CampaignMode',11);put(self.d,'Phase',2);put(self.d,'PendingSpawns',0);self.pc.call_method('OpenAlphaShop');yield .15
  ar=self.weapon('BP_KA47_X');self.p.call_method('AssignCarriedSlot',(2,ar));self.p.call_method('SelectCarriedSlot',(2,));yield .5
  put(self.p,'can_be_damaged',True);u.GameplayStatics.apply_damage(self.p,get(self.p,'Current HP')-333.,self.pc,self.p,None);put(self.p,'can_be_damaged',False);put(w,'Magazine Ammo',7);put(w,'Reserve Ammo',44);put(ar,'Magazine Ammo',11);put(ar,'Reserve Ammo',88);self.pc.player_state.call_method('AddCurrency',(777-get(self.pc.player_state,'Balance'),))
  self.pc.call_method('SnapshotCampaign',(3,));self.s.call_method('PersistArchive');self.expected={n:get(self.s,n) for n in ['RunSeconds','DamageTaken','ShotsFired','BodyDamage','ShieldDamage','DamagePST','DamageAR','DamageSG','DamageMG']};self.records=len(get(self.s,'RecordDetails'));self.weather=[get(self.s,'WeatherRound'+str(n)) for n in range(1,13)]
  self.check('Checkpoint save succeeds',get(self.s,'SaveSucceeded'))
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();yield 1.5
  self.check_no_world=not bool(u.EditorLevelLibrary.get_game_world());u.GroupBEditorLibrary.run('{"action":"play"}');yield 1.5;self.refs()
  self.check('New GameInstance loads checkpoint stage from disk',get(self.s,'Stage')==3 and get(self.s,'HasCheckpoint'),get(self.s,'Stage'))
  self.check('Weather is unchanged when continuing',self.weather==[get(self.s,'WeatherRound'+str(n)) for n in range(1,13)])
  self.check('History survives a fresh session',len(get(self.s,'RecordDetails'))==self.records)
  self.pc.call_method('ContinueCampaign');yield from self.waitmode(2,30);yield .25;self.refs();put(self.p,'can_be_damaged',False)
  self.check('Continue loads correct map',self.world.get_name()=='L2_Factory',self.world.get_name())
  self.check('Continue restores health and exact balance',abs(get(self.p,'Current HP')-333)<.01 and get(self.pc.player_state,'Balance')==777,[get(self.p,'Current HP'),get(self.pc.player_state,'Balance')])
  for bp,mag,reserve in [('BP_SKM_Pistol',7,44),('BP_KA47_X',11,88)]:
   weapon=self.weapon(bp);self.check(bp+' preserves exact ammunition',get(weapon,'Magazine Ammo')==mag and get(weapon,'Reserve Ammo')==reserve,[get(weapon,'Magazine Ammo'),get(weapon,'Reserve Ammo')])
  self.check('Continue restores chosen carried slot',get(self.p,'ActiveCarriedSlot')==2,get(self.p,'ActiveCarriedSlot'))
  self.check('Continue actually equips the selected rifle',get(self.p,'Active Weapon Component')==self.weapon('BP_KA47_X'))
  for n,value in self.expected.items():
   self.check(n+' retained across disk load',get(self.s,n)>=value if n=='RunSeconds' else abs(get(self.s,n)-value)<.001,[value,get(self.s,n)])
  self.shot('factory-restored');yield .15
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'metrics-save.json').write_text(json.dumps(dict(passed=ok,fixture='Controlled damage, ammunition and checkpoint fixture; separate GameInstance disk reload and real map travel.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
metrics_save=MetricsSave()

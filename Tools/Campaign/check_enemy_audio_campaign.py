"""Production enemy navigation + foreground mixer evidence, campaign-compatible fixture."""
from check_campaign_route import *
class AudioCampaign(Route):
 def __init__(self):
  self.start=time.monotonic();self.due=self.start+.3;self.seq=None;self.results=[];self.snapshots=[];self.handle=u.register_slate_post_tick_callback(self.tick)
 def cases(self):
  self.refs();self.pc.call_method('CloseTestRecords');self.pc.call_method('ContinueCampaign');yield from self.waitmode(2);yield .5;self.refs();put(self.p,'can_be_damaged',False);put(self.pc,'CampaignMode',99)
  for e in list(get(self.d,'ActiveEnemies')):
   if u.SystemLibrary.is_valid(e):e.call_method('StopEnemy');e.destroy_actor()
  put(self.d,'ActiveEnemies',[]);put(self.d,'Phase',2);put(self.d,'PendingSpawns',0)
  get(self.pc,'CampaignEnvironment').call_method('ApplyWeatherProfile',(0,))
  self.p.character_movement.disable_movement();nav=get(self.d,'StandardNav');base=u.NavigationSystemV1.project_point_to_navigation(self.world,u.Vector(-4180,2820,40),nav,None,u.Vector(500,500,150));assert base
  self.p.set_actor_location(base+u.Vector(-400,0,100),False,True)
  for kind in [0,1,2,3]:
   e=self.d.call_method('SpawnKind',(kind,base+u.Vector(0,0,95)));assert e,kind
   ai=e.get_controller()
   if ai.brain_component:ai.brain_component.stop_logic('Audio acceptance fixture')
   put(e,'Stopped',False);e.character_movement.stop_movement_immediately();yield .35
   count=get(e,'AudioFootstepCount');yield .3;self.check(f'Role {kind} idle stays silent',get(e,'AudioFootstepCount')==count)
   u.AudioMixerLibrary.start_recording_output(self.world,4,None)
   target=u.NavigationSystemV1.project_point_to_navigation(self.world,base+u.Vector(650,0,0),nav,None,u.Vector(500,500,150));ai.move_to_location(target,30);yield 2.4
   self.check(f'Role {kind} real navigation triggers supplied footsteps',get(e,'AudioFootstepCount')>count,dict(count=get(e,'AudioFootstepCount')-count,sound=str(get(e,'AudioLastSound'))))
   u.AudioMixerLibrary.stop_recording_output(self.world,u.AudioRecordingExportType.WAV_FILE,'enemy-footsteps-after-role'+str(kind),str(OUT),None,None)
   ai.stop_movement();e.character_movement.stop_movement_immediately();yield .2
   count=get(e,'AudioFootstepCount');yield .3;self.check(f'Role {kind} stops footsteps when stationary',get(e,'AudioFootstepCount')==count)
   e.call_method('StopEnemy');e.destroy_actor();yield .15
  att=u.load_asset('/Game/Alpha/ShopV2/Audio/ATT_Footsteps').get_editor_property('attenuation');sound_class=u.load_asset('/Game/Alpha/ShopV2/Audio/SC_EnemyFootsteps').get_editor_property('properties')
  self.check('Footstep class gain is 1.0 (+6.02 dB from 0.5)',sound_class.get_editor_property('volume')==1.)
  self.check('Spatialization and 25m total range retained',att.get_editor_property('attenuate') and att.get_editor_property('spatialize') and att.get_editor_property('attenuation_shape_extents').x+att.get_editor_property('falloff_distance')==2500)
  self.check('Occlusion remains audible at 0.65 gain',abs(att.get_editor_property('occlusion_volume_attenuation')-.65)<.001)
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'enemy-audio-campaign.json').write_text(json.dumps(dict(passed=ok,fixture='Four production enemy classes, actual navigation, isolated foreground mixer WAV output. Recording must be inspected separately; dispatch alone does not establish audibility.',results=self.results,error=error),indent=2));u.unregister_slate_post_tick_callback(self.handle);u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
audio_campaign=AudioCampaign()

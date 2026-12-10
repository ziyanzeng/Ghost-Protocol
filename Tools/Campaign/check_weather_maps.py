from check_campaign_route import Route,get,put,ROOT,OUT
from campaign_data import MAPS
from weather_profiles import WEATHER, RAIN_VOLUME
import unreal as u,time,json,traceback
class WeatherMaps(Route):
 def cases(self):
  self.refs();self.pc.call_method('BeginNewCampaign');yield from self.waitmode(9);self.pc.call_method('TryCampaignLogout');yield from self.waitmode(2);yield .3
  for mapindex,spec in enumerate(MAPS):
   if mapindex:
    self.refs();put(self.s,'Stage',mapindex*2+1);put(self.s,'TravelPending',True)
    lib=u.get_default_object(u.load_class(None,'/Script/UMG.WidgetLayoutLibrary'));lib.call_method('RemoveAllWidgets',(self.world,));u.GameplayStatics.open_level(self.world,spec['path']);yield .5;yield from self.waitmode(2,30);yield .3
   self.refs();put(self.p,'can_be_damaged',False)
   self.check(spec['name']+' real PIE world and environment actor',self.world.get_name()==spec['name'] and u.SystemLibrary.is_valid(get(self.pc,'CampaignEnvironment')))
   seed=[get(self.s,'WeatherRound'+str(n)) for n in range(1,13)]
   self.check('Weather pair differs for '+spec['name'],seed[mapindex*2]!=seed[mapindex*2+1],seed[mapindex*2:mapindex*2+2])
   env=get(self.pc,'CampaignEnvironment')
   pp=get(get(env,'EnvironmentPostProcess'),'settings')
   self.check(spec['name']+' Lumen GI and reflections override is active',pp.override_dynamic_global_illumination_method and pp.dynamic_global_illumination_method==u.DynamicGlobalIlluminationMethod.LUMEN and pp.override_reflection_method and pp.reflection_method==u.ReflectionMethod.LUMEN)
   for i,profile in enumerate(WEATHER):
    env.call_method('ApplyWeatherProfile',(i,));yield 2.3
    self.check(spec['name']+' '+profile['label']+' lighting active',get(env,'Sun').is_visible() and get(env,'Ambient').is_visible() and get(env,'SkyDome').is_visible() and get(env,'Sun').intensity>0)
    self.check(spec['name']+' '+profile['label']+' rain state matches',get(env,'RainActive')==(i in [2,5]) and get(env,'Rain').is_visible()==(i in [2,5]))
    self.check(spec['name']+' '+profile['label']+' rain gain halved',abs(get(get(env,'RainAudio'),'volume_multiplier')-RAIN_VOLUME)<.0001,get(get(env,'RainAudio'),'volume_multiplier'))
    rotation=get(get(env,'Sun'),'relative_rotation')
    self.check(spec['name']+' '+profile['label']+' key matches photographed sun or moon direction',abs(rotation.pitch-profile['pitch'])<.01 and abs((rotation.yaw-profile['yaw']+180)%360-180)<.01,str(rotation))
    self.check(spec['name']+' weather materials installed',get(env,'AppliedSurfaceCount')>0,get(env,'AppliedSurfaceCount'))
    self.shot(f'weather-saltline-{mapindex+1}-{i}-{spec["name"]}');yield .15
   # Reapply the actual saved selection after visual fixtures.
   self.pc.call_method('ApplyCampaignWeather')
  self.finish(True)
 def finish(self,ok,error=None):
  (OUT/'weather-maps.json').write_text(json.dumps(dict(passed=ok,fixture='Six actual PIE worlds; six lighting/weather states each. State assertions plus captured frames require visual review.',results=self.results,error=error),indent=2));u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();u.unregister_slate_post_tick_callback(self.handle)
weather_maps=WeatherMaps()

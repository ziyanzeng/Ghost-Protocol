"""The cinematic can wait for readiness; elapsed time alone never releases gameplay."""
from common import *
ENV='/Game/Alpha/Campaign/Weather/BP_SimulationEnvironment'
signature(C,'CanRevealCampaign',outputs=[param('Ready','bool')]);v(C,'CampaignReadyToReveal')
g=Graph(C,'CanRevealCampaign');g.set('CampaignReadyToReveal',False)
s=g.get('CampaignState');p=g.get('AlphaPlayer');d=g.get('AlphaDirector');e=g.get('CampaignEnvironment')
valid=both(g,g.get('AlphaReady'),both(g,g.valid(p),both(g,g.valid(d),g.valid(e))))
def check():
 name=g.do(GAME,'GetCurrentLevelName',bRemovePrefixString=True);wanted=g.pure(STR,'Conv_NameToString',InName=g.get('CampaignMapPath'));same=g.pure(STR,'EndsWith',SourceString=wanted,InSuffix=name,SearchCase='IgnoreCase')
 equipment=both(g,g.get('LoadoutInitialized',p,cls(P)),g.valid(g.get('Active Weapon Component',p,cls(P))))
 g.set('CampaignReadyToReveal',both(g,same,both(g,equipment,no(g,g.pure(NAV,'IsNavigationBeingBuiltOrLocked')))))
 for n in range(1,13):g.if_(eq(g,g.get('Stage',s,cls(G)),n),lambda n=n:g.set('CampaignReadyToReveal',both(g,g.get('CampaignReadyToReveal'),eq(g,g.get('Profile',e,cls(ENV)),g.get('WeatherRound'+str(n),s,cls(G))))))
g.if_(valid,check);g.ret(Ready=g.get('CampaignReadyToReveal'));g.build()
hook(C,'ConfirmCampaignDeparture','ApplyCampaignWeather');compile_save(C)
print('CAMPAIGN_LOADING_READINESS_DONE')

from campaign_copy import BRIEFINGS
signature(C,'ApplyV2Briefing');g=Graph(C,'ApplyV2Briefing')
for i,line in enumerate(BRIEFINGS,1):g.if_(eq(g,g.get('Stage',g.get('CampaignState'),cls(G)),i),lambda line=line:g.set('CampaignMessage','Mission Control: '+line))
g.build();hook(C,'LaunchCampaignRound','ApplyV2Briefing');compile_save(C)

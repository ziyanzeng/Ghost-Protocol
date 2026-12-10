"""Restore menu input after Alpha initialization overwrites the early UI director setup."""
from common import *
signature(C,'SyncCampaignInitialMenu')
g=Graph(C,'SyncCampaignInitialMenu')
def restore():
 actor=g.cast(g.do(GAME,'GetActorOfClass',ActorClass=cls(GUI)),cls(GUI))
 g.if_(g.valid(actor),lambda:g.call('ApplyFlow',actor,cls(GUI),Controller=g.self,Flow=0))
g.if_(both(g,g.get('CampaignInitialized'),both(g,eq(g,g.get('CampaignMode'),0),eq(g,g.get('FlowState'),0))),restore)
g.build();hook(C,'InitializeCampaign','SyncCampaignInitialMenu');compile_save(C)

# A transparent lore overlay sits at Z 90, above the menu at Z 80.
# Opacity zero does not disable descendant hit testing; informational text is never interactive.
signature(LORE,'DisableFeedHitTesting')
g=Graph(LORE,'DisableFeedHitTesting');g.if_(g.valid(g.get('Feed')),lambda:g.do(WT,'SetVisibility',self=g.get('Feed'),InVisibility='HitTestInvisible'));g.build()
if not any(n.get('function')=='DisableFeedHitTesting' for n in inspect_graph(LORE,'DrawFeed')['nodes']):
 prefix(LORE,'DrawFeed',lambda g:g.call('DisableFeedHitTesting'))
compile_save(LORE)

# Decorative canvas children never capture pointer input. Preserve every layout slot.
bp=u.load_asset('/Game/GroupD/UI/WBP_GameMenu');tree=u.find_object(bp,'WidgetTree')
for name in ['Backdrop','Vignette','AccentBar','Footer']:
 decoration=u.find_object(tree,name)
 if decoration:decoration.set_visibility(u.SlateVisibility.HIT_TEST_INVISIBLE)
u.find_object(tree,'Column').slot.set_z_order(10)
compile_save('/Game/GroupD/UI/WBP_GameMenu')

from ui_v2_common import *
signature(C,'RestoreCampaignMenuFocus')
g=Graph(C,'RestoreCampaignMenuFocus');gui=g.cast(g.do(GAME,'GetActorOfClass',ActorClass=cls(GUI)),cls(GUI));menu=g.get('Menu',gui,cls(GUI))
def restore():
 g.call('SetMode',menu,cls(MENU),NewMode=g.get('FlowState'),Stats='');g.do(WT,'SetVisibility',self=menu,InVisibility='Visible')
 g.do(UI,'SetInputMode_GameAndUIEx',PlayerController=g.self,InWidgetToFocus=menu,InMouseLockMode='DoNotLock',bHideCursorDuringCapture=False,bFlushInput=True);g.do(WT,'SetKeyboardFocus',self=menu)
g.if_(g.valid(menu),restore);g.build();hook(C,'CloseTestRecords','RestoreCampaignMenuFocus');compile_save(C)
print('NATIVE_MENU_RETURN_FOCUS_DONE')

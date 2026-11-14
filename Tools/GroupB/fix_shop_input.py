"""Incremental Group C menu integration. Saved gameplay remains Blueprint-only."""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
__name__='groupb_shop_input'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
exec((ROOT/'Tools/GroupB/revise_weapons.py').read_text())
exec((ROOT/'Tools/GroupB/revise_settings.py').read_text())
SHOP_PC='/Game/GroupC/Testing/BP_ShopTest_PlayerController'
SHOP_MENU='/Game/GroupC/UI/WBP_ShopMenu'
SHOP_ROW='/Game/GroupC/UI/WBP_ShopItemRow'

def fix_shop_input():
    for bp in [WEAPON,CPC,SHOP_PC,SHOP_ROW]:
        f=ROOT/'Content'/pathlib.Path(bp.removeprefix('/Game/')).with_suffix('.uasset')
        f.chmod(f.stat().st_mode|0o200)
    var(WEAPON,'InputBlockedByMenu','bool','false')
    press_trigger_revision()
    signature(CPC,'OnSettingsOpening',delegate=True)
    signature(SHOP_PC,'SetShopInputBlocked',[param('Blocked','bool')])
    g=Graph(SHOP_PC,'SetShopInputBlocked');pawn=g.pure(CTRL,'K2_GetPawn')
    def block():
        player=g.cast(pawn,cls(CP))
        def weapon(w,i):
            def valid():
                g.set('InputBlockedByMenu',g.inp('Blocked'),w,cls(WEAPON))
                g.call('AbortFiring',w,cls(WEAPON));g.call('ReleaseTrigger',w,cls(WEAPON))
            g.if_(g.valid(w),valid)
        g.each(g.get('Owned Weapons',player,cls(SHOOTER)),weapon)
    g.if_(g.valid(pawn),block);g.build()
    g=Graph(SHOP_PC,'OpenShop')
    def open_():
        g.call('SetShopInputBlocked',Blocked=True)
        widget=g.do(WLIB,'Create',WidgetType=cls(SHOP_MENU),OwningPlayer=g.self)
        g.set('ActiveShopMenu',g.cast(widget,cls(SHOP_MENU)))
        g.do(WIDGET,'AddToViewport',self=widget,ZOrder=50)
        g.do(WLIB,'SetInputMode_GameAndUIEx',PlayerController=g.self,InWidgetToFocus=widget,bHideCursorDuringCapture=False,bFlushInput=True)
        g.set('bShowMouseCursor',True,owner=PCAPI)
        g.do(CTRL,'ResetIgnoreLookInput');g.do(CTRL,'SetIgnoreLookInput',bNewLookInput=True)
    allowed=and_(g,not_(g,g.get('SettingsOpen',owner=cls(CPC))),not_(g,g.valid(g.get('ActiveShopMenu'))))
    g.if_(and_(g,allowed,g.call('CanUseShop',owner=cls(CPC)).out('CanInteract')),open_);g.build()
    g=Graph(SHOP_PC,'CloseShop')
    g.if_(g.valid(g.get('ActiveShopMenu')),lambda:g.do('/Script/UMG.Widget','RemoveFromParent',self=g.get('ActiveShopMenu')))
    g.set('ActiveShopMenu','None');g.call('SetShopInputBlocked',Blocked=False)
    g.do(CTRL,'ResetIgnoreLookInput')
    def gameplay():
        g.set('bShowMouseCursor',False,owner=PCAPI)
        g.do(WLIB,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True)
    # A range/death callback must not take focus away from an active Settings page.
    g.if_(not_(g,g.get('SettingsOpen',owner=cls(CPC))),gameplay);g.build()
    # Notify before creating Settings. The shop closes first; menus never stack.
    nodes=next(x for x in run('inspect',CPC)['graphs'] if x['name']=='ToggleSettings')['nodes']
    if not any('OnSettingsOpening' in n['title'].replace(' ','') for n in nodes):
        create=next(n for n in nodes if n.get('function')=='Create')
        g=Graph(CPC,'ToggleSettings');g.tail=[]
        notify=g.node('delegate',name='OnSettingsOpening',**{'class':cls(CPC)})
        for e in create['edges']:
            if e['direction']=='in' and e['pin']=='execute':g.links.append([e['node'],e['other_pin'],notify.node,'execute'])
        g.links.append([notify.node,'then',create['id'],'execute']);g.build(clear=False)
    nodes=event_nodes(SHOP_PC)
    if not any(n['title'].startswith('CloseShopForSettings\n') for n in nodes):
        event=next(n for n in nodes if n['title']=='Event BeginPlay')
        g=Graph(SHOP_PC);callback=g.node('custom',name='CloseShopForSettings');g.tail=[callback.out('then')];g.call('CloseShop')
        g.tail=[Pin(event['id'],'then')]
        binding=g.exec(g.bind(g.node('add_delegate',name='OnSettingsOpening',**{'class':cls(CPC)}),{'self':g.self,'Delegate':callback.out('OutputDelegate')}))
        for e in event['edges']:
            if e['direction']=='out' and e['pin']=='then':g.links.append([binding.node,'then',e['node'],e['other_pin']])
        g.build(clear=False)
    # A successful purchase equips a newly created weapon while the menu is up.
    # Apply the same input block to that weapon before the click handler returns.
    nodes=event_nodes(SHOP_ROW)
    if not any(n.get('function')=='SetShopInputBlocked' for n in nodes):
        buy=next(n for n in nodes if n.get('function')=='TryBuyItem')
        g=Graph(SHOP_ROW);g.tail=[Pin(buy['id'],'then')]
        pc=g.cast(g.pure(WIDGET,'GetOwningPlayer'),cls(SHOP_PC))
        block=g.call('SetShopInputBlocked',pc,cls(SHOP_PC),Blocked=True)
        for e in buy['edges']:
            if e['direction']=='out' and e['pin']=='then':g.links.append([block.node,'then',e['node'],e['other_pin']])
        g.build(clear=False)
    for bp in [CPC,SHOP_PC,SHOP_ROW,WEAPON]:assert unreal.EditorAssetLibrary.save_asset(bp,only_if_is_dirty=False)

fix_shop_input()

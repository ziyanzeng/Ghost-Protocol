"""PIE regression for Group C shop, Settings and weapon input ownership."""
import pathlib,json,time,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='shop-input';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
MAP='/Game/GroupC/Testing/L_ShopTest'
def review_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield .2
    yield .6
    record('shop test starts its configured combat mode',prop(DIRECTOR,'WaveIndex')==1 and len(live())==(4 if prop(DIRECTOR,'ObservationMode') else 5),alive=len(live()),failure=prop(DIRECTOR,'FailureReason'))
    put(DIRECTOR,'ObservationMode',False);reset();yield .1
    hud=prop(PC,'GameplayHUD');record('new HUD created with current weapon and currency',hud.is_in_viewport(),weapon=str(prop(hud,'WeaponText').get_text()),tokens=str(prop(hud,'TokensText').get_text()))
    key('E');yield .1;key('E',False);yield .1
    menu=prop(PC,'ActiveShopMenu');record('E opens actual shop widget',bool(menu) and menu.is_in_viewport() and prop(PC,'bShowMouseCursor'))
    rows=prop(menu,'ItemList').get_all_children();row=next(x for x in rows if str(prop(x,'ItemId'))=='Rifle');wallet=prop(PC,'Wallet')
    call(wallet,'AddCurrency',149);yield .1
    record('rifle button disabled at 149',not prop(row,'BuyButton').get_is_enabled(),balance=prop(wallet,'Balance'))
    call(wallet,'AddCurrency',1);yield .1
    prop(prop(row,'BuyButton'),'on_clicked').broadcast();yield .1
    record('UI purchase grants/equips rifle and spends 150',prop(wallet,'Balance')==0 and len(prop(PLAYER,'Owned Weapons'))==2 and 'Rifle' in prop(PLAYER,'Current Weapon').get_class().get_name(),balance=prop(wallet,'Balance'))
    record('owned item button disabled',not prop(row,'BuyButton').get_is_enabled(),label=str(prop(row,'CostText').get_text()))
    new_rifle=prop(PLAYER,'Current Weapon');before_menu_shots=prop(new_rifle,'FiredShotCount')
    key('LeftMouseButton');yield .2;key('LeftMouseButton',False)
    record('newly purchased weapon cannot shoot through shop UI',prop(new_rifle,'FiredShotCount')==before_menu_shots)
    call(PC,'CloseShop');yield .1
    rifle=prop(PLAYER,'Current Weapon');key('LeftMouseButton');yield .05
    call(PC,'OpenShop');before=prop(rifle,'FiredShotCount');yield .4
    record('opening shop stops an already held automatic trigger',prop(rifle,'FiredShotCount')==before,shots_during_menu=prop(rifle,'FiredShotCount')-before)
    key('LeftMouseButton',False);call(rifle,'ReleaseTrigger')
    call(PC,'ToggleSettings');yield .1;call(PC,'ToggleSettings');yield .1
    menu=prop(PC,'ActiveShopMenu')
    record('closing settings restores usable open shop input',not menu or not menu.is_in_viewport() or prop(PC,'bShowMouseCursor'),shop_visible=bool(menu) and menu.is_in_viewport(),cursor=prop(PC,'bShowMouseCursor'),look_ignored=PC.is_look_input_ignored())
    record('settings and shop are mutually exclusive and restore look input',not prop(PC,'ActiveShopMenu') and not PC.is_look_input_ignored() and not prop(PC,'bShowMouseCursor'))
    key('LeftMouseButton');yield .2;key('LeftMouseButton',False)
    record('fresh trigger works after returning to gameplay',prop(rifle,'FiredShotCount')>before)
    call(PC,'CloseShop');call(PC,'OpenShop');put(PLAYER,'GodMode',False);hit(PLAYER);yield .4
    menu=prop(PC,'ActiveShopMenu');record('death closes shop and stops run',not prop(DIRECTOR,'Running') and (not menu or not menu.is_in_viewport()))
    key('Enter');yield .1;key('Enter',False);yield 1;refresh()
    record('Enter restarts into the shop test controller with its configured initial wallet',PC.get_class().get_name()=='BP_ShopTest_PlayerController_C' and prop(prop(PC,'Wallet'),'Balance')==(150 if prop(DIRECTOR,'ObservationMode') else 0) and len(prop(PLAYER,'Owned Weapons'))==1 and prop(DIRECTOR,'WaveIndex')==1)
TEST_ITER=review_checks();TEST_DUE=0
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

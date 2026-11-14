"""Input-driven reload/settings regression. Direct fixtures isolate state boundaries."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='weapons';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
WBASE='/Game/Variant_Shooter/Blueprints/Pickups/BP_ShooterWeaponBase'
def set_ammo(weapon,count):
    unreal.get_default_object(unreal.SystemLibrary.static_class()).call_method('SetIntPropertyByName',(weapon,'Current Bullets',count))

def weapon_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield .2
    call(DIRECTOR,'ResetRun');put(PLAYER,'GodMode',True);call(PC,'ResetPreferences')
    pistol=prop(PLAYER,'Current Weapon');prefs=(prop(PC,'SensitivityX'),prop(PC,'SensitivityY'))
    record('fresh pistol has eighteen rounds and default 0.1 sensitivity',prop(pistol,'Current Bullets')==18 and prop(pistol,'Mag Size')==18 and all(abs(v-.1)<.000001 for v in prefs),ammo=prop(pistol,'Current Bullets'),sensitivity=prefs)
    shot=prop(pistol,'FiredShotCount');key('LeftMouseButton');yield .15;key('LeftMouseButton',False);yield .2
    record('real trigger shoots once and consumes one round',prop(pistol,'FiredShotCount')==shot+1 and prop(pistol,'Current Bullets')==17)
    key('R');yield .1;key('R',False);yield .2
    remaining=prop(pistol,'ReloadEndsAt')-unreal.GameplayStatics.get_time_seconds(WORLD)
    record('R starts two-second reload without filling early',prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==17 and 1.5<remaining<2)
    call(pistol,'CompleteReload');record('early or stale completion cannot fill before deadline',prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==17)
    shot=prop(pistol,'FiredShotCount');key('LeftMouseButton');yield .1;key('LeftMouseButton',False)
    record('reload blocks firing',prop(pistol,'FiredShotCount')==shot)
    key('Escape');yield .1;key('Escape',False);yield .2
    t=unreal.GameplayStatics.get_time_seconds(WORLD);yield 2.1
    record('Escape opens actual UMG menu and freezes reload/world clock',prop(PC,'SettingsOpen') and unreal.GameplayStatics.is_game_paused(WORLD) and prop(PC,'SettingsWidget').is_in_viewport() and prop(pistol,'Reloading') and abs(unreal.GameplayStatics.get_time_seconds(WORLD)-t)<.05)
    # Exercise the actual widget's bound Blueprint delegates, independently of OS mouse delivery.
    menu=prop(PC,'SettingsWidget')
    slider_x=prop(menu,'XSlider');slider_y=prop(menu,'YSlider')
    prop(slider_x,'on_value_changed').broadcast(.35);prop(slider_y,'on_value_changed').broadcast(.8)
    record('UMG slider delegates independently update live X/Y settings',abs(prop(PC,'SensitivityX')-.35)<.001 and abs(prop(PC,'SensitivityY')-.8)<.001)
    prop(prop(menu,'ResetButton'),'on_clicked').broadcast()
    record('UMG restore button resets both sliders and settings',all(abs(v-.1)<.000001 for v in [prop(PC,'SensitivityX'),prop(PC,'SensitivityY'),slider_x.get_value(),slider_y.get_value()]))
    prop(slider_x,'on_value_changed').broadcast(.35);prop(slider_y,'on_value_changed').broadcast(.8)
    prop(prop(menu,'CloseButton'),'on_clicked').broadcast()
    record('UMG save/resume button removes menu and unpauses',not prop(PC,'SettingsOpen') and not menu.is_in_viewport() and not unreal.GameplayStatics.is_game_paused(WORLD) and prop(PC,'SettingsSaved'))
    yield 2.1
    record('resume completes reload and leaves weapon idle',not prop(PC,'SettingsOpen') and not prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==18 and not prop(pistol,'Is Firing'))
    # Empty magazine starts reload, held trigger cannot resume after it completes.
    set_ammo(pistol,1);shot=prop(pistol,'FiredShotCount');key('LeftMouseButton');yield .2
    record('empty magazine begins reload at zero rounds',prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==0)
    yield 2.2;record('held trigger does not fire after automatic reload',prop(pistol,'Current Bullets')==18 and prop(pistol,'FiredShotCount')==shot+1)
    key('LeftMouseButton',False);yield .1;key('LeftMouseButton');yield .1;key('LeftMouseButton',False)
    record('fresh press fires after reload',prop(pistol,'FiredShotCount')==shot+2)
    # Economy and real Q route remain the equipment authority.
    call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse');move_player();call(prop(PC,'Wallet'),'AddCurrency',150)
    key('E');yield .1;key('E',False);yield .2
    rifle=prop(PLAYER,'Current Weapon');record('purchase grants forty-round rifle',len(prop(PLAYER,'Owned Weapons'))==2 and prop(rifle,'Current Bullets')==40 and prop(rifle,'SupportsFireModes'))
    key('Q');yield .1;key('Q',False);yield .1
    set_ammo(pistol,11);key('R');yield .1;key('R',False);yield 1.6
    key('Q');yield .1;key('Q',False);yield .5
    record('swap near reload completion cancels it without granting ammo',not prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==11 and prop(PLAYER,'Current Weapon')==rifle)
    key('Q');yield .1;key('Q',False);yield .1
    record('equipping partial magazine preserves its rounds',prop(PLAYER,'Current Weapon')==pistol and prop(pistol,'Current Bullets')==11)
    key('Q');yield .1;key('Q',False);set_ammo(pistol,0);yield .1
    key('Q');yield .1;key('Q',False)
    record('equipping empty weapon starts a full reload',prop(PLAYER,'Current Weapon')==pistol and prop(pistol,'Reloading') and prop(pistol,'Current Bullets')==0 and prop(pistol,'ReloadEndsAt')-unreal.GameplayStatics.get_time_seconds(WORLD)>1.7,ammo=prop(pistol,'Current Bullets'),reloading=prop(pistol,'Reloading'))
    yield 2.1
    # Actual mouse input must be independently scaled once, not inherited twice.
    deltas=[]
    for x,y in [(1,1),(.5,1),(1,.5)]:
        call(PC,'ApplySensitivity',x,y);PC.set_control_rotation(unreal.Rotator());yield .1
        run('test_input',key='MouseX',value=4);run('test_input',key='MouseY',value=4);yield .1
        rot=PC.get_control_rotation();deltas.append((rot.yaw,rot.pitch if rot.pitch<180 else rot.pitch-360))
    record('actual mouse X/Y sensitivity applies once and independently',all(abs(v)>.001 for v in deltas[0]) and abs(deltas[1][0]/deltas[0][0]-.5)<.05 and abs(deltas[1][1]/deltas[0][1]-1)<.05 and abs(deltas[2][0]/deltas[0][0]-1)<.05 and abs(deltas[2][1]/deltas[0][1]-.5)<.05,deltas=deltas)
    call(PC,'ApplySensitivity',.35,.8);call(PC,'SavePreferences')
    key('R');yield .1;key('R',False);yield .2;key('Enter');yield .1;key('Enter',False);yield 1.2;refresh()
    pistol=prop(PLAYER,'Current Weapon')
    record('restart clears reload/weapons/economy while retaining saved preferences',prop(pistol,'Current Bullets')==18 and not prop(pistol,'Reloading') and len(prop(PLAYER,'Owned Weapons'))==1 and prop(prop(PC,'Wallet'),'Balance')==0 and abs(prop(PC,'SensitivityX')-.35)<.001 and abs(prop(PC,'SensitivityY')-.8)<.001)
    call(PC,'ApplySensitivity',*prefs);call(PC,'SavePreferences');set_ammo(pistol,3);call(pistol,'BeginReload');yield .2
    put(PLAYER,'GodMode',False);hit(PLAYER);yield .2
    record('death cancels active reload and all firing',not prop(pistol,'Reloading') and not prop(pistol,'WeaponActive') and not prop(pistol,'Is Firing') and not prop(DIRECTOR,'Running'))
    yield 2.2;record('dead weapon does not receive a late refill',prop(pistol,'Current Bullets')==3)
TEST_ITER=weapon_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

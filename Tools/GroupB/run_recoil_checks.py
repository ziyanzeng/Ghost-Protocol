"""Input-driven firing modes and actual view/trajectory regression in PIE."""
import pathlib,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve();CHECK_SUITE='recoil';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())
def set_ammo(w,count):unreal.get_default_object(unreal.SystemLibrary.static_class()).call_method('SetIntPropertyByName',(w,'Current Bullets',count))
def pitch():
    p=PC.get_control_rotation().pitch
    return p if p<180 else p-360

def recoil_checks():
    while True:
        refresh()
        if PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted'):break
        yield .2
    put(PLAYER,'GodMode',True);call(DIRECTOR,'ResetRun');call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')
    call(prop(PC,'Wallet'),'AddCurrency',150);key('E');yield .1;key('E',False);yield .1
    w=prop(PLAYER,'Current Weapon');record('purchased rifle defaults to automatic',prop(w,'FireMode')==2)
    key('B');yield .1;key('B',False);yield .1
    before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .8
    record('semi mode fires once while held',prop(w,'FireMode')==0 and prop(w,'FiredShotCount')==before+1)
    key('LeftMouseButton',False);yield .1;key('LeftMouseButton');yield .1;key('LeftMouseButton',False);yield .3
    record('semi new press fires next shot',prop(w,'FiredShotCount')==before+2)
    key('B');yield .08;key('B',False);yield .1
    before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .7
    record('burst held fires only one two-round group',prop(w,'FireMode')==1 and prop(w,'FiredShotCount')==before+2)
    key('LeftMouseButton',False);yield .1;before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .03;key('LeftMouseButton',False);yield .3
    record('burst completes second shot after release',prop(w,'FiredShotCount')==before+2)
    yield .35;before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .03;key('LeftMouseButton',False)
    yield .02;put(w,'NextAllowedShot',0);key('LeftMouseButton');yield .3;key('LeftMouseButton',False)
    record('new press cannot restart an in-progress burst even at expired cooldown',prop(w,'FiredShotCount')==before+2)
    yield .35;before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .03;key('LeftMouseButton',False);key('B');yield .03;key('B',False);yield .25
    record('mode change cancels pending burst without erasing cooldown',prop(w,'FireMode')==2 and prop(w,'FiredShotCount')==before+1 and not prop(w,'Is Firing'))
    yield .4;before=prop(w,'FiredShotCount');key('LeftMouseButton');yield 1.05;key('LeftMouseButton',False);yield .05
    count=prop(w,'FiredShotCount')-before;record('automatic runs near 400 RPM and stops on release',7<=count<=8 and not prop(w,'Is Firing'),shots=count)
    yield .4;record('automatic recoil raises real view and accumulates',pitch()>2 and prop(PLAYER,'RecoilDebtPitch')>1,pitch=pitch(),debt=prop(PLAYER,'RecoilDebtPitch'))
    # Cancel burst by equipment, then return to it: mode and partial magazine survive.
    call(w,'CycleFireMode');call(w,'CycleFireMode');yield .1
    before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .03;key('LeftMouseButton',False);key('Q');yield .1;key('Q',False);yield .2
    record('swap cancels second burst round',prop(w,'FiredShotCount')==before+1 and not prop(w,'WeaponActive'))
    key('Q');yield .1;key('Q',False);yield .2
    record('reequipped rifle retains selected mode',prop(PLAYER,'Current Weapon')==w and prop(w,'FireMode')==1)
    set_ammo(w,1);before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .3;key('LeftMouseButton',False)
    record('one-round burst fires once and starts reload',prop(w,'FiredShotCount')==before+1 and prop(w,'Reloading') and prop(w,'Current Bullets')==0)
    end=prop(w,'ReloadEndsAt');key('B');yield .1;key('B',False)
    record('mode change during reload preserves its deadline',prop(w,'Reloading') and prop(w,'ReloadEndsAt')==end)
    yield 2.1
    # Compare identical kick with very different mouse sensitivities.
    call(w,'CycleFireMode');yield .4
    kicks=[]
    for sensitivity in [.1,2.0]:
        put(PLAYER,'RecoilDebtPitch',0);put(PLAYER,'RecoilDebtYaw',0);PC.set_control_rotation(unreal.Rotator());yield .1
        call(PC,'ApplySensitivity',sensitivity,sensitivity);key('LeftMouseButton');yield .035;key('LeftMouseButton',False)
        kicks.append(pitch());yield .6
    record('actual recoil is independent of mouse sensitivity',all(abs(k-.65)<.08 for k in kicks),pitch_kicks=kicks)
    call(PC,'ResetPreferences');PC.set_control_rotation(unreal.Rotator());yield .15
    key('LeftMouseButton');yield .04;key('LeftMouseButton',False)
    debt=prop(PLAYER,'RecoilDebtPitch');before=pitch()
    # Actual control-input compensation consumes debt; recovery never restores a world heading.
    run('test_input',key='MouseY',value=-debt/.35/prop(PC,'SensitivityY'));yield .06
    compensated=pitch();yield .7
    record('player pull-down cancels recoil debt without later overshoot',abs(prop(PLAYER,'RecoilDebtPitch'))<.02 and abs(pitch()-compensated)<.08,pitch_after=pitch(),compensated=compensated)
    # Trajectory uses pre-kick view, while the next shot follows the changed view.
    call(w,'CycleFireMode');call(w,'CycleFireMode');set_ammo(w,40)
    put(PLAYER,'RecoilDebtPitch',0);put(PLAYER,'RecoilDebtYaw',0);PC.set_control_rotation(unreal.Rotator());yield .15
    key('LeftMouseButton');yield .03
    v=prop(w,'LastAimDirection');first=unreal.Vector(v.x,v.y,v.z);yield .16
    second=prop(w,'LastAimDirection');spread=prop(w,'LastSpreadDirection');key('LeftMouseButton',False);yield .1
    record('next projectile aim follows actual recoil and spread stays in cone',second.z>first.z+.01 and (spread-second).length()<.006,first=str(first),second=str(second),spread=str(spread))
    # Real world caps: schedule/recovery measured in game time, not the render frame.
    for fps in [30,60,120]:
        unreal.SystemLibrary.execute_console_command(WORLD,'t.MaxFPS '+str(fps));yield .4
        set_ammo(w,40);before=prop(w,'FiredShotCount');key('LeftMouseButton');start=unreal.GameplayStatics.get_time_seconds(WORLD);yield 1.05;key('LeftMouseButton',False);yield .03
        elapsed=unreal.GameplayStatics.get_time_seconds(WORLD)-start;count=prop(w,'FiredShotCount')-before
        record('automatic timing at '+str(fps)+' FPS',abs(count-(1+elapsed/.15))<=1.6,shots=count,seconds=elapsed)
        yield .4
        put(PLAYER,'RecoilDebtPitch',6);put(PLAYER,'RecoilDebtYaw',0);put(PLAYER,'RecoilRecoveryRate',3);put(PLAYER,'LastRecoilTime',-100)
        rot=unreal.Rotator(pitch=20);PC.set_control_rotation(rot);put(PLAYER,'ManagedView',rot)
        start=unreal.GameplayStatics.get_time_seconds(WORLD);yield .5
        elapsed=unreal.GameplayStatics.get_time_seconds(WORLD)-start;recovered=6-prop(PLAYER,'RecoilDebtPitch')
        record('recovery rate at '+str(fps)+' FPS',abs(recovered-3*elapsed)<.2,recovered=recovered,seconds=elapsed)
    unreal.SystemLibrary.execute_console_command(WORLD,'t.MaxFPS 60')
    # Menu cancels a queued burst and requires a fresh press afterwards.
    call(w,'CycleFireMode');call(w,'CycleFireMode');yield .4;before=prop(w,'FiredShotCount')
    key('LeftMouseButton');yield .03;key('Escape');yield .1;key('Escape',False);key('LeftMouseButton',False);yield .2
    key('Escape');yield .1;key('Escape',False);yield .4
    record('settings menu cancels unfinished burst and does not resume firing',prop(w,'FiredShotCount')==before+1 and not prop(w,'Is Firing'))
    yield .4;before=prop(w,'FiredShotCount');key('LeftMouseButton');yield .03
    key('Escape');yield .1;key('Escape',False);yield .2
    key('Escape');yield .1;key('Escape',False);yield .4
    record('holding mouse through menu close cannot resume shooting',prop(w,'FiredShotCount')==before+1 and not prop(w,'Is Firing'))
    key('LeftMouseButton',False);yield .1
    key('Enter');yield .1;key('Enter',False);yield 1;refresh()
    record('restart removes old rifle and all recoil state',len(prop(PLAYER,'Owned Weapons'))==1 and prop(PLAYER,'RecoilDebtPitch')==0 and prop(PLAYER,'ShotStreak')==0)
    call(DIRECTOR,'ResetRun')
TEST_ITER=recoil_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP);unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

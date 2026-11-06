"""Cold-load PIE regression; requires only built-in Python/editor scripting plugins.

Open L_GroupB_AITest and execute this script in a fresh editor session. It resets
the test run. No GroupBEditor authoring plugin is required.
"""
import json
import pathlib
import time
import traceback
import unreal

ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
QUEUE=ROOT/'Saved/GroupB'
QUEUE.mkdir(parents=True,exist_ok=True)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
__name__='groupb_checks'
exec((ROOT/'Tools/GroupB/build_assets.py').read_text())
for name in ['runtime-checks.json','runtime-checks-error.txt','functional-result.json']:
    (QUEUE/name).unlink(missing_ok=True)
CHECK_PHASE=0
CHECK_DUE=0
CHECK_STARTED=time.time()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()

def oversee_checks(delta):
    global CHECK_PHASE,CHECK_DUE
    try:
        world=unreal.EditorLevelLibrary.get_game_world()
        if world is None:return
        now=unreal.GameplayStatics.get_time_seconds(world)
        if CHECK_PHASE==0 and now>1:
            CHECK_PHASE=1
            exec((ROOT/'Tools/GroupB/runtime_checks.py').read_text(),globals())
        elif CHECK_PHASE==1 and (QUEUE/'runtime-checks.json').exists():
            # Call the native console route: invoking the manager CDO directly
            # from Python has an invalid editor-world context in UE 5.8.
            unreal.SystemLibrary.execute_console_command(world,'ftest start')
            CHECK_PHASE=2;CHECK_DUE=now+3
        elif CHECK_PHASE==2 and now>CHECK_DUE:
            tests=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.FunctionalTest)
            report=[dict(test=t.get_name(),result=str(t.get_editor_property('result')),
                passed=t.get_editor_property('result')==unreal.FunctionalTestResult.SUCCEEDED,
                received_events=t.get_editor_property('ReceivedEvents'),
                payload_valid=t.get_editor_property('PayloadValid')) for t in tests]
            (QUEUE/'functional-result.json').write_text(json.dumps(report,indent=2))
            reset();PC.set_control_rotation(unreal.Rotator(pitch=-5,yaw=180,roll=0))
            for kind,xyz in enumerate([(500,-420,96),(480,-140,96),(480,140,96),(500,420,96)]):
                enemy=spawn(kind,xyz);enemy.character_movement.disable_movement()
            CHECK_PHASE=3;CHECK_DUE=now+1
        elif CHECK_PHASE==3 and now>CHECK_DUE:
            unreal.SystemLibrary.execute_console_command(world,'Shot filename='+str(QUEUE/'gameplay.png')+' -nosuffix',PC)
            CHECK_PHASE=4;CHECK_DUE=now+2
        elif CHECK_PHASE==4 and now>CHECK_DUE:
            reset(auto=True)
            unreal.unregister_slate_post_tick_callback(CHECK_HANDLE)
        if time.time()-CHECK_STARTED>240:raise TimeoutError('Group B runtime checks exceeded four minutes')
        if (QUEUE/'runtime-checks-error.txt').exists():raise RuntimeError((QUEUE/'runtime-checks-error.txt').read_text())
    except Exception:
        (QUEUE/'checks-launch-error.txt').write_text(traceback.format_exc())
        unreal.unregister_slate_post_tick_callback(CHECK_HANDLE)

CHECK_HANDLE=unreal.register_slate_post_tick_callback(oversee_checks)

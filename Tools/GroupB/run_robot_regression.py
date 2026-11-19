"""Run robot presentation and retained gameplay suites in a fresh PIE world; preserve separate evidence."""
import pathlib,time,json,traceback,unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
REGRESSION_SUITES=globals().get('ROBOT_REGRESSION_SUITES',[('robots','run_robot_checks.py','robots-checks'),('tactical','run_tactical_checks.py','tactical-checks'),('shop-input','run_shop_input_checks.py','shop-input-checks'),('weapons','run_weapon_checks.py','weapons-checks'),('recoil','run_recoil_checks.py','recoil-checks'),('robot-stress','run_robot_stress_checks.py','robot-stress-checks'),('robot-clearance','run_robot_clearance_checks.py','robot-clearance-checks')])
REGRESSION_INDEX=0;REGRESSION_STATE='start';REGRESSION_DUE=time.monotonic()+.5;REGRESSION_RESULTS=[];REGRESSION_STARTED=time.monotonic()
REGRESSION_OUT=ROOT/'Saved/GroupB'
for stale in ['robot-regression.json','robot-regression-error.txt','robot-regression-progress.json']:
    (REGRESSION_OUT/stale).unlink(missing_ok=True)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
def regression_tick(dt):
    global REGRESSION_INDEX,REGRESSION_STATE,REGRESSION_DUE,REGRESSION_SUITE_STARTED,COMBAT_CHECKS_AUTORUN,CHECK_SUITE
    if time.monotonic()<REGRESSION_DUE:return
    try:
        if REGRESSION_INDEX==len(REGRESSION_SUITES):
            (REGRESSION_OUT/'robot-regression.json').write_text(json.dumps(dict(passed=all(r['passed'] for r in REGRESSION_RESULTS),suites=REGRESSION_RESULTS,seconds=time.monotonic()-REGRESSION_STARTED),indent=2))
            unreal.unregister_slate_post_tick_callback(REGRESSION_HANDLE);return
        label,script,output=REGRESSION_SUITES[REGRESSION_INDEX]
        if REGRESSION_STATE=='start':
            if unreal.EditorLevelLibrary.get_game_world() is not None:return
            (REGRESSION_OUT/(output+'.json')).unlink(missing_ok=True)
            (REGRESSION_OUT/('combat-playthrough-error.txt' if label=='playthrough' else output+'-error.txt')).unlink(missing_ok=True)
            COMBAT_CHECKS_AUTORUN=True;CHECK_SUITE=label
            exec((ROOT/'Tools/GroupB'/script).read_text(),globals())
            REGRESSION_STATE='wait';REGRESSION_SUITE_STARTED=time.monotonic()
            (REGRESSION_OUT/'robot-regression-progress.json').write_text(json.dumps(dict(active=label,completed=REGRESSION_RESULTS),indent=2));return
        result=REGRESSION_OUT/(output+'.json')
        error=REGRESSION_OUT/('combat-playthrough-error.txt' if label=='playthrough' else output+'-error.txt')
        if result.exists() or error.exists() or time.monotonic()-REGRESSION_SUITE_STARTED>490:
            if result.exists():
                data=json.loads(result.read_text());REGRESSION_RESULTS.append(dict(suite=label,passed=data['passed'],checks=len(data.get('checks',[])),report=result.name))
            else:REGRESSION_RESULTS.append(dict(suite=label,passed=False,error=error.read_text() if error.exists() else 'timeout'))
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            REGRESSION_INDEX+=1;REGRESSION_STATE='start';REGRESSION_DUE=time.monotonic()+.5
    except Exception:
        (REGRESSION_OUT/'robot-regression-error.txt').write_text(traceback.format_exc());unreal.unregister_slate_post_tick_callback(REGRESSION_HANDLE)
REGRESSION_HANDLE=unreal.register_slate_post_tick_callback(regression_tick)

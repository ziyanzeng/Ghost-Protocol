"""Editor-only local command queue for reproducible Blueprint authoring and PIE checks."""
import json
import pathlib
import traceback
import unreal

unreal.EditorPythonScripting.set_keep_python_script_alive(True)

ROOT = pathlib.Path(unreal.Paths.project_dir()).resolve()
QUEUE = ROOT / 'Saved' / 'GroupB'
QUEUE.mkdir(parents=True, exist_ok=True)
STATE = {'root': str(ROOT), 'ready': True}
(QUEUE / 'ready.json').write_text(json.dumps(STATE))

def process_command(delta):
    command = QUEUE / 'command.py'
    if command.exists():
        code = command.read_text()
        command.unlink()
        try:
            exec(compile(code, str(command), 'exec'), globals())
            (QUEUE / 'result.json').write_text(json.dumps({'ok': True}))
        except Exception:
            error = traceback.format_exc()
            unreal.log_error(error)
            (QUEUE / 'result.json').write_text(json.dumps({'ok': False, 'error': error}))

SESSION_CALLBACK = unreal.register_slate_post_tick_callback(process_command)

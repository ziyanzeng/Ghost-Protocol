"""PIE screenshots of each flow state (with UI) for visual review.

Captures: start screen, combat, near a barrier, pause, death. Screenshots land in
Saved/GroupD/Shots/<name>.png. Result manifest: Saved/GroupD/Shots/manifest.json
"""
import json, time, shutil
from pathlib import Path
import unreal
ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
SHOTS = ROOT / 'Saved/GroupD/Shots'
SHOTS.mkdir(parents=True, exist_ok=True)
for f in SHOTS.glob('*.png'):
    f.unlink()
SCREEN_DIR = ROOT / 'Saved/Screenshots'
GS = unreal.GameplayStatics
BARRIER = unreal.load_class(None, '/Game/GroupD/Progression/BP_ProgressionBarrier.BP_ProgressionBarrier_C')
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = dict(step=0, t=time.monotonic(), shots=[], pending=None, seen=set())


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def newest():
    files = [p for p in SCREEN_DIR.rglob('*.png')] if SCREEN_DIR.exists() else []
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def shoot(w, name):
    st['before'] = newest()
    st['pending'] = name
    unreal.SystemLibrary.execute_console_command(w, 'shot showui')


def collect():
    n = newest()
    if n and n != st.get('before'):
        dst = SHOTS / (st['pending'] + '.png')
        shutil.copy(n, dst)
        st['shots'].append(st['pending'])
        st['pending'] = None
        return True
    return False


def finish(error=None):
    (SHOTS / 'manifest.json').write_text(json.dumps(dict(shots=st['shots'], error=error), indent=1))
    if world():
        LES.editor_request_end_play()
    unreal.unregister_slate_post_tick_callback(handle)


PLAN = ['start', 'combat', 'barrier', 'pause', 'death']


def tick(dt):
    try:
        now = time.monotonic()
        if st['step'] == 0:
            LES.editor_request_begin_play()
            st.update(step=1, t=now); return
        w = world()
        if w is None or now - st['t'] < 3.0:
            if now - st['t'] > 90: raise TimeoutError('PIE did not start')
            return
        if st['pending']:
            if collect():
                st['t'] = now
            elif now - st['t'] > 15:
                raise TimeoutError('screenshot not written: ' + st['pending'])
            return
        pc = GS.get_player_controller(w, 0)
        step = st['step']
        if step == 1:
            shoot(w, 'start'); st['step'] = 2
        elif step == 2:
            pc.call_method('HandleAlphaEnter'); st.update(step=3, t=now)
        elif step == 3:
            if now - st['t'] < 6: return
            shoot(w, 'combat'); st['step'] = 4
        elif step == 4:
            door = next(b for b in GS.get_all_actors_of_class(w, BARRIER) if b.get_editor_property('UseBlocker'))
            pawn = pc.get_editor_property('AlphaPlayer')
            pawn.set_actor_location(door.get_actor_location() - door.get_actor_right_vector() * 220 + unreal.Vector(0, 0, 100), False, True)
            rot = unreal.MathLibrary.find_look_at_rotation(pawn.get_actor_location(), door.get_actor_location() + unreal.Vector(0, 0, 150))
            pc.set_control_rotation(rot)
            st.update(step=5, t=now)
        elif step == 5:
            shoot(w, 'barrier'); st['step'] = 6
        elif step == 6:
            pc.call_method('ToggleAlphaPause'); st.update(step=7, t=now)
        elif step == 7:
            shoot(w, 'pause'); st['step'] = 8
        elif step == 8:
            pc.call_method('ToggleAlphaPause')
            GS.apply_damage(pc.get_editor_property('AlphaPlayer'), 100000.0, None, None, None)
            st.update(step=9, t=now)
        elif step == 9:
            shoot(w, 'death'); st['step'] = 10
        elif step == 10:
            finish()
    except Exception:
        import traceback
        finish(traceback.format_exc())


handle = unreal.register_slate_post_tick_callback(tick)

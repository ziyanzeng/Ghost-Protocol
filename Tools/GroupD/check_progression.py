"""PIE smoke check for buy-to-open progression and the lore feed in NewMap.

Starts a run, grants tokens, buys the pawn-shop door through the real E handler
(ToggleAlphaShop), checks the zone opened and spawned its anchors, kills the player,
checks a lore line appeared, retries and checks everything re-locked.
Result: Saved/GroupD/progression-check.json
"""
import json, time
from pathlib import Path
import unreal
ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
OUT = ROOT / 'Saved/GroupD/progression-check.json'
OUT.unlink(missing_ok=True)
BARRIER = unreal.load_class(None, '/Game/GroupD/Progression/BP_ProgressionBarrier.BP_ProgressionBarrier_C')
LORE = unreal.load_class(None, '/Game/GroupD/Lore/BP_LoreDirector.BP_LoreDirector_C')
SPAWN = unreal.load_class(None, '/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C')
GS = unreal.GameplayStatics
checks = []
st = dict(step=0, t=time.monotonic())


def check(name, ok, detail=''):
    checks.append(dict(name=name, ok=bool(ok), detail=str(detail)))


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def barriers(w, zone=None):
    return [b for b in GS.get_all_actors_of_class(w, BARRIER) if zone is None or b.get_editor_property('ZoneId') == zone]


def finish():
    OUT.write_text(json.dumps(dict(passed=all(c['ok'] for c in checks), checks=checks), indent=1))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    unreal.unregister_slate_post_tick_callback(handle)


def tick(dt):
    try:
        now = time.monotonic(); s = st['step']
        if s == 0:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_play_simulate() if False else unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            st.update(step=1, t=now); return
        w = world()
        if now - st['t'] < 2.5 or w is None:
            if now - st['t'] > 60: raise TimeoutError('PIE did not start')
            return
        pc = GS.get_player_controller(w, 0)
        if s == 1:
            pc.call_method('HandleAlphaEnter')
            st.update(step=2, t=now); return
        if s == 2:
            check('run started', pc.get_editor_property('FlowState') == 1, pc.get_editor_property('FlowState'))
            wallet = pc.get_editor_property('AlphaWallet'); wallet.call_method('AddCurrency', (5000,))
            door = next(b for b in barriers(w, 'pawn') if b.get_editor_property('UseBlocker'))
            st['door'] = door
            spawns_before = len(GS.get_all_actors_of_class(w, SPAWN)); st['spawns_before'] = spawns_before
            check('pawn zone locked at start', all(b.get_editor_property('Locked') for b in barriers(w, 'pawn')))
            pawn = pc.get_editor_property('AlphaPlayer')
            loc = door.get_actor_location() - door.get_actor_right_vector() * 150 + unreal.Vector(0, 0, 100)
            pawn.set_actor_location(loc, False, True)
            st.update(step=3, t=now); return
        if s == 3:
            pc.call_method('ToggleAlphaShop')
            st.update(step=4, t=now); return
        if s == 4:
            wallet = pc.get_editor_property('AlphaWallet')
            left = 5000 - st['door'].get_editor_property('Cost')
            check('tokens spent', wallet.call_method('CanAfford', (left,)) and not wallet.call_method('CanAfford', (left + 1,)), left)
            check('whole pawn zone opened', not any(b.get_editor_property('Locked') for b in barriers(w, 'pawn')))
            check('other zones still locked', all(b.get_editor_property('Locked') for b in barriers(w) if b.get_editor_property('ZoneId') != 'pawn'))
            added = len(GS.get_all_actors_of_class(w, SPAWN)) - st['spawns_before']
            check('zone spawn points created', added == 3, added)
            check('shop did not open', pc.get_editor_property('FlowState') == 1, pc.get_editor_property('FlowState'))
            GS.apply_damage(pc.get_editor_property('AlphaPlayer'), 100000.0, None, None, None)
            st.update(step=5, t=now); return
        if s == 5:
            check('run ended on death', pc.get_editor_property('FlowState') == 4, pc.get_editor_property('FlowState'))
            lore = GS.get_all_actors_of_class(w, LORE)
            check('lore director present', len(lore) == 1, len(lore))
            if lore:
                check('death lore line shown', lore[0].get_editor_property('Shown') != '', lore[0].get_editor_property('Shown'))
            pc.call_method('HandleAlphaEnter')
            st.update(step=6, t=now); return
        if s == 6:
            check('retry started', pc.get_editor_property('FlowState') == 1, pc.get_editor_property('FlowState'))
            check('barriers re-locked on retry', all(b.get_editor_property('Locked') for b in barriers(w)))
            check('zone spawn points removed on retry', len(GS.get_all_actors_of_class(w, SPAWN)) == st['spawns_before'])
            finish()
    except Exception:
        import traceback
        checks.append(dict(name='exception', ok=False, detail=traceback.format_exc()))
        finish()


handle = unreal.register_slate_post_tick_callback(tick)

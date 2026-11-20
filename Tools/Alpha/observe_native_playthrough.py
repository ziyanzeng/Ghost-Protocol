"""Record normal-input PIE or standalone play without changing gameplay state.

Start Lvl_AlphaPrototype, then run this script through the local Python queue.
The observer never sends input, grants items, changes time or applies damage.
Call native_playthrough.stop() to flush the report and remove the callback.
"""
import json
import time
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()


class NativePlaythroughObserver:
    def __init__(self):
        self.output = ROOT / 'Saved/Alpha/NativePlaythrough'
        self.output.mkdir(parents=True, exist_ok=True)
        self.report = self.output / ('session-' + time.strftime('%Y%m%d-%H%M%S') + '.json')
        self.events = []
        self.previous = None
        self.next_sample = 0
        self.started = time.monotonic()
        self.world = None
        self.handle = unreal.register_slate_post_tick_callback(self.tick)

    @staticmethod
    def prop(obj, name, default=None):
        if not unreal.SystemLibrary.is_valid(obj):
            return default
        try:
            return obj.get_editor_property(name)
        except Exception:
            return default

    def flush(self):
        self.report.write_text(json.dumps(dict(
            scope='Read-only observer of native mouse and keyboard gameplay. The observer sends no input and makes no gameplay state changes. Native event generation is separate from this observer.',
            events=self.events), indent=2))

    def tick(self, delta):
        if time.monotonic() < self.next_sample:
            return
        self.next_sample = time.monotonic() + 0.15
        if not unreal.SystemLibrary.is_valid(self.world):
            self.world = next((world for world in unreal.ObjectIterator(unreal.World)
                               if world.get_name() == 'Lvl_AlphaPrototype'
                               and unreal.GameplayStatics.get_player_controller(world, 0)), None)
        world = self.world
        if not world:
            return
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if not pc:
            return
        player = unreal.GameplayStatics.get_player_pawn(world, 0)
        director = self.prop(player, 'AlphaDirector')
        wallet = pc.player_state
        active = self.prop(player, 'Active Weapon Component')
        inventory = self.prop(player, '_Weapons', {})
        weapons = {}
        for weapon in inventory.values():
            if unreal.SystemLibrary.is_valid(weapon):
                weapons[weapon.get_class().get_name()] = {
                    name: self.prop(weapon, name) for name in
                    ['Magazine Ammo', 'Reserve Ammo', 'Shots Fired', 'Reloading', 'AlphaViewShown']}
        levels = {name: self.prop(player, name) for name in
                  ['DamageLevel', 'HealthLevel', 'SpeedLevel', 'FireRateLevel',
                   'ReloadLevel', 'HealLevel', 'BounceLevel', 'PierceLevel']}
        state = dict(
            map=world.get_name(), flow=self.prop(pc, 'FlowState'),
            pawn=player.get_name() if player else None,
            hp=self.prop(player, 'Current HP'), max_hp=self.prop(player, 'Max HP'),
            balance=self.prop(wallet, 'Balance'), stage=self.prop(director, 'WaveIndex'),
            batch=self.prop(director, 'BatchIndex'), phase=self.prop(director, 'Phase'),
            alive=len(self.prop(director, 'ActiveEnemies', [])),
            cleared=self.prop(director, 'StageClearEvents'),
            kills=self.prop(director, 'DeathNotifications'),
            active=active.get_class().get_name() if unreal.SystemLibrary.is_valid(active) else None,
            weapons=weapons, upgrades=levels)
        if state != self.previous:
            rotation = pc.get_control_rotation()
            self.events.append(dict(
                elapsed=round(time.monotonic() - self.started, 3),
                game_time=unreal.GameplayStatics.get_time_seconds(world),
                view=dict(pitch=rotation.pitch, yaw=rotation.yaw), **state))
            self.previous = state
            self.flush()

    def stop(self):
        unreal.unregister_slate_post_tick_callback(self.handle)
        self.flush()


native_playthrough = NativePlaythroughObserver()

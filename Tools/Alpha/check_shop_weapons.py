"""Focused PIE coverage for Alpha shop weapons using fixture funds and targets."""
import json
from pathlib import Path
import sys

import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
sys.path.insert(0, str(ROOT / 'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture


def get(obj, name):
    return obj.get_editor_property(name)


def put(obj, name, value):
    obj.set_editor_property(name, value, unreal.PropertyAccessChangeNotifyMode.NEVER)


class ShopWeaponCheck(AlphaPIEFixture):
    def __init__(self):
        (ROOT / 'Saved/Alpha').mkdir(parents=True, exist_ok=True)
        super().__init__('Four-weapon shop fixture', 'shop-weapon-checks.json')
        self.actions = None

    def step(self):
        if self.actions is None:
            self.phase = 1
            self.actions = self.cases()
        try:
            self.due = unreal.GameplayStatics.get_time_seconds(self.world) + next(self.actions)
        except StopIteration:
            self.finish('Fixture currency, combat state and targets. Real wallet, UMG, input, timers and hit resolution.')

    def key(self, key, event):
        result = json.loads(unreal.GroupBEditorLibrary.run(
            json.dumps(dict(action='test_input', key=key, event=event))))
        assert not result.get('error'), result

    def tap(self, key):
        self.key(key, 'press')
        yield .07
        self.key(key, 'release')
        yield .07

    def buy(self, name):
        return str(self.wallet.call_method('TryBuyItem', (unreal.Name(name),)))

    def balance(self):
        return get(self.wallet, 'Balance')

    def active(self):
        return get(self.player, 'Active Weapon Component')

    def cases(self):
        yield .5
        self.player.character_movement.disable_movement()
        self.player.set_actor_location(unreal.Vector(0, 0, 5000), False, True)
        pistol_class = unreal.load_class(None, '/Game/_Project/Props/Weapons/BP_SKM_Pistol.BP_SKM_Pistol_C')
        assert pistol_class, 'Pistol class failed to load'
        self.player.call_method('GrantComponentWeapon', (pistol_class,))
        pistol = self.active()
        assert pistol, 'Fixture failed to equip the pistol'
        for key in ('Two', 'Three', 'Four', 'Q'):
            yield from self.tap(key)
            self.check(key + ' leaves pistol equipped before purchases', self.active() == pistol)

        self.wallet.call_method('AddCurrency', (299,))
        result = self.buy('Shotgun')
        self.check('shotgun purchase requires 300 tokens', self.balance() == 299 and self.active() == pistol, result)
        self.wallet.call_method('AddCurrency', (1,))
        put(self.director, 'Phase', 1)
        result = self.buy('Shotgun')
        self.check('combat cannot buy shotgun', self.balance() == 300 and self.active() == pistol, result)
        put(self.director, 'Phase', 2)

        menu_class = unreal.load_class(None, '/Game/GroupC/UI/WBP_ShopMenu.WBP_ShopMenu_C')
        library = unreal.get_default_object(unreal.load_class(None, '/Script/UMG.WidgetBlueprintLibrary'))
        menu = library.call_method('Create', (self.world, menu_class, self.controller))
        menu.add_to_viewport(50)
        yield .25
        rows = {str(get(row, 'ItemId')): row for row in get(menu, 'ItemList').get_all_children()}
        self.check('shop shows 13 distinct categories including both new weapons',
                   len(rows) == 13 and {'Rifle', 'Shotgun', 'MachineGun', 'DoubleJump'} <= rows.keys(),
                   list(rows))
        shotgun_button = get(rows['Shotgun'], 'BuyButton')
        get(shotgun_button, 'on_clicked').broadcast()
        yield .15
        shotgun = self.active()
        self.check('shotgun shop button spends 300 and equips the shotgun',
                   self.balance() == 0 and get(shotgun, 'AlphaWeaponLabel') == 'SHOTGUN')
        self.check('owned shotgun disables its shop button', not shotgun_button.get_is_enabled())
        menu.remove_from_parent()

        yield from self.tap('Q')
        self.check('Q wraps from shotgun to pistol with other slots empty', self.active() == pistol)
        yield from self.tap('Q')
        self.check('Q skips unowned rifle on the way to shotgun', self.active() == shotgun)

        self.wallet.call_method('AddCurrency', (1200,))
        machine_class = get(self.wallet, 'AlphaMachineGunClass')
        put(self.wallet, 'AlphaMachineGunClass', None)
        result = self.buy('MachineGun')
        self.check('failed weapon delivery refunds tokens and retains the equipped gun',
                   self.balance() == 1200 and self.active() == shotgun, result)
        put(self.wallet, 'AlphaMachineGunClass', machine_class)
        result = self.buy('Shotgun')
        self.check('an owned shotgun cannot charge a second purchase', self.balance() == 1200, result)
        self.buy('MachineGun')
        machine = self.active()
        self.check('machine gun costs 450 and equips its own component',
                   self.balance() == 750 and get(machine, 'AlphaWeaponLabel') == 'MACHINE GUN')
        self.buy('Rifle')
        rifle = self.active()
        self.check('rifle remains purchasable for 150', self.balance() == 600)
        inventory = {w for w in get(self.player, '_Weapons').values() if w is not None}
        self.check('the four components are retained simultaneously',
                   inventory == {pistol, rifle, shotgun, machine} and len(inventory) == 4,
                   sorted(w.get_class().get_name() for w in inventory))
        put(self.director, 'Phase', 1)

        for key, weapon in zip(('One', 'Two', 'Three', 'Four'), (pistol, rifle, shotgun, machine)):
            yield from self.tap(key)
            self.check(key + ' selects and shows only the designated weapon', self.active() == weapon
                       and all(w.is_visible() == (w == weapon) for w in (pistol, rifle, shotgun, machine)))
        for weapon in (pistol, rifle, shotgun, machine):
            yield from self.tap('Q')
            self.check('Q cycles to ' + weapon.get_class().get_name(), self.active() == weapon)

        shots = get(machine, 'Shots Fired')
        magazine = get(machine, 'Magazine Ammo')
        self.key('LeftMouseButton', 'press')
        yield .45
        self.key('LeftMouseButton', 'release')
        yield .10
        fired = get(machine, 'Shots Fired') - shots
        self.check('held machine gun spends one round per shot', fired >= 3
                   and get(machine, 'Magazine Ammo') == magazine - fired, fired)
        yield .2
        self.check('released machine gun stops firing', get(machine, 'Shots Fired') == shots + fired)
        yield from self.tap('B')
        self.check('machine gun stays automatic', get(machine, 'Fire Mode') == 2)
        yield from self.tap('R')
        self.check('machine gun starts its inherited timed reload', get(machine, 'Reloading'))
        yield get(machine, 'Base Reload Seconds') + .1
        self.check('machine gun reload transfers exactly its spent rounds',
                   get(machine, 'Magazine Ammo') == magazine and get(machine, 'Reserve Ammo') == 300 - fired)

        yield from self.tap('Three')
        shots = get(shotgun, 'Shots Fired')
        magazine = get(shotgun, 'Magazine Ammo')
        self.key('LeftMouseButton', 'press')
        yield .10
        self.key('LeftMouseButton', 'release')
        yield .08
        yield from self.tap('LeftMouseButton')
        self.check('shotgun uses one shell and rejects another shot during the pump delay',
                   get(shotgun, 'Shots Fired') == shots + 1 and get(shotgun, 'Magazine Ammo') == magazine - 1)
        yield .85
        yield from self.tap('LeftMouseButton')
        self.check('shotgun accepts a fresh shot after the pump delay', get(shotgun, 'Shots Fired') == shots + 2)
        yield from self.tap('B')
        self.check('shotgun retains single-shot mode', get(shotgun, 'Fire Mode') == 0)

        yield .85
        enemy = self.director.call_method('SpawnKind', (0, unreal.Vector(500, 0, 5000)))
        assert enemy, 'Test enemy failed to spawn'
        enemy.set_actor_tick_enabled(False)
        enemy.character_movement.disable_movement()
        ai = enemy.get_controller()
        if ai and ai.brain_component:
            ai.brain_component.stop_logic('Stationary shotgun test target')
        put(enemy, 'Health', 500)
        put(shotgun, 'PelletSpreadDegrees', 0)
        camera = self.controller.player_camera_manager
        origin = camera.get_camera_location()
        target = enemy.get_editor_property('TorsoHit')
        enemy.call_method('UpdateLyraHitBoxes')
        near_position = target.get_world_location()
        self.controller.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(origin, near_position))
        self.player.call_method('ResetAlphaRecoil')
        yield .12
        shotgun.call_method('StartFiring')
        shotgun.call_method('StopFiring')
        near = 500 - get(enemy, 'Health')
        self.check('one shell traces and damages through all eight pellets', abs(near - 112) < .01, near)

        enemy.set_actor_location(unreal.Vector(1675, 0, 5000), False, True)
        enemy.call_method('UpdateLyraHitBoxes')
        yield .85
        self.controller.set_control_rotation(
            unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(), target.get_world_location()))
        self.player.call_method('ResetAlphaRecoil')
        yield .12
        before = get(enemy, 'Health')
        shotgun.call_method('StartFiring')
        shotgun.call_method('StopFiring')
        far = before - get(enemy, 'Health')
        self.check('far pellets deal 25 percent of close damage', abs(far - 28) < .01, far)


shop_weapon_check = ShopWeaponCheck()

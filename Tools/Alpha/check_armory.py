"""Exercise the four production meshes through the Alpha component inventory in PIE."""

from pathlib import Path
import sys

import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0, str(ROOT / 'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture


WEAPONS = '/Game/_Project/Props/Weapons/'
ARMORY = '/Game/Alpha/Weapons/Armory/'
OUTPUT = ROOT / 'Saved/Alpha/Armory'
OUTPUT.mkdir(parents=True, exist_ok=True)


def get(obj, key):
    return obj.get_editor_property(key)


class ArmoryCheck(AlphaPIEFixture):
    def __init__(self):
        self.actions = None
        super().__init__('Ghost Protocol armory', 'armory-checks.json')

    def step(self):
        if self.actions is None:
            self.phase = 1
            self.actions = self.cases()
        try:
            self.due = u.GameplayStatics.get_time_seconds(self.world) + next(self.actions)
        except StopIteration:
            self.finish('Controlled Alpha inventory, equip, materials, shot feedback and reload checks in PIE.')

    def screenshot(self, name):
        if globals().get('CAPTURE_ARMORY', False):
            u.SystemLibrary.execute_console_command(
                self.world, f'HighResShot 1 filename={OUTPUT / (name + ".png")}', self.controller)

    def cases(self):
        cases = (
            ('BP_SKM_Pistol', 'SK_Wisp', 'Magazine', 'A_FP_Pistol_Magazine'),
            ('BP_KA47_X', 'SK_Relay', 'mag01', 'AS_Weapon_Rifle_Reload'),
            ('BP_Shotgun', 'SK_Breach', 'pump', 'SK_PumpShotgun_Anim'),
            ('BP_MachineGun', 'SK_Bastion', 'magazine', 'SK_LightMachineGun_Anim'),
        )
        for name, model, joint, animation in cases:
            weapon_class = u.load_class(None, f'{WEAPONS}{name}.{name}_C')
            self.player.call_method('GrantComponentWeapon', (weapon_class,))
            self.player.call_method('ResetAlphaRecoil')
            self.controller.set_control_rotation(u.Rotator())
            yield .45

            weapon = get(self.player, 'Active Weapon Component')
            mesh = weapon.get_skeletal_mesh_asset()
            self.check(model + ' equips in its inventory slot',
                       weapon.get_class() == weapon_class and weapon.is_visible()
                       and mesh.get_path_name().startswith(ARMORY) and mesh.get_name() == model,
                       mesh.get_path_name())
            self.check(model + ' renders its asset materials',
                       weapon.get_num_materials() == len(mesh.materials)
                       and all(weapon.get_material(slot) == material.material_interface
                               and material.material_interface.get_path_name().startswith(ARMORY)
                               for slot, material in enumerate(mesh.materials)))
            muzzle = weapon.get_socket_location('Muzzle')
            aim = self.controller.get_control_rotation().get_forward_vector()
            direction = u.MathLibrary.get_direction_unit_vector(weapon.get_world_location(), muzzle)
            dot = u.MathLibrary.dot_vector_vector(direction, aim)
            self.check(model + ' has a forward-facing muzzle', weapon.does_socket_exist('Muzzle') and dot > .7, dot)

            self.screenshot(model)
            yield .35
            ammo, feedback = get(weapon, 'Magazine Ammo'), get(weapon, 'AlphaShotFeedbackCount')
            start = weapon.get_socket_transform(joint, u.RelativeTransformSpace.RTS_COMPONENT).translation
            weapon.call_method('StartFiring')
            weapon.call_method('StopFiring')
            self.check(model + ' produces one accepted shot with feedback',
                       get(weapon, 'Magazine Ammo') == ammo - 1
                       and get(weapon, 'AlphaShotFeedbackCount') == feedback + 1)
            yield .31
            if name == 'BP_Shotgun':
                moved = weapon.get_socket_transform(joint, u.RelativeTransformSpace.RTS_COMPONENT).translation
                self.check(model + ' pump moves during the shot', moved.distance(start) > .8)
            yield .56
            weapon.call_method('BeginReload')
            yield .24
            clip = get(weapon, 'AlphaMechanicsClip')
            self.check(model + ' plays its paired mechanical clip',
                       get(weapon, 'Reloading') and clip and clip.get_name() == animation)
            before = weapon.get_socket_transform(joint, u.RelativeTransformSpace.RTS_COMPONENT).translation
            changes = []
            for _ in range(5):
                yield .19
                current = weapon.get_socket_transform(joint, u.RelativeTransformSpace.RTS_COMPONENT).translation
                changes.append(current.distance(before))
            self.check(model + ' moves its reload joint', max(changes) > .8, max(changes))
            yield max(.14, get(weapon, 'AlphaReloadEndsAt') - u.GameplayStatics.get_time_seconds(self.world) + .15)
            self.check(model + ' completes the reload',
                       not get(weapon, 'Reloading') and get(weapon, 'Magazine Ammo') == ammo)

        self.player.call_method('SwapComponentWeapon')
        yield .35
        active = get(self.player, 'Active Weapon Component')
        self.check('Switching back to the pistol restores Wisp',
                   active.get_skeletal_mesh_asset().get_name() == 'SK_Wisp' and active.is_visible())


u.EditorPythonScripting.set_keep_python_script_alive(True)
check = ArmoryCheck()


def exit_when_done(delta):
    if check.report.exists() and not u.EditorLevelLibrary.get_game_world():
        u.unregister_slate_post_tick_callback(exit_handle)
        u.EditorPythonScripting.set_keep_python_script_alive(False)


exit_handle = u.register_slate_post_tick_callback(exit_when_done)

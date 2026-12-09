"""Verify that the accepted-shot and hit paths render the downloaded systems."""
import json
from pathlib import Path
import sys

import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
OUT = ROOT / 'Saved/Alpha'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture


def get(obj, name):
    return obj.get_editor_property(name)


class ShopWeaponEffectCheck(AlphaPIEFixture):
    def __init__(self):
        self.actions = None
        super().__init__('Shop weapon Niagara fixture', 'shop-weapon-effects.json')

    def step(self):
        if self.actions is None:
            self.phase = 1
            self.actions = self.cases()
        try:
            self.due = u.GameplayStatics.get_time_seconds(self.world) + next(self.actions)
        except StopIteration:
            self.finish('Controlled shots into a wall and an enemy. Verified muzzle activation and cleanup, impacts and ammunition.')

    def make_wall(self):
        library = u.get_default_object(u.GameplayStatics.static_class())
        transform = u.Transform(location=u.Vector(700, 0, 5150))
        wall = library.call_method('BeginDeferredActorSpawnFromClass', (
            self.world, u.StaticMeshActor.static_class(), transform,
            u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None,
            u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT,
        ))
        library.call_method('FinishSpawningActor', (wall, transform, u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
        mesh = wall.static_mesh_component
        mesh.set_mobility(u.ComponentMobility.MOVABLE)
        mesh.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube.Cube'))
        wall.set_actor_scale3d(u.Vector(.15, 6, 6))
        mesh.set_collision_profile_name('BlockAll')
        mesh.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
        return wall

    def capture(self, name):
        u.SystemLibrary.execute_console_command(
            self.world, f'HighResShot 1 filename={OUT / name}', self.controller)

    def equip(self, weapon):
        path = f'/Game/_Project/Props/Weapons/{weapon}.{weapon}_C'
        self.player.call_method('GrantComponentWeapon', (u.load_class(None, path),))
        return get(self.player, 'Active Weapon Component')

    def fire(self, gun):
        ammo = get(gun, 'Magazine Ammo')
        count = get(gun, 'AlphaShotFeedbackCount')
        gun.call_method('StartFiring')
        gun.call_method('StopFiring')
        self.check('effect shot consumes one round and reports one shot event',
                   get(gun, 'Magazine Ammo') == ammo - 1 and get(gun, 'AlphaShotFeedbackCount') == count + 1)

    def impact_components(self, system, x):
        return [component for component in u.ObjectIterator(u.NiagaraComponent)
                if component.is_active() and component.get_asset() == system
                and abs(component.get_world_location().x - x) < 60
                and component.get_world_location().z > 4500]

    def muzzle_components(self, gun, system):
        return [component for component in gun.get_children_components(False)
                if isinstance(component, u.NiagaraComponent) and component.get_asset() == system]

    def active_muzzles(self, gun, system):
        return [component for component in self.muzzle_components(gun, system) if component.is_active()]

    def cases(self):
        self.player.character_movement.disable_movement()
        self.player.set_actor_location(u.Vector(0, 0, 5000), False, True)
        self.controller.set_control_rotation(u.Rotator())
        wall = self.make_wall()
        yield .8
        for name, muzzle_path, impacts in (
            ('BP_Shotgun', '/Game/Alpha/Weapons/Effects/NS_AlphaShotgunMuzzle', 3),
            ('BP_MachineGun', '/Game/NiagaraExamples/FX_Weapons/MuzzleFlashes/NS_MuzzleFlash', 1),
        ):
            gun = self.equip(name)
            yield .3
            system = get(gun, 'AlphaNiagaraMuzzle')
            self.check(name + ' uses its configured muzzle system', system == u.load_asset(muzzle_path))
            self.check(name + ' muzzle is idle before firing', not self.active_muzzles(gun, system))
            concrete = get(gun, 'AlphaNiagaraConcreteImpact')
            earlier_impacts = set(self.impact_components(concrete, 692))
            self.fire(gun)
            attached = self.muzzle_components(gun, system)
            for _ in range(12):
                if any(component.is_active() for component in attached):
                    break
                yield .02
                attached = self.muzzle_components(gun, system)
            state = [(c.get_name(), c.is_active()) for c in attached]
            self.check(name + ' activates exactly one Niagara muzzle component',
                       len(attached) == 1 and attached[0].is_active(), state)
            self.check(name + ' mounts the flash at its own muzzle socket',
                       u.MathLibrary.vector_distance(attached[0].get_world_location(), gun.get_socket_location('Muzzle')) < 1)
            for _ in range(20):
                emitters = [c for c in self.impact_components(concrete, 692) if c not in earlier_impacts]
                if len(emitters) >= impacts:
                    break
                yield .02
            self.check(name + ' activates the capped number of surface impacts',
                       len(emitters) == impacts and get(gun, 'AlphaNiagaraImpactsRemaining') == 0,
                       dict(active=len(emitters), remaining=get(gun, 'AlphaNiagaraImpactsRemaining')))
            normal, found = emitters[0].get_variable_vec3('User.Hit Normal')
            self.check(name + ' passes the blocking surface normal to Niagara', found and normal.x < -.9, str(normal))
            self.capture(name + '-niagara.png')
            yield 2.2
            self.check(name + ' muzzle completes after the trigger is released',
                       not self.muzzle_components(gun, system),
                       [c.get_name() for c in self.active_muzzles(gun, system)])
            self.controller.set_control_rotation(u.Rotator())
            self.player.call_method('ResetAlphaRecoil')
            if name == 'BP_Shotgun':
                self.capture('shotgun-idle-after-fix.png')
                yield .35
                self.fire(gun)
                yield .06
                self.check('a second shotgun shot starts a fresh muzzle burst',
                           len(self.active_muzzles(gun, system)) == 1)
                yield 2.2
                self.check('the second shotgun burst also releases its muzzle component',
                           not self.muzzle_components(gun, system))

        wall.destroy_actor()
        enemy = self.director.call_method('SpawnKind', (0, u.Vector(500, 0, 5000)))
        assert enemy, 'Test target failed to spawn'
        enemy.set_actor_tick_enabled(False)
        enemy.character_movement.disable_movement()
        controller = enemy.get_controller()
        if controller and controller.brain_component:
            controller.brain_component.stop_logic('Stationary weapon effect target')
        enemy.call_method('UpdateLyraHitBoxes')
        torso = get(enemy, 'TorsoHit')
        torso.set_box_extent(u.Vector(35, 100, 100), True)
        target = torso.get_world_location()
        camera = self.controller.player_camera_manager
        self.controller.set_control_rotation(u.MathLibrary.find_look_at_rotation(camera.get_camera_location(), target))
        self.player.call_method('ResetAlphaRecoil')
        yield .2
        health = get(enemy, 'Health')
        self.fire(gun)
        metal = get(gun, 'AlphaNiagaraMetalImpact')
        hits = self.impact_components(metal, 500)
        for _ in range(20):
            if hits:
                break
            yield .02
            hits = self.impact_components(metal, 500)
        self.check('a hit still deals damage and uses the metal impact system',
                   get(enemy, 'Health') < health and len(hits) == 1,
                   dict(health_before=health, health_after=get(enemy, 'Health'), systems=len(hits),
                        remaining=get(gun, 'AlphaNiagaraImpactsRemaining')))
        yield .2


shop_weapon_effect_check = ShopWeaponEffectCheck()

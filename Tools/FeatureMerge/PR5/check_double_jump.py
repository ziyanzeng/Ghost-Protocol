"""PR #5 purchase and real Enhanced Input regression in an explicit PIE fixture."""
import json
import sys
from pathlib import Path
import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
assert ROOT.name == 'Ghost-Protocol-Feature-Merge'
sys.path.insert(0, str(ROOT / 'Tools/Alpha'))
from pie_fixture import AlphaPIEFixture

def get(obj, name): return obj.get_editor_property(name)
def put(obj, name, value): obj.set_editor_property(name, value)

class DoubleJumpCheck(AlphaPIEFixture):
    def __init__(self):
        super().__init__('PR5 purchased double jump fixture', 'pr5-double-jump.json')
        self.actions = None

    def button(self, key, event='press'):
        result = json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='test_input', key=key, event=event))))
        assert not result.get('error'), result

    def buy(self): return str(self.wallet.call_method('TryBuyItem', (u.Name('DoubleJump'),)))
    def balance(self): return get(self.wallet, 'Balance')
    def owned(self): return {str(x) for x in get(self.wallet, 'OwnedItemsIds')}
    def unlocked(self): return get(self.player, 'DoubleJumpUnlocked')

    def step(self):
        if self.actions is None:
            self.phase = 1
            self.actions = self.cases()
        try:
            self.due = u.GameplayStatics.get_time_seconds(self.world) + next(self.actions)
        except StopIteration:
            self.finish('Fixture currency and stage state; real Space input and shop Buy callback. Tests transactions, airborne impulse and in-place run reset. Not normal-economy playthrough or subjective feel.')

    def cases(self):
        yield .7
        self.check('new run starts with double jump locked', not self.unlocked())
        self.check('jump fixture starts grounded', self.player.character_movement.is_moving_on_ground())
        self.button('SpaceBar'); yield .12; self.button('SpaceBar', 'release'); yield .12
        before = self.player.get_velocity().z
        self.check('ground jump remains available before purchase', before > 0, before)
        self.button('SpaceBar'); yield .06; self.button('SpaceBar', 'release')
        self.check('unbought second press cannot give an airborne impulse', not get(self.player, 'DoubleJumpUsed') and self.player.get_velocity().z < before, [before, self.player.get_velocity().z])
        yield 2
        result = self.buy()
        self.check('zero funds refuse purchase without unlock', self.balance() == 0 and not self.unlocked() and not self.owned(), result)
        self.wallet.call_method('AddCurrency', (249,)); result = self.buy()
        self.check('249 tokens refuse the 250-token unlock', self.balance() == 249 and not self.unlocked() and not self.owned(), result)
        menu_class = u.load_class(None, '/Game/GroupC/UI/WBP_ShopMenu.WBP_ShopMenu_C')
        lib = u.get_default_object(u.load_class(None, '/Script/UMG.WidgetBlueprintLibrary'))
        self.menu = lib.call_method('Create', (self.world, menu_class, self.controller))
        self.menu.add_to_viewport(50); yield .25
        rows = list(get(self.menu, 'ItemList').get_all_children())
        ids = [str(get(r, 'ItemId')) for r in rows]
        self.check('shop includes exactly one double jump row and ten existing categories', len(rows) == 11 and ids.count('DoubleJump') == 1, ids)
        row = rows[ids.index('DoubleJump')]
        self.check('shop disables unaffordable double jump', not get(row, 'BuyButton').get_is_enabled())
        self.wallet.call_method('AddCurrency', (1,)); yield .1
        self.check('250 tokens enable the actual buy button', get(row, 'BuyButton').get_is_enabled())
        put(self.director, 'Phase', 1); result = self.buy()
        self.check('combat cannot buy unlock', self.balance() == 250 and not self.unlocked(), result)
        put(self.director, 'Phase', 2); put(self.director, 'Running', False); result = self.buy()
        self.check('stopped run cannot buy unlock', self.balance() == 250 and not self.unlocked(), result)
        put(self.director, 'Running', True)
        get(get(row, 'BuyButton'), 'on_clicked').broadcast(); yield .1
        self.check('actual shop callback spends 250 once and unlocks player', self.balance() == 0 and self.unlocked() and 'DoubleJump' in self.owned(), self.balance())
        self.check('owned unlock disables repeat purchase in the row', not get(row, 'BuyButton').get_is_enabled())
        self.wallet.call_method('AddCurrency', (500,)); result = self.buy()
        self.check('repeat purchase with sufficient funds cannot debit again', self.balance() == 500 and self.unlocked(), result)
        self.menu.remove_from_parent()
        self.button('SpaceBar'); yield .12; self.button('SpaceBar', 'release'); yield .2
        self.button('SpaceBar'); yield .06; self.button('SpaceBar', 'release')
        self.check('purchased second press adds a real upward impulse', get(self.player, 'DoubleJumpUsed') and self.player.get_velocity().z > 200, self.player.get_velocity().z)
        yield .12; before = self.player.get_velocity().z
        self.button('SpaceBar'); yield .06; self.button('SpaceBar', 'release')
        self.check('purchase does not allow a third airborne jump', self.player.get_velocity().z < before, [before, self.player.get_velocity().z])
        yield 2
        self.button('SpaceBar'); yield .35
        self.check('holding Space does not spend the second jump', not get(self.player, 'DoubleJumpUsed'))
        self.button('SpaceBar', 'release'); yield .1
        self.button('SpaceBar'); yield .06; self.button('SpaceBar', 'release')
        self.check('landing permits another purchased double jump', get(self.player, 'DoubleJumpUsed') and self.player.get_velocity().z > 200)
        yield 2
        put(self.director, 'Phase', 1); yield .1
        self.check('combat transition retains purchased ability', self.unlocked())
        put(self.director, 'Phase', 2)
        self.menu.add_to_viewport(50); yield .2
        row = next(r for r in get(self.menu, 'ItemList').get_all_children() if str(get(r, 'ItemId')) == 'DoubleJump')
        self.check('reopened shop retains owned disabled row', not get(row, 'BuyButton').get_is_enabled())
        self.menu.remove_from_parent()
        self.wallet.call_method('ResetWallet'); self.player.call_method('InitializeAlphaRun')
        self.check('new run reset clears unlock and wallet ownership together', not self.unlocked() and not self.owned() and self.balance() == 0, dict(unlocked=self.unlocked(), owned=list(self.owned()), balance=self.balance()))

pr5_double_jump_check = DoubleJumpCheck()

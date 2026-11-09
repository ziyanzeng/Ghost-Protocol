"""PIE transaction, reward attribution, terminal and reset regression.

Boundary tests explicitly add fixture currency and apply damage. This suite
is separate from the default-timing playthrough that earns real kill rewards.
"""
import pathlib
import unreal
ROOT=pathlib.Path(unreal.Paths.project_dir()).resolve()
CHECK_SUITE='economy';COMBAT_CHECKS_AUTORUN=False
exec((ROOT/'Tools/GroupB/run_combat_checks.py').read_text())

def wallet():return prop(PC,'Wallet')
def balance():return prop(wallet(),'Balance')
def weapons():return list(prop(PLAYER,'Owned Weapons'))
def ready():return PLAYER and DIRECTOR and prop(PLAYER,'CombatStarted')
def press_e():
    key('E');yield 0.1;key('E',False);yield 0.15
def reload_run():
    key('Enter');yield 0.1;key('Enter',False);yield 1.0
    refresh()
    while not ready():yield 0.1;refresh()

def economy_checks():
    while True:
        refresh()
        if ready():break
        yield 0.1
    reset()
    record('fresh run has zero tokens and pistol only',balance()==0 and len(weapons())==1 and not prop(wallet(),'OwnedItemsIds'))
    record('E terminal uses Group C PlayerState',wallet().get_class().get_name()=='BP_PlayerState_C' and call(PC,'CanUseShop'))
    key('F7');yield 0.1;key('F7',False)
    record('debug F7 currency input is disabled',balance()==0)
    call(wallet(),'AddCurrency',149);yield from press_e()
    record('149 tokens cannot buy a 150-token rifle',balance()==149 and len(weapons())==1 and 'Not enough' in prop(PC,'LastPurchaseMessage'))
    call(wallet(),'AddCurrency',1);yield from press_e()
    record('150 tokens buys and equips one real rifle',balance()==0 and len(weapons())==2 and 'Rifle' in prop(PLAYER,'Current Weapon').get_class().get_name() and unreal.Name('Rifle') in prop(wallet(),'OwnedItemsIds'))
    before=list(weapons());yield from press_e()
    record('repeat purchase neither charges nor duplicates',balance()==0 and weapons()==before and 'already owned' in prop(PC,'LastPurchaseMessage'))
    key('Q');yield 0.1;key('Q',False)
    record('purchased rifle switches back to pistol', 'Pistol' in prop(PLAYER,'Current Weapon').get_class().get_name())
    yield from reload_run()
    record('restart after purchase clears wallet inventory and ownership',balance()==0 and len(weapons())==1 and not prop(wallet(),'OwnedItemsIds') and prop(DIRECTOR,'WaveIndex')==1)

    reset();call(wallet(),'AddCurrency',150);move_player((3000,1000,100));yield from press_e()
    record('remote purchase denied',balance()==150 and len(weapons())==1 and not call(PC,'CanUseShop'))
    # Place the movable, non-blocking terminal across an existing solid cover.
    terminal=prop(PC,'ShopTerminal');saved=terminal.get_actor_location()
    # Cover thickness is 200 cm along its local Y axis.
    # Select an actual ring cover so the test survives placement changes.
    covers=[a for a in unreal.GameplayStatics.get_all_actors_of_class(WORLD,unreal.StaticMeshActor) if 'Cover' in a.get_actor_label()]
    cover=covers[0];pos=cover.get_actor_location();rot=cover.get_actor_rotation()
    normal=unreal.MathLibrary.get_right_vector(rot)
    move_player((pos.x-normal.x*145,pos.y-normal.y*145,100))
    terminal.set_actor_location(unreal.Vector(pos.x+normal.x*145,pos.y+normal.y*145,100),False,False)
    yield 0.2;yield from press_e()
    record('wall blocks nearby terminal interaction',balance()==150 and len(weapons())==1 and not call(PC,'CanUseShop'))
    terminal.set_actor_location(saved,False,False);move_player()
    # No pawn: Group C must refund the already-debited transaction.
    PC.un_possess();before=balance();outcome=call(wallet(),'TryBuyItem',unreal.Name('Rifle'))
    record('weapon grant failure refunds without ownership',balance()==before and not prop(wallet(),'OwnedItemsIds'),result=str(outcome))
    PC.possess(PLAYER);yield 0.2
    before=balance();call(wallet(),'TryBuyItem',unreal.Name('MissingItem'))
    record('unknown catalogue row cannot charge',balance()==before and not prop(wallet(),'OwnedItemsIds'))
    record('negative cost rejected',not call(wallet(),'CanAfford',-1) and not call(wallet(),'TrySpendTokens',-1))

    reset();total=0
    for kind,reward in enumerate([10,15,30,20]):
        e=spawn(kind,(3000,900,96));number=prop(e,'EnemyId');run_id=prop(e,'RunId')
        hit(e);total+=reward;hit(e)
        call(PC,'ReceiveEnemyReward',run_id,number,kind,PC)
        record('variant '+str(kind)+' awards once',balance()==total and prop(PC,'TokensEarned')==total,balance=balance())
    before=balance();call(PC,'ReceiveEnemyReward',run_id-1,999,0,PC)
    record('stale run reward ignored',balance()==before)
    e=spawn(0,(3000,1300,96))
    unreal.GameplayStatics.apply_damage(e,10000,None,None,None)
    record('null killer earns no currency',balance()==before)
    e=spawn(0,(3000,1400,96));foreign=e.get_controller()
    unreal.GameplayStatics.apply_damage(e,10000,foreign,e,None)
    record('non-player killer earns no currency',balance()==before)
    e=spawn(0,(3000,1600,96));e.destroy_actor();call(DIRECTOR,'ReconcileEnemies')
    record('unexpected actor destruction earns no currency',balance()==before)
    call(DIRECTOR,'ResetRun')
    record('reset cleanup never emits rewards',balance()==before)
    call(DIRECTOR,'StartRun',PLAYER);unreal.SystemLibrary.clear_timer(DIRECTOR,'Pulse')
    record('new run resets wallet and deduplication ledger',balance()==0 and not prop(PC,'RewardedEnemyIds') and not prop(wallet(),'OwnedItemsIds'))
    e=spawn(0,(3000,900,96));hit(e)
    record('new run accepts reused enemy ID',balance()==10)
    call(wallet(),'AddCurrency',140);put(PLAYER,'GodMode',False);hit(PLAYER)
    yield 0.2;yield from press_e()
    record('death stops purchases and reward settlement',balance()==150 and len(weapons())==1 and not call(PC,'CanUseShop') and not prop(DIRECTOR,'Running'))
    call(PC,'ReceiveEnemyReward',prop(DIRECTOR,'RunId'),999,0,PC)
    record('late reward after death ignored',balance()==150)
    yield from reload_run()
    record('death then Enter restores fresh full-health run',balance()==0 and len(weapons())==1 and not prop(wallet(),'OwnedItemsIds') and prop(PLAYER,'Current HP')==prop(PLAYER,'Max HP') and prop(DIRECTOR,'WaveIndex')==1)

TEST_ITER=economy_checks();TEST_DUE=0
if unreal.EditorLevelLibrary.get_game_world() is None:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
TEST_HANDLE=unreal.register_slate_post_tick_callback(test_tick)

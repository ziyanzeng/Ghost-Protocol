# Formal run coordination

## Source implementation retained

`BP_AlphaPlayerController` inherits Michael's `BP_ShooterPlayerController`.
It uses the original `BP_ShooterCharacter`, component weapons, input mappings,
Matthew's `BP_PlayerState`, `WBP_GameplayHUD`, `WBP_ShopMenu` and item rows,
and Tom's source-derived `BP_AlphaWaveDirector`.
It does not inherit the historical `BP_CombatController` test flow.

Two guarded edges in the source player controller suppress its old bullet
counter and automatic pawn respawn only when `AlphaFlowEnabled` is true. Its
input mappings, possession/team handling and all original nodes remain.
The game mode similarly skips the template scoreboard for Alpha while retaining
its source local-player initialization. Source defaults remain false; the Alpha
children opt in. The Alpha game mode uses the source pawn and Matthew's wallet.

The original HUD designer fields display run state and instructions. Approved
experimental vitals/ammo panels now display health and component ammunition;
see [the field HUD adaptation](COMBAT_UI_CORRECTIONS.md). Original currency
notifications, popup animation, timer cleanup and delegate unbinding remain.
One crosshair is added. The shop retains its
source designer tree and adds one next-stage preview text field. Runtime Alpha
layout adjustments expand the menu and wrap row descriptions below the price
and purchase button. Historical widget layouts remain unchanged.

## Blueprint reading order

| Function | Responsibility |
| --- | --- |
| `InitializeAlphaSession` | Resolve the authored director, player, wallet, start and supply terminal; create the source HUD; show instructions |
| `ConfigureAlphaMap` | Find the tagged supply platform and hide/disable source free-pickup actors for this Alpha session |
| `StartAlphaRun` | Reset run state and wallet, initialize 500 HP and levels, grant the original pistol component, start the director |
| `CreateAlphaPawn` | Replace only the pawn on retry; retain the controller and local-player input settings |
| `SetAlphaInput` / `StopAlphaWeapons` | Stop held/burst fire before disabling pawn input; restore move/look control on return |
| `PulseAlphaFlow` | Observe death or menu removal and refresh the source HUD |
| `CanUseAlphaShop` | Require a live whole-stage break; allow shopping at any location |
| `OpenAlphaShop` / `CloseAlphaShop` | Create/remove the original shop; own shop state and input transition |
| `PulseAlphaReady` / `CancelAlphaReadyHold` | Require a fresh 1.2-second F hold; reset progress on release or incompatible flow |
| `ToggleAlphaPause` | Pause world time; Esc remains executable while paused |
| `EndAlphaRun` | Snapshot stage/kills/balance, stop enemy combat and rewards, show retry instructions |
| HUD `RefreshAlphaStatus` / `RefreshAlphaWeapon` | Read source run and component-weapon state without legacy actor-weapon assumptions |
| Shop `ConfigureAlphaPreview` | Query every next-stage batch without modifying the live stage |

`FlowState` is 0 instructions, 1 playing (including stage breaks), 2 paused,
3 shopping, 4 run over. This is separate from the director's batch lifecycle.
Enter starts/retries. During whole-stage breaks, E opens/closes the shop
anywhere and a 1.2-second F hold confirms the next stage. There is no automatic
30-second start. Esc closes the shop first, or pauses/resumes combat.
The menu-owned close action removes the widget; the controller observes removal
and restores input without binding duplicate purchase or close callbacks.

Death retains the source character's death-camera and five-second destruction.
The Alpha controller suppresses template automatic respawn. Retry calls the
existing director reset, creates a fresh source pawn, resets the existing wallet,
and grants only the pistol with 18/180 ammunition. It retains the controller
rather than recreating mouse/input configuration.

## Validation boundary

[The flow fixture](Validation/alpha-flow-checks.json) passed 35 checks covering
injected Enter/E/Esc/F input routing, source pistol firing, paused world time, shopping
countdown/ammo protection, stage-one reward delivery, rifle purchase, menu removal,
ported HUD values, far-from-terminal shop access, F hold progress/cancellation, blocked shop ready
input, cancellation across pause, death, delayed destruction, retry and retained controller scale.
The fixture uses explicitly marked damage to clear stage one and kill the player,
and calls the source wallet transaction directly. It does not prove normal
combat or mouse-button acceptance. Enemy attacks are live on retry; its later
health snapshot can be below 500 while maximum health remains 500.

Historical native screen/input observations are recorded in
[the gameplay review](NATIVE_PLAYTHROUGH.md). The approved paired hand/weapon
presentation subsequently replaced the earlier misaligned configuration.
Those observations precede the field HUD and melee corrections; they do not
certify this revised flow or a first-three-stage clear.

`BP_AlphaMechanicsTestGameMode`, under `Alpha/Tests`, uses the source controller
without the formal start coordinator. Isolated mechanics fixtures select it
only in an unsaved test world. This prevents the formal start/reset lifecycle
from racing explicit fixture setup; it does not change the formal map's mode.

The source controller retains 63 nodes across its original graphs; the source
game mode retains 55, HUD 261, and already-integrated shop 115. The 14 original
HUD widgets and nine original shop widgets retain their designer definitions.
These counts refer to the immediate pre-flow baseline, not exclusive authorship.
See [preservation evidence](Validation/flow-authoring.json).

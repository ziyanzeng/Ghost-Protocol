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

The original HUD designer fields display the run state, health, ammunition and
instructions. Original currency notifications, popup animation, timer cleanup
and delegate unbinding remain. One crosshair is added. The shop retains its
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
| `CanUseAlphaShop` | Require a live stage break and proximity within 450 cm of the central platform |
| `OpenAlphaShop` / `CloseAlphaShop` | Create/remove the original shop; own the stage-countdown pause and input transition |
| `ToggleAlphaPause` | Pause world time; Esc remains executable while paused |
| `EndAlphaRun` | Snapshot stage/kills/balance, stop enemy combat and rewards, show retry instructions |
| HUD `RefreshAlphaStatus` / `RefreshAlphaWeapon` | Read source run and component-weapon state without legacy actor-weapon assumptions |
| Shop `ConfigureAlphaPreview` | Query every next-stage batch without modifying the live stage |

`FlowState` is 0 instructions, 1 playing (including stage breaks), 2 paused,
3 shopping, 4 run over. This is separate from the director's batch lifecycle.
Enter starts/retries or starts the next stage early during a break. E opens or
closes the supply menu. Esc closes the shop first, or pauses/resumes combat.
The menu-owned close action removes the widget; the controller observes removal
and restores input without binding duplicate purchase or close callbacks.

Death retains the source character's death-camera and five-second destruction.
The Alpha controller suppresses template automatic respawn. Retry calls the
existing director reset, creates a fresh source pawn, resets the existing wallet,
and grants only the pistol with 18/180 ammunition. It retains the controller
rather than recreating mouse/input configuration.

## Validation boundary

[The flow fixture](Validation/alpha-flow-checks.json) passed 27 checks covering
real Enter/E/Esc input routing, source pistol firing, paused world time, shopping
countdown/ammo protection, stage-one reward delivery, rifle purchase, menu removal,
early progression, death, delayed destruction, retry and retained controller scale.
The fixture uses explicitly marked damage to clear stage one and kill the player,
and calls the source wallet transaction directly. It does not prove normal
combat or mouse-button acceptance. Enemy attacks are live on retry; its later
health snapshot can be below 500 while maximum health remains 500.

Native screen inspection confirmed the English instructions, stage/batch HUD,
Lyra enemies, supply preview and death summary. A separate game window also
accepted Enter to start and Esc to pause. Automated pointer input did not move
the view or activate either the shop button or the editor's own Stop button.
This prevents mouse acceptance in the current automation session; it does not
establish a shop-specific defect. A focused source Close button did accept
native Space input. Manual mouse acceptance remains open. Weapon hand alignment
is still unresolved. No release acceptance is claimed here.

`BP_AlphaMechanicsTestGameMode`, under `Alpha/Tests`, uses the source controller
without the formal start coordinator. Isolated mechanics fixtures select it
only in an unsaved test world. This prevents the formal start/reset lifecycle
from racing explicit fixture setup; it does not change the formal map's mode.

The source controller retains 63 nodes across its original graphs; the source
game mode retains 55, HUD 261, and already-integrated shop 115. The 14 original
HUD widgets and nine original shop widgets retain their designer definitions.
These counts refer to the immediate pre-flow baseline, not exclusive authorship.
See [preservation evidence](Validation/flow-authoring.json).

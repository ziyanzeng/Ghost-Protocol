"""Build the buy-to-open progression barrier and wire it into the Alpha controller.

BP_ProgressionBarrier (/Game/GroupD/Progression) is one purchasable gate:
  * boarded doorway visuals + a blocking box (doors), or linked level actors that are
    hidden and lose collision when bought (hoarding panels, debris piles);
  * all barriers sharing a ZoneId open together;
  * opening a zone spawns BP_EnemySpawnPoint actors at ZoneSpawnLocations, so the
    unchanged wave director only uses spawn points in areas the player has opened;
  * ApplyLocked(true) restores everything (called on every new run).

BP_AlphaPlayerController: E first tries the nearest locked barrier in range
(TryAlphaBarrierPurchase); otherwise it keeps the original shop toggle. Starting or
retrying a run calls ResetProgression.

Run in the editor: py "<project>/Tools/GroupD/build_progression.py"
"""
if not globals().get('ENABLE_LEGACY_AREA_UNLOCK', False):
    raise RuntimeError('Area unlock is retired for the six-map campaign. Set ENABLE_LEGACY_AREA_UNLOCK explicitly only when restoring the legacy feature.')

import sys
from pathlib import Path
import unreal
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib, bpkit as k
importlib.reload(k)

B = '/Game/GroupD/Progression/BP_ProgressionBarrier'
C = '/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController'
WALLET = unreal.load_class(None, '/Game/GroupC/Core/BP_PlayerState.BP_PlayerState_C')
SPAWN = '/Game/GroupB/Waves/BP_EnemySpawnPoint.BP_EnemySpawnPoint_C'
BOARDS = '/Game/map/ghostprotocolmap/StaticMeshes/SM_Arch_BoardedDoorway_A.SM_Arch_BoardedDoorway_A'
BC = k.bp_class(B)

# ---------------------------------------------------------------- barrier asset
bp = k.ensure_bp(B, unreal.Actor.static_class())
for name, typ in [('Cost', 'int'), ('ZoneId', 'string'), ('ZoneLabel', 'string'), ('Locked', 'bool'),
                  ('InteractRadius', 'float'), ('UseBlocker', 'bool')]:
    k.var(bp, name, typ, editable=True)
k.object_var(bp, 'LinkedActors', unreal.Actor.static_class(), editable=True, container='ARRAY')
k.object_var(bp, 'SpawnedPoints', unreal.Actor.static_class(), container='ARRAY')
k.var(bp, 'ZoneSpawnLocations', 'Vector', editable=True, container='ARRAY')

boards_mesh = unreal.load_asset(BOARDS)
b_origin = boards_mesh.get_bounds().origin
# With Dynamic nav generation (set by place_progression.py) the blocking box carves the
# navmesh while locked; disabling its collision on purchase re-opens the tile at runtime.
k.component(bp, 'Blocker', unreal.BoxComponent, box_extent=unreal.Vector(200, 30, 125),
            relative_location=unreal.Vector(0, 0, 125), dynamic_obstacle=False)
# Boards are visual only; the Blocker box owns collision and navigation.
boards = k.component(bp, 'Boards', unreal.StaticMeshComponent, static_mesh=boards_mesh,
                     relative_location=unreal.Vector(-b_origin.x, -b_origin.y, 0), can_ever_affect_navigation=False)
boards.set_collision_profile_name('NoCollision')
for name, side in [('PriceFront', 1), ('PriceBack', -1)]:
    k.component(bp, name, unreal.TextRenderComponent, relative_location=unreal.Vector(0, 45 * side, 245),
                relative_rotation=unreal.Rotator(yaw=90 * side), world_size=18.0,
                horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER,
                vertical_alignment=unreal.VerticalTextAligment.EVRTA_TEXT_CENTER,
                text_render_color=unreal.Color(255, 214, 120, 255))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)

k.write(k.function(bp, 'RefreshLabel'), '''
(fn RefreshLabel ()
  (bind label (Utilities|String|Append (Utilities|String|Append (Variables|Default|GetZoneLabel) "<br>") (Utilities|String|ToString(Integer) (Variables|Default|GetCost))))
  (Rendering|Components|TextRender|SetText (Variables|Default|GetPriceFront) label)
  (Rendering|Components|TextRender|SetText (Variables|Default|GetPriceBack) label))
''')

k.write(k.function(bp, 'ApplyLocked', inputs=[('NewLocked', 'bool')]), f'''
(fn ApplyLocked (NewLocked)
  (Variables|Default|SetLocked NewLocked)
  (Rendering|SetVisibility (Variables|Default|GetBoards) (and NewLocked (Variables|Default|GetUseBlocker)))
  (Rendering|SetVisibility (Variables|Default|GetPriceFront) NewLocked)
  (Rendering|SetVisibility (Variables|Default|GetPriceBack) NewLocked)
  (if (and NewLocked (Variables|Default|GetUseBlocker))
    (Collision|SetCollisionEnabled (Variables|Default|GetBlocker) "QueryAndPhysics")
    (else
      (Collision|SetCollisionEnabled (Variables|Default|GetBlocker) "NoCollision")))
  (for linked (Variables|Default|GetLinkedActors)
    (Utilities|IsValid linked
      (:"Is Valid"
        (Rendering|SetActorHiddenInGame linked (not NewLocked))
        (Collision|SetActorEnableCollision linked NewLocked))
      (:"Is Not Valid")))
  (if NewLocked
    (for point (Variables|Default|GetSpawnedPoints)
      (Utilities|IsValid point
        (:"Is Valid"
          (Actor|DestroyActor point))
        (:"Is Not Valid")))
    (Utilities|Array|Clear (Variables|Default|GetSpawnedPoints))
    (else
      (for location (Variables|Default|GetZoneSpawnLocations)
        (bind spawned (Game|SpawnActorfromClass :Class "{SPAWN}" :SpawnTransform (Math|Transform|MakeTransform :Location location) :CollisionHandlingOverride "AlwaysSpawn"))
        (Utilities|Array|Add (Variables|Default|GetSpawnedPoints) spawned)))))
''')

k.write(k.function(bp, 'GetZoneKey', outputs=[('Key', 'string')]), '''
(fn GetZoneKey ()
  (return (Variables|Default|GetZoneId)))
''')

k.write(k.function(bp, 'Purchase', inputs=[('Wallet', WALLET)], outputs=[('Bought', 'bool')]), f'''
(fn Purchase (Wallet)
  (if (not (Variables|Default|GetLocked))
    (return false))
  (bind paid (Class|BPPlayerState|TrySpendTokens Wallet (Variables|Default|GetCost)))
  (if paid
    (bind all (Actor|GetAllActorsOfClass "{BC}"))
    (for other all
      (if (or (== other self) (and (not (Utilities|String|IsEmpty (Variables|Default|GetZoneId))) (Utilities|String|EqualExactly(String) (CallFunction|GetZoneKey :self other) (Variables|Default|GetZoneId))))
        (CallFunction|ApplyLocked :self other :NewLocked false))))
  (return paid))
''')

k.write(k.event_graph(bp), '''
(event EventBeginPlay
  (CallFunction|RefreshLabel)
  (CallFunction|ApplyLocked :NewLocked (Variables|Default|GetLocked)))
''')
k.compile_save(bp)
d = k.cdo(bp)
for name, value in [('Cost', 500), ('ZoneLabel', 'BOARDED'), ('Locked', True), ('InteractRadius', 260.0), ('UseBlocker', True)]:
    d.set_editor_property(name, value)
k.compile_save(bp)
print('barrier ok')

# ---------------------------------------------------------------- controller wiring
pc = unreal.load_asset(C)
k.var(pc, 'BarrierHandled', 'bool')
k.write(k.function(pc, 'ResetProgression'), f'''
(fn ResetProgression ()
  (for barrier (Actor|GetAllActorsOfClass "{BC}")
    (Class|BPProgressionBarrier|ApplyLocked barrier true)))
''')
k.write(k.function(pc, 'TryAlphaBarrierPurchase', outputs=[('Handled', 'bool')]), f'''
(fn TryAlphaBarrierPurchase ()
  (Variables|Default|SetBarrierHandled false)
  (if (!= (Variables|Alpha|RunFlow|GetFlowState) 1)
    (return false))
  (bind origin (Transformation|GetActorLocation (Variables|Alpha|RunFlow|GetAlphaPlayer)))
  (for barrier (Actor|GetAllActorsOfClass "{BC}")
    (if (and (not (Variables|Default|GetBarrierHandled)) (and (Class|BPProgressionBarrier|GetLocked barrier) (and (< (Math|Vector|Distance2D(Vector) origin (Transformation|GetActorLocation barrier)) (Class|BPProgressionBarrier|GetInteractRadius barrier)) (< (Math|Float|Absolute(Float) (- (.z origin) (.z (Transformation|GetActorLocation barrier)))) 300.0))))
      (Variables|Default|SetBarrierHandled true)
      (Class|BPProgressionBarrier|Purchase barrier (Variables|Alpha|RunFlow|GetAlphaWallet))
      (CallFunction|RefreshAlphaDisplay)))
  (return (Variables|Default|GetBarrierHandled)))
''')
k.write(unreal.BlueprintEditorLibrary.find_graph(pc, 'ToggleAlphaShop'), '''
(fn ToggleAlphaShop ()
  (if (CallFunction|TryAlphaBarrierPurchase)
    (return))
  (if (== (Variables|Alpha|RunFlow|GetFlowState) 3)
    (CallFunction|CloseAlphaShop)
    (else
      (CallFunction|OpenAlphaShop))))
''')
k.write(unreal.BlueprintEditorLibrary.find_graph(pc, 'HandleAlphaEnter'), '''
(fn HandleAlphaEnter ()
  (if (or (== (Variables|Alpha|RunFlow|GetFlowState) 0) (== (Variables|Alpha|RunFlow|GetFlowState) 4))
    (CallFunction|ResetProgression)
    (CallFunction|StartAlphaRun)))
''')
k.compile_save(pc)
print('controller ok')

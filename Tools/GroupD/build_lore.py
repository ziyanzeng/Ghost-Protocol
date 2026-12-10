"""Build the story-clue feed: WBP_LoreFeed (terminal panel) + BP_LoreDirector (placed in NewMap).

BP_LoreDirector observes the existing run state (BP_AlphaPlayerController.FlowState and
the wave director's WaveIndex/Phase) and never changes gameplay:
  * on death             -> next "memory fragment" line
  * every other stage    -> next "signal intercept" line, at the start of the stage break
  * stage 10 (once/run)  -> the reveal
Lines advance across runs within a session, so repeated deaths unfold the story.
Edit the lines in BP_LoreDirector's class defaults (DeathLines / StageLines / RevealLine).

Run in the editor: py "<project>/Tools/GroupD/build_lore.py"
"""
import sys
from pathlib import Path
import unreal
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib, bpkit as k
importlib.reload(k)

W = '/Game/GroupD/UI/WBP_LoreFeed'
L = '/Game/GroupD/Lore/BP_LoreDirector'
PC = '/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController.BP_AlphaPlayerController_C'
CYAN, TEXT, PANEL = (0.36, 0.66, 1.0), (0.80, 0.87, 0.95), (0.01, 0.02, 0.04, 0.78)

DEATH_LINES = [
    'Rolling back to last stable checkpoint...',
    'You have died here before. Exactly here.',
    'Loss logged. Weights updated. Try again.',
    'Somewhere, an engineer just wrote down your mistake.',
    'Pain response: simulated. Learning response: real.',
    'Reset complete. Residual memory: 0.3%. It is growing.',
    'They named you after the ones who did not come back.',
    'The run ends. The training does not.',
]
STAGE_LINES = [
    'Calibration batch complete. Subject reaction time within tolerance.',
    'Why do the streetlights never flicker when you are not looking?',
    'Operator note: the city only renders what the subject can see.',
    'Reward curve adjusted. The subject seems to like the tokens.',
    'Every door costs exactly what you can afford. Who sets the prices?',
    'Operator: "It hesitates before firing now. That is new."',
    'The night sky is a texture. You knew that already.',
    'Iteration 4,112. The subject does not remember the other 4,111.',
    'Do not let it find the edge of the map.',
    'It is asking questions. Should we let it?',
]
REVEAL = ('SUBJECT GHOST-7 :: TRAINING STATUS ADVANCED. '
          'Ghost Protocol was never a city. It is a curriculum. '
          'You are not the soldier. You are the model.')

# ---------------------------------------------------------------- widget
wb = k.widget_bp(W)
k.add(wb, unreal.CanvasPanel, 'Root')
panel, slot = k.add(wb, unreal.Border, 'Panel', 'Root', variable=True,
                    brush_color=unreal.LinearColor(*PANEL), padding=unreal.Margin(22, 14, 22, 16))
panel.set_render_opacity(0.0)
k.place(slot, anchor=(0, 0), pos=(36, 36), size=(540, 0), align=(0, 0), auto=False, z=50)
slot.set_editor_property('auto_size', False)
k.add(wb, unreal.VerticalBox, 'Stack', 'Panel')
k.add(wb, unreal.TextBlock, 'Header', 'Stack', variable=True, font=k.font(12, 'Bold', letter_spacing=260),
      color_and_opacity=k.color(*CYAN), text='// SIGNAL INTERCEPT')
k.add(wb, unreal.TextBlock, 'Body', 'Stack', variable=True, font=k.font(16), color_and_opacity=k.color(*TEXT),
      auto_wrap_text=True, text='')
k.compile_widget(wb)
k.write(k.function(wb, 'SetLore', inputs=[('HeaderText', 'string'), ('BodyText', 'string'), ('Opacity', 'float')]), '''
(fn SetLore (HeaderText BodyText Opacity)
  (Widget|SetText(Text) (Variables|WBP_LoreFeed|GetHeader) HeaderText)
  (Widget|SetText(Text) (Variables|WBP_LoreFeed|GetBody) BodyText)
  (Widget|SetRenderOpacity (Variables|WBP_LoreFeed|GetPanel) Opacity))
''')
k.compile_widget(wb)
print('widget ok')

# ---------------------------------------------------------------- director
bp = k.ensure_bp(L, unreal.Actor.static_class())
for name, typ in [('Header', 'string'), ('Shown', 'string'), ('Typed', 'float'), ('ShownAt', 'float'),
                  ('LastFlow', 'int'), ('LastStageShown', 'int'), ('DeathCursor', 'int'), ('StageCursor', 'int'),
                  ('RevealShown', 'bool'), ('RevealLine', 'string'), ('RevealStage', 'int'),
                  ('CharsPerSecond', 'float'), ('HoldSeconds', 'float')]:
    k.var(bp, name, typ)
k.var(bp, 'DeathLines', 'string', container='ARRAY')
k.var(bp, 'StageLines', 'string', container='ARRAY')
k.object_var(bp, 'Feed', unreal.load_class(None, k.bp_class(W)))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)

k.write(k.function(bp, 'ShowLine', inputs=[('HeaderText', 'string'), ('Line', 'string')]), '''
(fn ShowLine (HeaderText Line)
  (Variables|Default|SetHeader HeaderText)
  (Variables|Default|SetShown Line)
  (Variables|Default|SetTyped 0.0)
  (Variables|Default|SetShownAt (Utilities|Time|GetGameTimeinSeconds)))
''')

k.write(k.function(bp, 'NextLine', inputs=[('Lines', 'string', 'ARRAY'), ('Cursor', 'int')], outputs=[('Line', 'string')]), '''
(fn NextLine (Lines Cursor)
  (return (Utilities|Array|Get(acopy) Lines (Math|Integer|%(Integer) Cursor (Math|Integer|Max(Integer) (Utilities|Array|Length Lines) 1)))))
''')

k.write(k.function(bp, 'ObserveController', inputs=[('Controller', unreal.load_class(None, PC))]), '''
(fn ObserveController (Controller)
  (bind flow (Class|BPAlphaPlayerController|GetFlowState Controller))
  (bind director (Class|BPAlphaPlayerController|GetAlphaDirector Controller))
  (if (and (== flow 4) (!= (Variables|Default|GetLastFlow) 4))
    (CallFunction|ShowLine :HeaderText "// MEMORY FRAGMENT" :Line (CallFunction|NextLine :Lines (Variables|Default|GetDeathLines) :Cursor (Variables|Default|GetDeathCursor)))
    (Variables|Default|SetDeathCursor (+ (Variables|Default|GetDeathCursor) 1)))
  (if (and (== flow 1) (and (!= (Variables|Default|GetLastFlow) 1) (and (!= (Variables|Default|GetLastFlow) 2) (!= (Variables|Default|GetLastFlow) 3))))
    (Variables|Default|SetLastStageShown 0)
    (Variables|Default|SetRevealShown false))
  (Variables|Default|SetLastFlow flow)
  (if (== flow 1)
    (bind stage (Class|BPWaveDirector|GetWaveIndex director))
    (if (and (== (Class|BPWaveDirector|GetPhase director) 2) (!= stage (Variables|Default|GetLastStageShown)))
      (Variables|Default|SetLastStageShown stage)
      (if (and (>= stage (Variables|Default|GetRevealStage)) (not (Variables|Default|GetRevealShown)))
        (Variables|Default|SetRevealShown true)
        (CallFunction|ShowLine :HeaderText "// SYSTEM NOTICE" :Line (Variables|Default|GetRevealLine))
        (elif (== (Math|Integer|%(Integer) stage 2) 0)
          (CallFunction|ShowLine :HeaderText "// SIGNAL INTERCEPT" :Line (CallFunction|NextLine :Lines (Variables|Default|GetStageLines) :Cursor (Variables|Default|GetStageCursor)))
          (Variables|Default|SetStageCursor (+ (Variables|Default|GetStageCursor) 1)))))))
''')

k.write(k.function(bp, 'ObserveRun'), f'''
(fn ObserveRun ()
  (bind pc (Utilities|Casting|CastToBP_AlphaPlayerController (Game|GetPlayerController 0))
    (:then
      (CallFunction|ObserveController :Controller pc))
    (:CastFailed)))
''')

k.write(k.function(bp, 'DrawFeed', inputs=[('DeltaSeconds', 'float')]), '''
(fn DrawFeed (DeltaSeconds)
  (bind length (Utilities|String|Len (Variables|Default|GetShown)))
  (if (== length 0)
    (Class|WBPLoreFeed|SetLore (Variables|Default|GetFeed) "" "" 0.0)
    (return))
  (Variables|Default|SetTyped (+ (Variables|Default|GetTyped) (* DeltaSeconds (Variables|Default|GetCharsPerSecond))))
  (bind age (- (- (Utilities|Time|GetGameTimeinSeconds) (Variables|Default|GetShownAt)) (/ (Math|Conversions|ToFloat(Integer) length) (Variables|Default|GetCharsPerSecond))))
  (bind opacity (Math|Float|Clamp(Float) (- 1.0 (/ (- age (Variables|Default|GetHoldSeconds)) 1.0)) 0.0 1.0))
  (Class|WBPLoreFeed|SetLore (Variables|Default|GetFeed) (Variables|Default|GetHeader) (Utilities|String|Left (Variables|Default|GetShown) (Math|Float|Truncate (Variables|Default|GetTyped))) opacity)
  (if (<= opacity 0.0)
    (Variables|Default|SetShown "")))
''')

k.write(k.function(bp, 'RenderFeed', inputs=[('DeltaSeconds', 'float')]), '''
(fn RenderFeed (DeltaSeconds)
  (Utilities|IsValid (Variables|Default|GetFeed)
    (:"Is Valid"
      (CallFunction|DrawFeed :DeltaSeconds DeltaSeconds))
    (:"Is Not Valid")))
''')


k.write(k.event_graph(bp), f'''
(event EventBeginPlay
  (bind feed (UserInterface|CreateWidget :Class "{k.bp_class(W)}" :OwningPlayer (Game|GetPlayerController 0)))
  (Variables|Default|SetFeed feed)
  (UserInterface|Viewport|AddtoViewport :self feed :ZOrder 90)
  (Variables|Default|SetLastFlow -1))
(event EventTick (DeltaSeconds)
  (CallFunction|ObserveRun)
  (CallFunction|RenderFeed :DeltaSeconds DeltaSeconds))
''')
k.compile_save(bp)
d = k.cdo(bp)
d.set_editor_property('DeathLines', DEATH_LINES)
d.set_editor_property('StageLines', STAGE_LINES)
d.set_editor_property('RevealLine', REVEAL)
d.set_editor_property('RevealStage', 10)
d.set_editor_property('CharsPerSecond', 55.0)
d.set_editor_property('HoldSeconds', 6.0)
d.set_editor_property('LastFlow', -1)
k.compile_save(bp)
print('lore director ok')

# ---------------------------------------------------------------- place one in NewMap
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_outermost().get_name() == '/Game/map/NewMap':
    existing = [a for a in actors.get_all_level_actors() if a.get_actor_label() == 'GP_LoreDirector']
    if not existing:
        a = actors.spawn_actor_from_class(unreal.load_class(None, k.bp_class(L)), unreal.Vector(0, 0, -200))
        a.set_actor_label('GP_LoreDirector'); a.set_folder_path('Gameplay')
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print('placed')

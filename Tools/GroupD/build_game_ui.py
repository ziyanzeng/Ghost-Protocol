"""Game-facing UI layer for NewMap: start / pause / death menus, interaction prompt, crosshair.

Style matches the blue "Mission Control / INTERFACE" language of BP_TacticalAwarenessHUD:
Roboto, translucent navy panels, one blue accent, amber for tokens, red for loss.

  * WBP_GameMenu    - full-screen menu with three modes (0 start, 2 pause, 4 run over);
                      buttons call the existing controller flow (HandleAlphaEnter,
                      ToggleAlphaPause, new RestartAlphaRun) or quit.
  * WBP_GameHUD     - crosshair + bottom-centre barrier purchase prompt.
  * BP_GameUI       - placed once in NewMap; creates both widgets, follows FlowState,
                      owns cursor/input mode for menus, hides the legacy "+" crosshair.
  * The minimap of BP_TacticalAwarenessHUD (Zi's locked asset) is switched off at runtime
    through its MinimapEnabled flag; no teammate asset is edited.

Run in the editor: py "<project>/Tools/GroupD/build_game_ui.py"
"""
import sys
from pathlib import Path
import unreal
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib, bpkit as k
importlib.reload(k)

MENU = '/Game/GroupD/UI/WBP_GameMenu'
HUD = '/Game/GroupD/UI/WBP_GameHUD'
GUI = '/Game/GroupD/UI/BP_GameUI'
PC = '/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController'
TAC = '/Game/Alpha/UI/BP_TacticalAwarenessHUD'
BARRIER = '/Game/GroupD/Progression/BP_ProgressionBarrier.BP_ProgressionBarrier_C'
PC_CLASS = unreal.load_class(None, k.bp_class(PC))

BLUE = (0.36, 0.66, 1.0)
WHITE = (0.93, 0.96, 1.0)
DIM = (0.55, 0.64, 0.76)
AMBER = (1.0, 0.74, 0.3)
RED = (1.0, 0.32, 0.34)
NAVY = (0.006, 0.014, 0.03)

# ------------------------------------------------------------------ controller: restart from pause
pc = unreal.load_asset(PC)
k.write(k.function(pc, 'RestartAlphaRun'), '''
(fn RestartAlphaRun ()
  (if (== (Variables|Alpha|RunFlow|GetFlowState) 2)
    (CallFunction|ToggleAlphaPause))
  (CallFunction|EndAlphaRun)
  (CallFunction|HandleAlphaEnter))
''')
k.compile_save(pc)

# ------------------------------------------------------------------ menu widget
wb = k.widget_bp(MENU)
k.add(wb, unreal.CanvasPanel, 'Root')
_, s = k.add(wb, unreal.Image, 'Backdrop', 'Root', brush=k.brush(*NAVY, 0.9))
k.place(s, anchor=(0, 0), anchor_max=(1, 1), pos=(0, 0), size=(0, 0))
_, s = k.add(wb, unreal.Image, 'Vignette', 'Root', brush=k.brush(0.0, 0.0, 0.0, 0.35))
k.place(s, anchor=(0, 0), anchor_max=(0, 1), pos=(0, 0), size=(760, 0))
_, s = k.add(wb, unreal.Image, 'AccentBar', 'Root', variable=True, brush=k.brush(*BLUE, 0.9))
k.place(s, anchor=(0, 0.5), pos=(112, -170), size=(3, 360))

_, s = k.add(wb, unreal.VerticalBox, 'Column', 'Root')
k.place(s, anchor=(0, 0.5), pos=(140, -170), size=(640, 480), align=(0, 0))
k.add(wb, unreal.TextBlock, 'Kicker', 'Column', variable=True, text='// SIMULATION LINK', font=k.font(13, 'Bold', 320),
      color_and_opacity=k.color(*BLUE))
k.add(wb, unreal.TextBlock, 'Title', 'Column', variable=True, text='GHOST PROTOCOL', font=k.font(64, 'Bold', 60),
      color_and_opacity=k.color(*WHITE))
k.add(wb, unreal.TextBlock, 'Subtitle', 'Column', variable=True, text='', font=k.font(17, 'Regular'),
      color_and_opacity=k.color(*DIM), auto_wrap_text=True)
k.add(wb, unreal.TextBlock, 'Stats', 'Column', variable=True, text='', font=k.font(16, 'Bold', 120),
      color_and_opacity=k.color(*AMBER))
k.add(wb, unreal.Spacer, 'Gap', 'Column', size=unreal.Vector2D(1, 30))

BUTTON_STYLE = unreal.ButtonStyle()
BUTTON_STYLE.set_editor_property('normal', k.brush(1, 1, 1, 0.035, outline=(*BLUE, 0.25), radius=2))
BUTTON_STYLE.set_editor_property('hovered', k.brush(*BLUE, 0.22, outline=(*BLUE, 0.9), radius=2))
BUTTON_STYLE.set_editor_property('pressed', k.brush(*BLUE, 0.4, outline=(*BLUE, 1.0), radius=2))
BUTTON_STYLE.set_editor_property('normal_padding', unreal.Margin(22, 12, 22, 12))
BUTTON_STYLE.set_editor_property('pressed_padding', unreal.Margin(22, 13, 22, 11))
for name, label in [('Primary', 'ENTER SIMULATION'), ('Secondary', 'RESTART RUN'), ('Quit', 'QUIT')]:
    k.add(wb, unreal.SizeBox, name + 'Box', 'Column', variable=True, width_override=380.0, height_override=54.0)
    k.add(wb, unreal.Button, name + 'Button', name + 'Box', variable=True, widget_style=BUTTON_STYLE, is_focusable=False)
    k.add(wb, unreal.TextBlock, name + 'Label', name + 'Button', variable=True, text=label, font=k.font(15, 'Bold', 220),
          color_and_opacity=k.color(*WHITE))
    k.add(wb, unreal.Spacer, name + 'Gap', 'Column', size=unreal.Vector2D(1, 10))

panel, s = k.add(wb, unreal.Border, 'ControlsPanel', 'Root', variable=True,
                 brush_color=unreal.LinearColor(0.02, 0.05, 0.1, 0.72), padding=unreal.Margin(26, 20, 26, 22))
k.place(s, anchor=(1, 0.5), pos=(-120, 0), size=(440, 470), align=(1, 0.5))
k.add(wb, unreal.VerticalBox, 'ControlsStack', 'ControlsPanel')
k.add(wb, unreal.TextBlock, 'ControlsHeader', 'ControlsStack', text='INTERFACE  /  CONTROLS', font=k.font(12, 'Bold', 300),
      color_and_opacity=k.color(*BLUE))
k.add(wb, unreal.Spacer, 'ControlsGap', 'ControlsStack', size=unreal.Vector2D(1, 12))
NL = chr(10)
CONTROLS = [('WASD', 'Move'), ('MOUSE', 'Look'), ('SHIFT', 'Sprint'), ('ALT', 'Dash'), ('SPACE', 'Jump'),
            ('LMB', 'Fire'), ('RMB', 'Aim'), ('R', 'Reload'), ('1  2  Q', 'Switch weapon'), ('B', 'Fire mode'),
            ('E', 'Open barrier / supply'), ('HOLD F', 'Next stage'), ('ESC', 'Pause')]
old = k.widgets(wb).get('ControlsBody')
if old:
    k.umg('RemoveWidget', wb, old.get_editor_property('widget'))
k.add(wb, unreal.HorizontalBox, 'ControlsColumns', 'ControlsStack')
k.add(wb, unreal.TextBlock, 'ControlsKeys', 'ControlsColumns', text=NL.join(a for a, b in CONTROLS), font=k.font(14, 'Bold', 80),
      color_and_opacity=k.color(*WHITE), line_height_percentage=1.3, min_desired_width=130.0)
k.add(wb, unreal.TextBlock, 'ControlsActions', 'ControlsColumns', text=NL.join(b for a, b in CONTROLS), font=k.font(14, 'Regular'),
      color_and_opacity=k.color(*DIM), line_height_percentage=1.3)

_, s = k.add(wb, unreal.TextBlock, 'Footer', 'Root', text='GHOST PROTOCOL  //  BUILD ALPHA  //  CS415', font=k.font(11, 'Regular', 260),
             color_and_opacity=k.color(*DIM, 0.6))
k.place(s, anchor=(0, 1), pos=(140, -48), size=(600, 20), align=(0, 1), auto=True)
k.compile_widget(wb)
for name in ['Primary', 'Secondary', 'Quit']:
    if f'OnClicked({name}Button)' not in k.BT.read_graph_dsl(k.event_graph(wb)):
        k.umg('BindToEventProperty', wb, 'OnClicked', name + 'Button', unreal.Button.static_class())
k.var(wb, 'Mode', 'int')
k.compile_widget(wb)

k.write(k.function(wb, 'SetMode', inputs=[('NewMode', 'int'), ('Stats', 'string')]), '''
(fn SetMode (NewMode Stats)
  (Variables|Default|SetMode NewMode)
  (Widget|SetText(Text) (Variables|WBP_GameMenu|GetStats) Stats)
  (if (== NewMode 0)
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetKicker) "// SIMULATION LINK ESTABLISHED")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetTitle) "GHOST PROTOCOL")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetSubtitle) "Mission Control: Soldier, do you read? Link established. Awaiting your ready signal.")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetPrimaryLabel) "ENTER SIMULATION")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetSecondaryBox) "Collapsed")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetControlsPanel) "SelfHitTestInvisible"))
  (if (== NewMode 2)
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetKicker) "// LINK HOLDING")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetTitle) "PAUSED")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetSubtitle) "Mission Control: Holding the link. Standing by for your signal.")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetPrimaryLabel) "RESUME")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetSecondaryBox) "Visible")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetControlsPanel) "SelfHitTestInvisible"))
  (if (== NewMode 4)
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetKicker) "// SIGNAL LOST")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetTitle) "TERMINATED")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetSubtitle) "Mission Control: Soldier? Respond. Attempting to re-establish contact.")
    (Widget|SetText(Text) (Variables|WBP_GameMenu|GetPrimaryLabel) "RE-ESTABLISH LINK")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetSecondaryBox) "Collapsed")
    (Widget|SetVisibility (Variables|WBP_GameMenu|GetControlsPanel) "Collapsed")))
''')

k.write(k.event_graph(wb), f'''
(event OnClicked(PrimaryButton)
  (bind pc (Utilities|Casting|CastToBP_AlphaPlayerController (Widget|GetOwningPlayer))
    (:then
      (if (== (Variables|Default|GetMode) 2)
        (Class|BPAlphaPlayerController|ToggleAlphaPause pc)
        (else
          (Class|BPAlphaPlayerController|HandleAlphaEnter pc))))
    (:CastFailed)))
(event OnClicked(SecondaryButton)
  (bind pc (Utilities|Casting|CastToBP_AlphaPlayerController (Widget|GetOwningPlayer))
    (:then
      (Class|BPAlphaPlayerController|RestartAlphaRun pc))
    (:CastFailed)))
(event OnClicked(QuitButton)
  (Game|QuitGame :SpecificPlayer (Widget|GetOwningPlayer) :QuitPreference "Quit"))
''')
k.compile_widget(wb)
print('menu ok')

# ------------------------------------------------------------------ HUD widget (crosshair + prompt)
hb = k.widget_bp(HUD)
k.add(hb, unreal.CanvasPanel, 'Root', variable=True)
CROSS = (0.92, 0.97, 1.0, 0.92)
for name, pos, size in [('CrossTop', (-1, -15), (2, 9)), ('CrossBottom', (-1, 6), (2, 9)),
                        ('CrossLeft', (-15, -1), (9, 2)), ('CrossRight', (6, -1), (9, 2)), ('CrossDot', (-1, -1), (2, 2))]:
    _, s = k.add(hb, unreal.Image, name, 'Root', brush=k.brush(*CROSS))
    k.place(s, anchor=(0.5, 0.5), pos=pos, size=size)
prompt, s = k.add(hb, unreal.Border, 'Prompt', 'Root', variable=True, background=k.brush(0.01, 0.025, 0.05, 0.78, outline=(*BLUE, 0.55), radius=3),
                  padding=unreal.Margin(24, 10, 24, 12), horizontal_alignment=unreal.HorizontalAlignment.H_ALIGN_CENTER)
k.place(s, anchor=(0.5, 1), pos=(0, -205), size=(0, 0), align=(0.5, 1), auto=True)
k.add(hb, unreal.VerticalBox, 'PromptStack', 'Prompt')
k.add(hb, unreal.TextBlock, 'PromptTitle', 'PromptStack', variable=True, text='OPEN', font=k.font(18, 'Bold', 160),
      color_and_opacity=k.color(*WHITE), justification=unreal.TextJustify.CENTER)
k.add(hb, unreal.TextBlock, 'PromptCost', 'PromptStack', variable=True, text='', font=k.font(14, 'Bold', 160),
      color_and_opacity=k.color(*AMBER), justification=unreal.TextJustify.CENTER)
k.compile_widget(hb)
k.write(k.function(hb, 'SetPrompt', inputs=[('Show', 'bool'), ('Label', 'string'), ('Cost', 'int'), ('Affordable', 'bool')]), '''
(fn SetPrompt (Show Label Cost Affordable)
  (if (not Show)
    (Widget|SetVisibility (Variables|WBP_GameHUD|GetPrompt) "Collapsed")
    (return))
  (Widget|SetVisibility (Variables|WBP_GameHUD|GetPrompt) "SelfHitTestInvisible")
  (Widget|SetText(Text) (Variables|WBP_GameHUD|GetPromptTitle) (Utilities|String|Append "OPEN  " Label))
  (if Affordable
    (Widget|SetText(Text) (Variables|WBP_GameHUD|GetPromptCost) (Utilities|String|Append (Utilities|String|Append "[E]   " (Utilities|String|ToString(Integer) Cost)) " TOKENS"))
    (Widget|SetRenderOpacity (Variables|WBP_GameHUD|GetPromptCost) 1.0)
    (else
      (Widget|SetText(Text) (Variables|WBP_GameHUD|GetPromptCost) (Utilities|String|Append (Utilities|String|Append "NEED " (Utilities|String|ToString(Integer) Cost)) " TOKENS"))
      (Widget|SetRenderOpacity (Variables|WBP_GameHUD|GetPromptCost) 0.55))))
''')
k.write(k.function(hb, 'SetCrosshairVisible', inputs=[('Show', 'bool')]), '''
(fn SetCrosshairVisible (Show)
  (Widget|SetRenderOpacity (Variables|WBP_GameHUD|GetRoot) (select Show 1.0 0.0)))
''')
k.compile_widget(hb)
print('hud ok')

# ------------------------------------------------------------------ BP_GameUI director
bp = k.ensure_bp(GUI, unreal.Actor.static_class())
k.object_var(bp, 'Menu', unreal.load_class(None, k.bp_class(MENU)))
k.object_var(bp, 'Hud', unreal.load_class(None, k.bp_class(HUD)))
k.var(bp, 'LastFlow', 'int')
k.var(bp, 'PromptFound', 'bool')
unreal.BlueprintEditorLibrary.compile_blueprint(bp)

k.write(k.function(bp, 'ApplyFlow', inputs=[('Controller', PC_CLASS), ('Flow', 'int')]), '''
(fn ApplyFlow (Controller Flow)
  (bind menu_state (or (== Flow 0) (or (== Flow 2) (== Flow 4))))
  (if menu_state
    (bind stats (Utilities|String|Append (Utilities|String|Append (Utilities|String|Append (Utilities|String|Append (Utilities|String|Append "SECTOR " (Utilities|String|ToString(Integer) (Class|BPAlphaPlayerController|GetDeathStage Controller))) "    CONFIRMED KILLS ") (Utilities|String|ToString(Integer) (Class|BPAlphaPlayerController|GetDeathKills Controller))) "    TOKENS ") (Utilities|String|ToString(Integer) (Class|BPAlphaPlayerController|GetDeathBalance Controller))))
    (Class|WBPGameMenu|SetMode :self (Variables|Default|GetMenu) :NewMode Flow :Stats (select (== Flow 4) stats ""))
    (Widget|SetVisibility (Variables|Default|GetMenu) "Visible")
    (Input|SetInputModeGameAndUI :PlayerController Controller :InWidgetToFocus (Variables|Default|GetMenu) :InMouseLockMode "DoNotLock" :bHideCursorDuringCapture false)
    (Class|PlayerController|SetShowMouseCursor :self Controller :bShowMouseCursor true)
    (else
      (Widget|SetVisibility (Variables|Default|GetMenu) "Collapsed")
      (if (== Flow 1)
        (Input|SetInputModeGameOnly :PlayerController Controller :bFlushInput true)
        (Class|PlayerController|SetShowMouseCursor :self Controller :bShowMouseCursor false)))))
''')

k.write(k.function(bp, 'UpdatePrompt', inputs=[('Controller', PC_CLASS)]), f'''
(fn UpdatePrompt (Controller)
  (bind player (Class|BPAlphaPlayerController|GetAlphaPlayer Controller))
  (if (!= (Class|BPAlphaPlayerController|GetFlowState Controller) 1)
    (Class|WBPGameHUD|SetPrompt :self (Variables|Default|GetHud) :Show false :Label "" :Cost 0 :Affordable false)
    (return))
  (bind origin (Transformation|GetActorLocation player))
  (Variables|Default|SetPromptFound false)
  (for barrier (Actor|GetAllActorsOfClass "{BARRIER}")
    (if (and (not (Variables|Default|GetPromptFound)) (and (Class|BPProgressionBarrier|GetLocked barrier) (and (< (Math|Vector|Distance2D(Vector) origin (Transformation|GetActorLocation barrier)) (Class|BPProgressionBarrier|GetInteractRadius barrier)) (< (Math|Float|Absolute(Float) (- (.z origin) (.z (Transformation|GetActorLocation barrier)))) 300.0))))
      (Variables|Default|SetPromptFound true)
      (bind cost (Class|BPProgressionBarrier|GetCost barrier))
      (Class|WBPGameHUD|SetPrompt :self (Variables|Default|GetHud) :Show true :Label (Class|BPProgressionBarrier|GetZoneLabel barrier) :Cost cost :Affordable (Class|BPPlayerState|CanAfford :self (Class|BPAlphaPlayerController|GetAlphaWallet Controller) :Cost cost))))
  (if (not (Variables|Default|GetPromptFound))
    (Class|WBPGameHUD|SetPrompt :self (Variables|Default|GetHud) :Show false :Label "" :Cost 0 :Affordable false)))
''')

k.write(k.function(bp, 'HideLegacyCrosshair', inputs=[('Controller', PC_CLASS)]), '''
(fn HideLegacyCrosshair (Controller)
  (Utilities|IsValid (Class|BPAlphaPlayerController|GetAlphaHUD Controller)
    (:"Is Valid"
      (Widget|SetRenderOpacity (Class|WBPGameplayHUD|GetAlphaCrosshair (Class|BPAlphaPlayerController|GetAlphaHUD Controller)) 0.0))
    (:"Is Not Valid")))
''')
k.write(k.function(bp, 'DisableMinimap', inputs=[('Controller', PC_CLASS)]), '''
(fn DisableMinimap (Controller)
  (bind tactical (Utilities|Casting|CastToBP_TacticalAwarenessHUD (HUD|GetHUD :self Controller))
    (:then
      (Class|BPTacticalAwarenessHUD|SetMinimapEnabled :self tactical :MinimapEnabled false))
    (:CastFailed)))
''')
k.write(k.function(bp, 'PromptIfAlive', inputs=[('Controller', PC_CLASS)]), '''
(fn PromptIfAlive (Controller)
  (Utilities|IsValid (Class|BPAlphaPlayerController|GetAlphaPlayer Controller)
    (:"Is Valid"
      (CallFunction|UpdatePrompt :Controller Controller))
    (:"Is Not Valid")))
''')
k.write(k.function(bp, 'Observe'), '''
(fn Observe ()
  (bind pc (Utilities|Casting|CastToBP_AlphaPlayerController (Game|GetPlayerController 0))
    (:then
      (bind flow (Class|BPAlphaPlayerController|GetFlowState pc))
      (if (!= flow (Variables|Default|GetLastFlow))
        (Variables|Default|SetLastFlow flow)
        (CallFunction|ApplyFlow :Controller pc :Flow flow))
      (Class|WBPGameHUD|SetCrosshairVisible :self (Variables|Default|GetHud) :Show (== flow 1))
      (CallFunction|HideLegacyCrosshair :Controller pc)
      (CallFunction|DisableMinimap :Controller pc)
      (CallFunction|PromptIfAlive :Controller pc))
    (:CastFailed)))
''')


k.write(k.event_graph(bp), f'''
(event EventBeginPlay
  (Actor|Tick|SetTickablewhenPaused :self self :bTickableWhenPaused true)
  (bind owner (Game|GetPlayerController 0))
  (bind menu (UserInterface|CreateWidget :Class "{k.bp_class(MENU)}" :OwningPlayer owner))
  (Variables|Default|SetMenu menu)
  (UserInterface|Viewport|AddtoViewport :self menu :ZOrder 80)
  (bind hud (UserInterface|CreateWidget :Class "{k.bp_class(HUD)}" :OwningPlayer owner))
  (Variables|Default|SetHud hud)
  (UserInterface|Viewport|AddtoViewport :self hud :ZOrder 20)
  (Variables|Default|SetLastFlow -1))
(event EventTick (DeltaSeconds)
  (CallFunction|Observe))
''')
k.compile_save(bp)
k.cdo(bp).set_editor_property('LastFlow', -1)
k.compile_save(bp)
print('game ui ok')


# ------------------------------------------------------------------ place in NewMap
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_outermost().get_name() == '/Game/map/NewMap':
    if not [a for a in actors.get_all_level_actors() if a.get_actor_label() == 'GP_GameUI']:
        a = actors.spawn_actor_from_class(unreal.load_class(None, k.bp_class(GUI)), unreal.Vector(0, 0, -300))
        a.set_actor_label('GP_GameUI'); a.set_folder_path('Gameplay')
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print('placed')

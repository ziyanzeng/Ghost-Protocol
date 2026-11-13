"""In-game UMG sensitivity menu, persistence and reload input wiring."""
SETTINGS=BASE+'/UI/WBP_CombatSettings';PREFS=BASE+'/UI/BP_PlayerPreferences'
WIDGET='/Script/UMG.UserWidget';WLIB='/Script/UMG.WidgetBlueprintLibrary';SLIDER='/Script/UMG.Slider';TEXT='/Script/UMG.TextBlock'
FP='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
DEFAULT_MOUSE_SENSITIVITY=0.1

def settings_revision():
    run('create',PREFS,parent='/Script/Engine.SaveGame');run('create',SETTINGS,parent=WIDGET)
    for bp in [CPC,PREFS]:
        for n in ['SensitivityX','SensitivityY']:var(bp,n,default=DEFAULT_MOUSE_SENSITIVITY)
        defaults(bp,SensitivityX=DEFAULT_MOUSE_SENSITIVITY,SensitivityY=DEFAULT_MOUSE_SENSITIVITY)
    for n in ['LastMouseYaw','LastMousePitch']:var(CP,n,default=0)
    var(CP,'DebugCombatTrace','bool','false')
    var(CPC,'SettingsOpen','bool','false');var(CPC,'SettingsSaved','bool','true');var(CPC,'SettingsWidget','object','None',WIDGET)
    for fn in ['LoadPreferences','SavePreferences','ToggleSettings','ResetPreferences']:signature(CPC,fn)
    signature(CPC,'ApplySensitivity',[param('Horizontal'),param('Vertical')])
    signature(CP,'MouseLookScaled',[param('Yaw'),param('Pitch')]);signature(CP,'StopCombatWeapons')
    signature(SETTINGS,'RefreshValues')
    signature(CPC,'OnSettingsOpening',delegate=True)
    g=Graph(CPC,'LoadPreferences')
    def load():
        saved=g.do(GAME,'LoadGameFromSlot',SlotName='GhostProtocolPlayerPreferences',UserIndex=0)
        def use():
            prefs=g.cast(saved,cls(PREFS));g.call('ApplySensitivity',Horizontal=g.get('SensitivityX',prefs,cls(PREFS)),Vertical=g.get('SensitivityY',prefs,cls(PREFS)))
        g.if_(g.valid(saved),use)
    g.if_(g.do(GAME,'DoesSaveGameExist',SlotName='GhostProtocolPlayerPreferences',UserIndex=0),load);g.build()
    g=Graph(CPC,'ApplySensitivity');g.set('SensitivityX',g.pure(MATH,'FClamp',Value=g.inp('Horizontal'),Min=.1,Max=2));g.set('SensitivityY',g.pure(MATH,'FClamp',Value=g.inp('Vertical'),Min=.1,Max=2));g.build()
    g=Graph(CPC,'SavePreferences');saved=g.cast(g.do(GAME,'CreateSaveGameObject',SaveGameClass=cls(PREFS)),cls(PREFS))
    for n in ['SensitivityX','SensitivityY']:g.set(n,g.get(n),saved,cls(PREFS))
    result=g.do(GAME,'SaveGameToSlot',SaveGameObject=saved,SlotName='GhostProtocolPlayerPreferences',UserIndex=0);g.set('SettingsSaved',result);g.build()
    g=Graph(CPC,'ResetPreferences');g.call('ApplySensitivity',Horizontal=DEFAULT_MOUSE_SENSITIVITY,Vertical=DEFAULT_MOUSE_SENSITIVITY);g.call('SavePreferences');g.build()
    g=Graph(CPC,'ToggleSettings')
    def close():
        g.call('SavePreferences');g.if_(g.valid(g.get('SettingsWidget')),lambda:g.do('/Script/UMG.Widget','RemoveFromParent',self=g.get('SettingsWidget')))
        g.set('SettingsOpen',False);g.do(GAME,'SetGamePaused',bPaused=False);g.set('bShowMouseCursor',False,owner=PCAPI);g.do(WLIB,'SetInputMode_GameOnly',PlayerController=g.self,bFlushInput=True)
    def open_():
        pawn=g.pure(CTRL,'K2_GetPawn')
        def abort():
            p=g.cast(pawn,cls(CP));w=g.get('Current Weapon',p,cls(SHOOTER))
            g.if_(g.valid(w),lambda:(g.call('AbortFiring',w,cls(WEAPON)),g.call('ReleaseTrigger',w,cls(WEAPON))))
        g.if_(g.valid(pawn),abort)
        g.notify('OnSettingsOpening')
        widget=g.do(WLIB,'Create',WidgetType=cls(SETTINGS),OwningPlayer=g.self);g.set('SettingsWidget',widget)
        g.do(WIDGET,'AddToViewport',self=widget,ZOrder=100);g.set('SettingsOpen',True);g.do(GAME,'SetGamePaused',bPaused=True);g.set('bShowMouseCursor',True,owner=PCAPI)
        g.do(WLIB,'SetInputMode_GameAndUIEx',PlayerController=g.self,InWidgetToFocus=widget,bHideCursorDuringCapture=False,bFlushInput=True)
    g.if_(g.get('SettingsOpen'),close,open_);g.build()
    # Pause-aware Escape; other controls retain their normal paused behavior.
    g=Graph(CPC);ev=g.node('key',key='Escape',paused=True);g.tail=[ev.out('Pressed')];g.call('ToggleSettings')
    g.key('R');pawn=g.pure(CTRL,'K2_GetPawn')
    def reload():
        p=g.cast(pawn,cls(CP));w=g.get('Current Weapon',p,cls(SHOOTER))
        g.if_(and_(g,not_(g,g.get('CombatEnded',p,cls(CP))),g.valid(w)),lambda:g.call('BeginReload',w,cls(WEAPON)))
    g.if_(g.valid(pawn),reload);g.build(clear=False,remove_guids=[n['id'] for n in event_nodes(CPC) if n['node_class']=='K2Node_InputKey' and n['title'] in ['R','Escape','Esc']])
    prefix_event(CPC,'Event BeginPlay','LoadPreferences')
    g=Graph(CP,'MouseLookScaled');pc=g.cast(g.pure(PAWN,'GetController'),cls(CPC))
    def mouse():
        g.set('LastMouseYaw',mul(g,g.inp('Yaw'),g.get('SensitivityX',pc,cls(CPC))));g.set('LastMousePitch',mul(g,g.inp('Pitch'),g.get('SensitivityY',pc,cls(CPC))))
        text=g.pure(STR,'BuildString_Double',AppendTo=g.pure(STR,'BuildString_Double',AppendTo='',Prefix='Mouse input X=',InDouble=g.get('LastMouseYaw'),Suffix=' Y='),Prefix='',InDouble=g.get('LastMousePitch'),Suffix='')
        g.if_(g.get('DebugCombatTrace'),lambda:g.do(SYS,'PrintString',InString=text,bPrintToScreen=False,bPrintToLog=True))
        g.call('Aim',owner=cls(FP),Yaw=g.get('LastMouseYaw'),Pitch=g.get('LastMousePitch'))
    g.if_(not_(g,g.get('SettingsOpen',pc,cls(CPC))),mouse)
    g.build()
    g=Graph(CP);ev=g.node('input_action',asset='/Game/Input/Actions/IA_MouseLook');g.tail=[ev.out('Triggered')];value=g.pure(MATH,'BreakVector2D',InVec=ev.out('ActionValue'));g.call('MouseLookScaled',Yaw=value.out('X'),Pitch=value.out('Y'));g.build(clear=False,remove_guids=[n['id'] for n in event_nodes(CP) if n['title']=='EnhancedInputAction IA_MouseLook'])
    g=Graph(CP,'StopCombatWeapons');g.each(g.get('Owned Weapons',owner=cls(SHOOTER)),lambda w,i:g.if_(g.valid(w),lambda:g.call('SuspendWeapon',w,cls(WEAPON))));g.build()
    prefix_event(CP,'Event Die','StopCombatWeapons')
    # Native UMG controls: translucent panel, two independent sliders, reset/close.
    widgets=[dict(name='Backdrop',**{'class':'/Script/UMG.Border'},x=0,y=0,w=2400,h=1600,props={'BrushColor':'(R=0.01,G=0.015,B=0.025,A=0.93)','Visibility':'HitTestInvisible'}),dict(name='Title',**{'class':TEXT},x=300,y=130,w=700,h=60,text='SETTINGS — Mouse sensitivity',font=30)]
    for i,(axis,label) in enumerate([('X','Horizontal'),('Y','Vertical')]):
        y=235+i*105
        widgets += [dict(name=axis+'Label',**{'class':TEXT},x=300,y=y,w=620,h=40,text=label,font=23),dict(name=axis+'Slider',**{'class':SLIDER},x=300,y=y+45,w=600,h=35,props={'MinValue':'0.1','MaxValue':'2.0','StepSize':'0.01','Value':str(DEFAULT_MOUSE_SENSITIVITY)})]
    for n,x,label in [('Reset',300,'Restore defaults'),('Close',640,'Save and resume')]:
        widgets += [dict(name=n+'Button',**{'class':'/Script/UMG.Button'},x=x,y=490,w=270,h=55),dict(name=n+'Text',**{'class':TEXT},x=x+12,y=502,w=250,h=40,text=label,font=21,props={'Visibility':'HitTestInvisible'})]
    widgets.append(dict(name='Hint',**{'class':TEXT},x=300,y=575,w=800,h=75,text='Game paused. Settings survive restart.\nEsc resumes; R reloads during combat.',font=18))
    run('widget',SETTINGS,widgets=widgets);defaults(SETTINGS,bIsFocusable=True)
    def controller(g):return g.cast(g.pure(WIDGET,'GetOwningPlayer'),cls(CPC))
    g=Graph(SETTINGS,'RefreshValues');pc=controller(g)
    for axis,label in [('X','Horizontal'),('Y','Vertical')]:
        value=g.get('Sensitivity'+axis,pc,cls(CPC));g.do(SLIDER,'SetValue',self=g.get(axis+'Slider'),InValue=value)
        text=g.pure(STR,'BuildString_Double',AppendTo='',Prefix=label+'  ',InDouble=value,Suffix='x original')
        g.do(TEXT,'SetText',self=g.get(axis+'Label'),InText=text)
    g.build()
    g=Graph(SETTINGS);g.event('Construct',WIDGET)
    # Fill ultrawide and resized viewports; fixed pixel bounds left an uncovered strip.
    backdrop_slot=g.pure('/Script/UMG.WidgetLayoutLibrary','SlotAsCanvasSlot',Widget=g.get('Backdrop'))
    g.do('/Script/UMG.CanvasPanelSlot','SetAnchors',self=backdrop_slot,InAnchors='(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1))')
    g.do('/Script/UMG.CanvasPanelSlot','SetOffsets',self=backdrop_slot,InOffset='(Left=0,Top=0,Right=0,Bottom=0)')
    g.call('RefreshValues')
    for axis in ['X','Y']:
        ev=g.node('bound',component=axis+'Slider',delegate='OnValueChanged');g.tail=[ev.out('then')];pc=controller(g)
        g.call('ApplySensitivity',pc,cls(CPC),Horizontal=ev.out('Value') if axis=='X' else g.get('SensitivityX',pc,cls(CPC)),Vertical=ev.out('Value') if axis=='Y' else g.get('SensitivityY',pc,cls(CPC)))
        text=g.pure(STR,'BuildString_Double',AppendTo='',Prefix=('Horizontal' if axis=='X' else 'Vertical')+'  ',InDouble=ev.out('Value'),Suffix='x original');g.do(TEXT,'SetText',self=g.get(axis+'Label'),InText=text)
        ev=g.node('bound',component=axis+'Slider',delegate='OnMouseCaptureEnd');g.tail=[ev.out('then')];g.call('SavePreferences',controller(g),cls(CPC))
    for name,fn in [('Reset','ResetPreferences'),('Close','ToggleSettings')]:
        ev=g.node('bound',component=name+'Button',delegate='OnClicked');g.tail=[ev.out('then')];g.call(fn,controller(g),cls(CPC))
        if name=='Reset':g.call('RefreshValues')
    g.build()
    for asset in [PREFS,SETTINGS,CPC,CP]:assert unreal.EditorAssetLibrary.save_asset(asset,only_if_is_dirty=False)

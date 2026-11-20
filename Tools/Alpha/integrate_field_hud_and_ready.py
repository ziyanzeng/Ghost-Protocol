"""Port the approved vitals/ammo panels onto the retained team HUD.

Keep the source widget and transaction lifecycle. Alpha breaks allow shopping
anywhere and wait for a fresh 1.2-second F hold; no automatic stage advance.
The six-second warning between batches remains unchanged.
"""
import json, sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,Pin,run,cls,signature,param,ACT,MATH,GAME,STR
H='/Game/GroupC/UI/WBP_GameplayHUD';S='/Game/GroupC/UI/WBP_ShopMenu'
C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController'
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter'
D='/Game/GroupB/Waves/BP_WaveDirector';W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
TEXT='/Script/UMG.TextBlock';WIDGET='/Script/UMG.Widget';CTRL='/Script/Engine.PlayerController'
before={p:run('inspect',p) for p in [H,S,C,D]}
assert 'UpdateAlphaFieldHUD' not in [g['name'] for g in before[H]['graphs']], 'Already migrated.'
def desc(bp,fn):return next(g for g in run('inspect',bp)['graphs'] if g['name']==fn)
def variable(bp,n,t='bool',v='false'):
    run('var',bp,name=n,type=t,default=str(v),category='Alpha | Field HUD and Ready')
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def both(g,a,b):return g.op('BooleanAND',a,b)
def no(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def select(g,flag,a,b):return g.pure(MATH,'SelectString',A=a,B=b,bPickA=flag)
def number(g,n):return g.pure(STR,'Conv_IntToString',InInt=n)
def text(g,name,value):
    if isinstance(value,Pin):value=g.pure('/Script/Engine.KismetTextLibrary','Conv_StringToText',InString=value)
    g.do(TEXT,'SetText',self=g.get(name),InText=value)
def visible(g,name,on):
    g.do(WIDGET,'SetVisibility',self=g.get(name),InVisibility='HitTestInvisible' if on else 'Collapsed')
def scale(g,name,value):g.do(WIDGET,'SetRenderScale',self=g.get(name),Scale=g.pure(MATH,'MakeVector2D',X=value,Y=1))
def save(bp):
    f=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset');f.chmod(f.stat().st_mode|0o200)
    assert u.EditorAssetLibrary.save_asset(bp,False),bp
def hook(bp,fn,method,at_entry=True,before_function=''):
    d=desc(bp,fn)
    if before_function:
        target=next(n for n in d['nodes'] if n.get('function')==before_function)
        edges=[e for e in target['edges'] if e['direction']=='in' and e['pin']=='execute']
        g=Graph(bp,fn);g.tail=[Pin(e['node'],e['other_pin']) for e in edges];g.call(method)
        g.links += [[p.node,p.name,target['id'],'execute'] for p in g.tail]
    else:
        target=next(n for n in d['nodes'] if n['node_class']=='K2Node_FunctionEntry')
        edges=[e for e in target['edges'] if e['direction']=='out' and e['pin']=='then']
        g=Graph(bp,fn);g.tail=[Pin(target['id'],'then')];g.call(method)
        g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in edges]
    g.build(clear=False)

for n,t,v in [('AlphaReadyArmed','bool','false'),('AlphaReadyHolding','bool','false'),('AlphaReadyStartedAt','float',0),('AlphaReadyProgress','float',0),('AlphaReadyHoldSeconds','float',1.2)]:variable(C,n,t,v)
variable(H,'AlphaReadyProgress','float',0)
variable(D,'AlphaRequireReadyConfirmation','bool','true')
for fn in ['CancelAlphaReadyHold','PulseAlphaReady']:signature(C,fn)
signature(H,'UpdateAlphaFieldHUD')

g=Graph(C,'CancelAlphaReadyHold')
for n,v in [('AlphaReadyArmed',False),('AlphaReadyHolding',False),('AlphaReadyProgress',0),('AlphaReadyStartedAt',0)]:g.set(n,v)
g.build()
g=Graph(C,'CanUseAlphaShop');g.set('CanOpenSupply',False)
def shop_allowed():
    d=g.get('AlphaDirector');p=g.get('AlphaPlayer')
    live=both(g,g.get('Running',d,cls(D)),g.op('Greater_DoubleDouble',g.get('Current HP',p,cls(P)),0))
    g.set('CanOpenSupply',both(g,eq(g,g.get('Phase',d,cls(D)),2),live))
valid=both(g,eq(g,g.get('FlowState'),1),both(g,g.valid(g.get('AlphaPlayer')),g.valid(g.get('AlphaDirector'))))
g.if_(valid,shop_allowed);g.ret(Allowed=g.get('CanOpenSupply'));g.build()
g=Graph(C,'HandleAlphaEnter')
g.if_(g.op('BooleanOR',eq(g,g.get('FlowState'),0),eq(g,g.get('FlowState'),4)),lambda:g.call('StartAlphaRun'));g.build()
g=Graph(C,'PulseAlphaReady')
def ready():
    down=g.pure(CTRL,'IsInputKeyDown',Key='F')
    def released():g.set('AlphaReadyArmed',True);g.set('AlphaReadyHolding',False);g.set('AlphaReadyProgress',0)
    def held():
        def advance():
            def begin():g.set('AlphaReadyHolding',True);g.set('AlphaReadyStartedAt',g.now())
            g.if_(no(g,g.get('AlphaReadyHolding')),begin)
            elapsed=g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaReadyStartedAt'))
            pct=g.op('Divide_DoubleDouble',elapsed,g.pure(MATH,'FMax',A=g.get('AlphaReadyHoldSeconds'),B=.1))
            g.set('AlphaReadyProgress',g.pure(MATH,'FClamp',Value=pct,Min=0,Max=1))
            def confirmed():g.call('CancelAlphaReadyHold');g.call('RequestNextStage',g.get('AlphaDirector'),cls(D))
            g.if_(g.op('GreaterEqual_DoubleDouble',g.get('AlphaReadyProgress'),1),confirmed)
        g.if_(g.get('AlphaReadyArmed'),advance)
    g.if_(down,held,released)
g.if_(g.call('CanUseAlphaShop').out('Allowed'),ready,lambda:g.call('CancelAlphaReadyHold'))
g.if_(g.valid(g.get('AlphaHUD')),lambda:g.set('AlphaReadyProgress',g.get('AlphaReadyProgress'),g.get('AlphaHUD'),cls(H)))
g.build()
hook(C,'PulseAlphaFlow','PulseAlphaReady',before_function='RefreshAlphaDisplay')
for fn in ['OpenAlphaShop','CloseAlphaShop','ToggleAlphaPause','StartAlphaRun','EndAlphaRun']:hook(C,fn,'CancelAlphaReadyHold')
# Preserve the existing countdown nodes for explicit historical fixtures, but
# the formal Alpha defaults to player confirmation and never enters them.
d=desc(D,'PulseAlphaStage');getshop=next(n for n in d['nodes'] if n.get('title')=='Get AlphaShopOpen')
e=next(e for e in getshop['edges'] if e['direction']=='out')
notshop=next(n for n in d['nodes'] if n['id']==e['node'])
edge=next(e for e in notshop['edges'] if e['direction']=='out')
g=Graph(D,'PulseAlphaStage');g.tail=[]
allowed=both(g,Pin(notshop['id'],edge['pin']),no(g,g.get('AlphaRequireReadyConfirmation')))
g.links.append([allowed.node,allowed.name,edge['node'],edge['other_pin']]);g.build(clear=False)
g=Graph(D,'RequestNextStage')
allowed=both(g,both(g,g.get('AlphaStages'),g.get('Running')),both(g,eq(g,g.get('Phase'),2),no(g,g.get('AlphaShopOpen'))))
g.if_(allowed,lambda:g.call('StartNextWave'));g.build()

# Copy only the two approved field-layout panels, not the lab HUD/controller.
# Geometry, colors, typography and glyphs come from field_hud.py. Reserve width
# is extended for this game's unbounded reserve count.
WHITE=(.88,.93,.91,1);DIM=(.64,.74,.73,1);GOLD=(1,.61,.20,1);GREEN=(.34,.82,.69,1)
specs=[];style={}
def element(name,kind,anchor,rect,**props):
    full='AlphaField'+name;x,y,w,h=rect
    row=dict(name=full,x=x,y=y,w=w,h=h,**{'class':'/Script/UMG.'+kind},props={'Visibility':'Collapsed'})
    if kind=='TextBlock':row.update(text=props.get('text',''),font=props['size'])
    specs.append(row);style[full]=(anchor,props)
def label(name,a,r,body,size,color=WHITE,align='left',spacing=0):element(name,'TextBlock',a,r,text=body,size=size,color=color,align=align,spacing=spacing)
def rect(name,a,r,color):element(name,'Border',a,r,color=color)
def image(name,a,r,texture):element(name,'Image',a,r,texture=texture)
bl=(0,1);br=(1,1);bc=(.5,1)
image('VitalShade',bl,(34,-112,244,70),'ScrimLeft');rect('VitalAccent',bl,(35,-94,3,43),GREEN)
label('LifeCaption',bl,(52,-102,180,23),'VITALS  /  HP',12,DIM,spacing=115)
label('HitPoints',bl,(50,-84,90,41),'500',27)
rect('HealthBed',bl,(122,-64,113,7),(.15,.22,.23,.8));rect('HealthFill',bl,(122,-64,113,7),GREEN)
for i in range(1,5):rect('HealthTick'+str(i),bl,(122+i*23,-64,2,7),(.026,.048,.052,1))
image('WeaponShade',br,(-332,-146,298,128),'ScrimRight')
for n,t in [('PistolIcon','Sidearm'),('RifleIcon','ServiceRifle')]:image(n,br,(-306,-108,88,31),t)
label('WeaponName',br,(-307,-140,178,30),'SERVICE PISTOL',15,align='right',spacing=90)
label('Loaded',br,(-208,-116,88,68),'18',47,align='right')
label('Slash',br,(-113,-98,20,34),'/',21,DIM,align='center')
label('Reserve',br,(-96,-95,85,34),'180',19,align='left')
label('FireModeLabel',br,(-295,-51,122,23),'SEMI',11,GOLD,spacing=110)
label('ReserveCaption',br,(-119,-139,85,21),'RESERVE',10,DIM,align='right',spacing=75)
label('AmmoStatus',br,(-328,-170,274,27),'',14,GOLD,align='right',spacing=60)
rect('ReloadBed',br,(-222,-148,168,3),(.12,.16,.17,.85));rect('ReloadFill',br,(-222,-148,168,3),GOLD)
rect('ReadyBed',bc,(-150,-142,300,4),(.12,.16,.17,.85));rect('ReadyFill',bc,(-150,-142,300,4),GREEN)
run('widget',H,widgets=specs)
u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game/RelayNine/UI/Art'],True)
bp=u.load_asset(H)
for name,(anchor,props) in style.items():
    obj=u.find_object(bp,'WidgetTree.'+name);assert obj,name
    obj.modify();obj.slot.modify();xy=u.Vector2D(*anchor);obj.slot.set_anchors(u.Anchors(minimum=xy,maximum=xy))
    if isinstance(obj,u.TextBlock):
        font=obj.get_editor_property('font');font.set_editor_property('typeface_font_name','Bold');font.set_editor_property('letter_spacing',props['spacing']);obj.set_font(font)
        obj.set_color_and_opacity(u.SlateColor(specified_color=u.LinearColor(*props['color'])))
        obj.set_shadow_offset(u.Vector2D(1,1));obj.set_shadow_color_and_opacity(u.LinearColor(0,0,0,.8))
        obj.set_editor_property('justification',getattr(u.TextJustify,props['align'].upper()))
    elif isinstance(obj,u.Border):
        obj.set_brush_color(u.LinearColor(*props['color']))
        if name.endswith('Fill'):obj.set_render_transform_pivot(u.Vector2D(0,0))
    else:obj.set_brush_from_texture(u.load_asset('/Game/RelayNine/UI/Art/'+props['texture']),False)
run('compile',H)

g=Graph(H,'UpdateAlphaFieldHUD')
for name in ['WeaponText','ReloadText','ReloadBar','DiagnosticText']:visible(g,name,False)
flow=g.get('AlphaFlowState');p=g.get('AlphaPlayer');d=g.get('Director')
for name in style:visible(g,name,False)
def display():
    for name in style:
        if not any(name.endswith(suffix) for suffix in ['PistolIcon','RifleIcon','ReloadBed','ReloadFill','ReadyBed','ReadyFill']):visible(g,name,True)
    hp=g.get('Current HP',p,cls(P));maxhp=g.get('Max HP',p,cls(P))
    fraction=g.pure(MATH,'FClamp',Value=g.pure(MATH,'SafeDivide',A=hp,B=maxhp),Min=0,Max=1)
    text(g,'AlphaFieldHitPoints',number(g,g.pure(MATH,'FCeil',A=hp)));scale(g,'AlphaFieldHealthFill',fraction)
    def tint(color):g.do('/Script/UMG.Border','SetBrushColor',self=g.get('AlphaFieldHealthFill'),InBrushColor=f'(R={color[0]},G={color[1]},B={color[2]},A=1)')
    g.if_(g.op('Less_DoubleDouble',fraction,.26),lambda:tint((1,.19,.12)),lambda:tint(GREEN))
    gun=g.get('Active Weapon Component',p,cls(P))
    def weapon():
        def wp(name):return g.get(name,gun,cls(W))
        rifle=wp('AlphaRiflePresentation');mag=wp('Magazine Ammo');reserve=wp('Reserve Ammo');reloading=wp('Reloading')
        text(g,'AlphaFieldLoaded',number(g,mag));text(g,'AlphaFieldReserve',number(g,reserve))
        text(g,'AlphaFieldWeaponName',select(g,rifle,'SERVICE RIFLE','SERVICE PISTOL'))
        g.if_(rifle,lambda:visible(g,'AlphaFieldRifleIcon',True),lambda:visible(g,'AlphaFieldPistolIcon',True))
        mode=wp('Fire Mode');text(g,'AlphaFieldFireModeLabel',select(g,eq(g,mode,0),'SEMI',select(g,eq(g,mode,1),'2-RD BURST','AUTO')))
        low=g.op('LessEqual_IntInt',mag,g.pure(MATH,'SelectInt',A=8,B=4,bPickA=rifle))
        hint=select(g,eq(g,reserve,0),select(g,eq(g,mag,0),'OUT OF AMMO','NO RESERVE'),select(g,low,'LOW AMMO  /  R RELOAD',''))
        text(g,'AlphaFieldAmmoStatus',select(g,reloading,'RELOADING',hint))
        def meter():
            visible(g,'AlphaFieldReloadBed',True);visible(g,'AlphaFieldReloadFill',True)
            remaining=g.op('Subtract_DoubleDouble',wp('AlphaReloadEndsAt'),g.now())
            pct=g.op('Subtract_DoubleDouble',1,g.pure(MATH,'SafeDivide',A=remaining,B=wp('AlphaReloadDuration')))
            scale(g,'AlphaFieldReloadFill',g.pure(MATH,'FClamp',Value=pct,Min=0,Max=1))
        g.if_(reloading,meter)
    g.if_(g.valid(gun),weapon)
g.if_(both(g,g.valid(p),both(g,g.op('NotEqual_IntInt',flow,0),g.op('NotEqual_IntInt',flow,2))),display)
g.if_(g.op('BooleanOR',eq(g,flow,0),eq(g,flow,2)),lambda:visible(g,'ControlsText',True),lambda:visible(g,'ControlsText',False))
def break_display():
    text(g,'BreakText','STAGE CLEAR  |  Prepare for the next stage')
    text(g,'PromptText','[E] Shop anywhere  |  Hold [F] to start the next stage')
    visible(g,'PromptText',True);visible(g,'AlphaFieldReadyBed',True);visible(g,'AlphaFieldReadyFill',True)
    scale(g,'AlphaFieldReadyFill',g.get('AlphaReadyProgress'))
g.if_(both(g,eq(g,flow,1),g.get('AlphaCanShop')),break_display)
g.if_(eq(g,flow,3),lambda:text(g,'BreakText','SHOP OPEN  |  E or Esc to close'))
text(g,'ControlsText','WASD Move | Shift Sprint | Alt Dash | Space Jump\nLMB Fire | R Reload | Q Switch | B Fire Mode | E Shop | Hold F Ready | Esc Pause')
g.build()
# Append the panel update before every terminal execution path of the retained
# Alpha weapon updater. No original designer widget or node is removed.
for update_function in ['RefreshAlphaWeapon','RefreshAlphaStatus']:
    terminal_nodes=[]
    for node in desc(H,update_function)['nodes']:
        for pin in node.get('pins',[]):
            if pin['direction']=='out' and pin['type']=='exec' and pin['links']==0:
                terminal_nodes.append((node['id'],pin['name']))
    g=Graph(H,update_function);g.tail=[Pin(n,p) for n,p in terminal_nodes];g.call('UpdateAlphaFieldHUD');g.build(clear=False)
# Update the existing Alpha preview hint after layout; keep its source tree.
hint=desc(S,'ConfigureAlphaPreview')
g=Graph(S,'ConfigureAlphaPreview');g.tail=[]
for node in hint['nodes']:
    for pin in node.get('pins',[]):
        if pin['direction']=='out' and pin['type']=='exec' and pin['links']==0:g.tail.append(Pin(node['id'],pin['name']))
text(g,'HintText','E or Esc to close | Hold F when ready');g.build(clear=False)

replaced={(C,'CanUseAlphaShop'),(C,'HandleAlphaEnter'),(D,'RequestNextStage')}
report={}
for bp,original in before.items():
    after=run('inspect',bp)
    for old in original['graphs']:
        if (bp,old['name']) in replaced:continue
        new=next(g for g in after['graphs'] if g['name']==old['name'])
        assert {n['id'] for n in old['nodes']} <= {n['id'] for n in new['nodes']},(bp,old['name'])
    assert {w['name'] for w in original.get('widgets',[])} <= {w['name'] for w in after.get('widgets',[])}
    report[bp]=run('compile',bp);save(bp)
(ROOT/'Saved/Alpha/field-hud-ready-authoring.json').write_text(json.dumps(dict(source_nodes_retained=True,original_widgets_retained=True,source_layout='FabAssetLab Tools/RelayNine/field_hud.py, vitals and ammo panels only',hold_seconds=1.2,automatic_stage_advance=False,compilation=report,runtime_acceptance='pending'),indent=2))

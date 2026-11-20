"""Adapt the tested Group B/Fab view recoil to the retained component inventory.

Source: Tools/GroupB/revise_recoil.py in FabAssetLab, also byte-identical to
the retained Group B source here. No test pawn, controller or weapon is imported.
"""
import hashlib,json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import Graph,Pin,run,cls,signature,param,ACT,PAWN,SYS,GAME,MATH,ARRAY
from blueprint_patches import prefix,after_node,inspect_graph,preserve,save
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster'
PISTOL='/Game/_Project/Props/Weapons/BP_SKM_Pistol';RIFLE='/Game/_Project/Props/Weapons/BP_KA47_X'
CTRL='/Script/Engine.Controller';ROT='/Script/CoreUObject.Rotator';VEC='/Script/CoreUObject.Vector'
before={a:run('inspect',a) for a in [P,W,PISTOL,RIFLE]}
assert 'ApplyAlphaShotRecoil' not in [g['name'] for g in before[P]['graphs']],'Already migrated.'
profiles={'Pitch':(.65,.85,1.0),'Yaw':(.10,.16,.20),'Delay':(.12,.20,.35),'Recovery':(8,6,3),'Spread':(.10,.15,.20)}
for name,values in profiles.items():
    run('var',W,name='AlphaRecoil'+name+'ByMode',type='float',container='array',default='('+','.join(map(str,values))+')',category='Alpha | Recoil')
run('var',W,name='AlphaRecoilAutomaticRamp',type='bool',default='true',category='Alpha | Recoil')
for name in ['AlphaShotAimDirection','AlphaShotSpreadDirection']:
    run('var',W,name=name,type='struct',subtype=VEC,default='(X=1,Y=0,Z=0)',category='Alpha | Recoil')
run('var',W,name='AlphaSpreadStream',type='struct',subtype='/Script/CoreUObject.RandomStream',default='(InitialSeed=703,Seed=703)',category='Alpha | Recoil')
pistol={'Pitch':(1.2,)*3,'Yaw':(.15,)*3,'Delay':(.18,)*3,'Recovery':(6,)*3,'Spread':(.20,)*3}
for asset,values,ramp in [(PISTOL,pistol,False),(RIFLE,profiles,True)]:
    run('defaults',asset,props={**{'AlphaRecoil'+k+'ByMode':'('+','.join(map(str,v))+')' for k,v in values.items()},'AlphaRecoilAutomaticRamp':str(ramp)})
for name,value in [('AlphaRecoilDebtPitch',0),('AlphaRecoilDebtYaw',0),('AlphaLastRecoilPitch',0),('AlphaLastRecoilYaw',0),('AlphaLastRecoilTime',-100),('AlphaRecoilDelay',.2),('AlphaRecoilRecoveryRate',6),('AlphaPendingYawKick',0),('AlphaRecoveryPitchStep',0),('AlphaRecoveryYawStep',0),('AlphaRecoilMultiplier',1)]:
    run('var',P,name=name,type='float',default=str(value),category='Alpha | Recoil')
run('var',P,name='AlphaShotStreak',type='int',default='0',category='Alpha | Recoil')
for name in ['AlphaManagedView','AlphaCurrentRecoilView']:
    run('var',P,name=name,type='struct',subtype=ROT,default='(Pitch=0,Yaw=0,Roll=0)',category='Alpha | Recoil')
run('var',P,name='AlphaRecoilStream',type='struct',subtype='/Script/CoreUObject.RandomStream',default='(InitialSeed=9851,Seed=9851)',category='Alpha | Recoil')
signature(P,'ResetAlphaRecoil');signature(P,'ApplyAlphaShotRecoil',[param('Weapon','object',cls(W))]);signature(P,'UpdateAlphaRecoil',[param('DeltaSeconds')])
signature(W,'PrepareAlphaShotAim');signature(W,'NotifyAlphaShotRecoil')
def both(g,a,b):return g.op('BooleanAND',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def mul(g,a,b):return g.op('Multiply_DoubleDouble',a,b)
def live(g):return both(g,g.get('AlphaRunActive'),g.op('Greater_DoubleDouble',g.get('Current HP'),0))
def rotation(g,pc):return g.pure(MATH,'NormalizedDeltaRotator',A=g.pure(CTRL,'GetControlRotation',self=pc),B='(Pitch=0,Yaw=0,Roll=0)')
def element(g,w,name):return g.pure(ARRAY,'Array_Get',TargetArray=g.get('AlphaRecoil'+name+'ByMode',w,cls(W)),Index=g.pure(MATH,'Clamp',Value=g.get('Fire Mode',w,cls(W)),Min=0,Max=2)).out('Item')
def finish(g,text):g.node('comment',text=text,x=-400,y=-440,w=2500,h=150);g.build()

g=Graph(P,'ResetAlphaRecoil')
for n in ['AlphaRecoilDebtPitch','AlphaRecoilDebtYaw','AlphaLastRecoilPitch','AlphaLastRecoilYaw','AlphaShotStreak']:g.set(n,0)
g.set('AlphaLastRecoilTime',-100);pc=g.pure(PAWN,'GetController')
g.if_(g.valid(pc),lambda:g.set('AlphaManagedView',rotation(g,pc)))
finish(g,'Reset run-local recoil debt and burst history without altering player aim or mouse sensitivity. Shared player state lets a holstered weapon finish recovery without leaving an orphaned camera offset.')

g=Graph(P,'UpdateAlphaRecoil');pc=g.pure(PAWN,'GetController')
def update():
    g.set('AlphaCurrentRecoilView',rotation(g,pc))
    delta=g.pure(MATH,'BreakRotator',InRot=g.pure(MATH,'NormalizedDeltaRotator',A=g.get('AlphaCurrentRecoilView'),B=g.get('AlphaManagedView')))
    for axis in ['Pitch','Yaw']:
        debt=g.get('AlphaRecoilDebt'+axis);input_=delta.out(axis)
        magnitude=g.pure(MATH,'FMax',A=g.op('Subtract_DoubleDouble',g.pure(MATH,'Abs',A=debt),g.pure(MATH,'Abs',A=input_)),B=0)
        g.if_(g.op('Less_DoubleDouble',mul(g,debt,input_),0),lambda axis=axis,magnitude=magnitude,debt=debt:g.set('AlphaRecoilDebt'+axis,mul(g,magnitude,g.pure(MATH,'SignOfFloat',A=debt))))
    g.set('AlphaManagedView',g.get('AlphaCurrentRecoilView'))
    def recover():
        rate=mul(g,g.pure(MATH,'FMax',A=g.inp('DeltaSeconds'),B=0),g.get('AlphaRecoilRecoveryRate'))
        g.set('AlphaRecoveryPitchStep',g.pure(MATH,'FMin',A=g.get('AlphaRecoilDebtPitch'),B=rate))
        g.set('AlphaRecoveryYawStep',mul(g,g.pure(MATH,'SignOfFloat',A=g.get('AlphaRecoilDebtYaw')),g.pure(MATH,'FMin',A=g.pure(MATH,'Abs',A=g.get('AlphaRecoilDebtYaw')),B=rate)))
        current=g.pure(MATH,'BreakRotator',InRot=g.get('AlphaCurrentRecoilView'))
        g.set('AlphaManagedView',g.pure(MATH,'MakeRotator',Pitch=g.op('Subtract_DoubleDouble',current.out('Pitch'),g.get('AlphaRecoveryPitchStep')),Yaw=g.op('Subtract_DoubleDouble',current.out('Yaw'),g.get('AlphaRecoveryYawStep'))))
        for axis in ['Pitch','Yaw']:g.set('AlphaRecoilDebt'+axis,g.op('Subtract_DoubleDouble',g.get('AlphaRecoilDebt'+axis),g.get('AlphaRecovery'+axis+'Step')))
        g.do(CTRL,'SetControlRotation',self=pc,NewRotation=g.get('AlphaManagedView'))
    g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaLastRecoilTime')),g.get('AlphaRecoilDelay')),recover)
g.if_(both(g,live(g),g.valid(pc)),update)
finish(g,'Tested recovery algorithm: snapshot actual view, subtract manual counter-steering from remaining recoil debt, then recover only unpaid debt after the weapon delay. No overshoot after manual compensation; rate uses game-time DeltaSeconds.')

g=Graph(P,'ApplyAlphaShotRecoil');pc=g.pure(PAWN,'GetController');w=g.inp('Weapon')
def kick():
    g.call('UpdateAlphaRecoil',DeltaSeconds=0)
    g.if_(g.op('GreaterEqual_DoubleDouble',g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaLastRecoilTime')),.35),lambda:g.set('AlphaShotStreak',0))
    g.set('AlphaShotStreak',g.op('Add_IntInt',g.get('AlphaShotStreak'),1));g.set('AlphaLastRecoilTime',g.now())
    g.set('AlphaRecoilDelay',element(g,w,'Delay'));g.set('AlphaRecoilRecoveryRate',element(g,w,'Recovery'))
    ramp=add(g,1,mul(g,g.op('Min',g.op('Subtract_IntInt',g.get('AlphaShotStreak'),1),8),.075))
    ramp=g.pure(MATH,'SelectFloat',A=ramp,B=1,bPickA=both(g,g.get('AlphaRecoilAutomaticRamp',w,cls(W)),g.op('EqualEqual_IntInt',g.get('Fire Mode',w,cls(W)),2)))
    amount=mul(g,mul(g,element(g,w,'Pitch'),ramp),g.get('AlphaRecoilMultiplier'))
    yaw=mul(g,element(g,w,'Yaw'),g.get('AlphaRecoilMultiplier'))
    g.set('AlphaPendingYawKick',g.pure(MATH,'RandomFloatInRangeFromStream',Stream=g.get('AlphaRecoilStream'),Min=mul(g,yaw,-1),Max=yaw))
    current=g.pure(MATH,'BreakRotator',InRot=rotation(g,pc));pitch=g.pure(MATH,'FClamp',Value=add(g,current.out('Pitch'),amount),Min=-89,Max=89)
    g.set('AlphaLastRecoilPitch',g.op('Subtract_DoubleDouble',pitch,current.out('Pitch')));g.set('AlphaLastRecoilYaw',g.get('AlphaPendingYawKick'))
    g.set('AlphaRecoilDebtPitch',add(g,g.get('AlphaRecoilDebtPitch'),g.get('AlphaLastRecoilPitch')));g.set('AlphaRecoilDebtYaw',add(g,g.get('AlphaRecoilDebtYaw'),g.get('AlphaPendingYawKick')))
    g.set('AlphaManagedView',g.pure(MATH,'MakeRotator',Pitch=pitch,Yaw=add(g,current.out('Yaw'),g.get('AlphaPendingYawKick'))))
    g.do(CTRL,'SetControlRotation',self=pc,NewRotation=g.get('AlphaManagedView'))
g.if_(both(g,live(g),both(g,g.valid(w),g.valid(pc))),kick)
finish(g,'One accepted component shot applies the tested real-view recoil after its trace. Vitality scales pitch/yaw only. Source pistol/rifle profiles, automatic streak ramp and mouse-independent SetControlRotation are retained.')

g=Graph(W,'PrepareAlphaShotAim');p=g.cast(g.pure('/Script/Engine.ActorComponent','GetOwner'),cls(P));pc=g.pure(PAWN,'GetController',self=p)
g.set('AlphaShotAimDirection',g.pure(MATH,'GetForwardVector',InRot=g.pure(CTRL,'GetControlRotation',self=pc)))
g.set('AlphaShotSpreadDirection',g.pure(MATH,'RandomUnitVectorInConeInDegreesFromStream',Stream=g.get('AlphaSpreadStream'),ConeDir=g.get('AlphaShotAimDirection'),ConeHalfAngleInDegrees=element(g,g.self,'Spread')))
finish(g,'Cache one angular spread draw per accepted shot before adding recoil. The next shot follows real control rotation. Vitality reduces recoil, not the unchanged source spread cone. The existing damage/ricochet chain receives the same trace hit.')
g=Graph(W,'NotifyAlphaShotRecoil');p=g.cast(g.pure('/Script/Engine.ActorComponent','GetOwner'),cls(P));g.call('ApplyAlphaShotRecoil',p,cls(P),Weapon=g.self);g.build()
prefix(W,'FireFromCamera',lambda g:g.call('PrepareAlphaShotAim'))
graph=inspect_graph(W,'FireFromCamera');forward=next(n for n in graph['nodes'] if n.get('function')=='GetForwardVector')
edges=[e for e in forward['edges'] if e['direction']=='out']
g=Graph(W,'FireFromCamera');direction=g.get('AlphaShotSpreadDirection')
g.links += [[direction.node,direction.name,e['node'],e['other_pin']] for e in edges];g.build(clear=False)
fire=next(n for n in inspect_graph(W,'TryFire')['nodes'] if n.get('function')=='FireFromCamera')
after_node(W,'TryFire',fire,lambda g:g.call('NotifyAlphaShotRecoil'))
prefix(P,'InitializeAlphaRun',lambda g:g.call('ResetAlphaRecoil'))
# Preserve inherited tick behavior and use a single pawn tick for camera recovery.
events=inspect_graph(P,'EventGraph');tick=next((n for n in events['nodes'] if n['title']=='Event Tick'),None)
g=Graph(P)
if tick:
    g.tail=[Pin(tick['id'],'then')];dt=Pin(tick['id'],'DeltaSeconds')
    successors=[e for e in tick['edges'] if e['direction']=='out' and e['pin']=='then']
else:
    event=g.event('ReceiveTick',ACT);dt=event.out('DeltaSeconds');successors=[]
    g.exec(g.bind(g.node('parent',**{'class':before[P]['parent'],'function':'ReceiveTick'}),{'DeltaSeconds':dt}))
g.call('UpdateAlphaRecoil',DeltaSeconds=dt)
g.links += [[p.node,p.name,e['node'],e['other_pin']] for p in g.tail for e in successors];g.build(clear=False)
report=preserve(before)
source=ROOT.parent/'Fab-Samples/FabAssetLab/Tools/GroupB/revise_recoil.py'
(ROOT/'Saved/Alpha/recoil-port-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),retained_source_sha256=hashlib.sha256((ROOT/'Tools/GroupB/revise_recoil.py').read_bytes()).hexdigest(),rifle_profiles=profiles,pistol_profiles=pistol,compilation=report),indent=2))

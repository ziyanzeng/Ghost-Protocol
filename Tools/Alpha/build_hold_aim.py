"""Hold RMB aiming with source weapon/reload/input ownership retained."""
import json,sys
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import inspect_graph,append,prefix,preserve,save
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster';C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController'
SC='/Script/Engine.SceneComponent';CAM='/Script/Engine.CameraComponent';PC='/Script/Engine.PlayerController';COMP='/Script/Engine.ActorComponent'
V='/Script/CoreUObject.Vector';R='/Script/CoreUObject.Rotator'
before={a:run('inspect',a) for a in [P,W]};first='UpdateAlphaAim' not in [g['name'] for g in before[P]['graphs']]
for bp,n,t,v,sub in [(P,'AlphaAimAmount','float',0,''),(P,'AlphaAiming','bool','false',''),(P,'AlphaAimBaseFOV','float',90,''),(P,'AlphaAimCaptured','bool','false',''),(P,'AlphaPistolHipLocation','struct','(X=0,Y=0,Z=0)',V),(P,'AlphaAimView','object','None',SC),(P,'AlphaAimHipPosition','struct','(X=0,Y=0,Z=0)',V),(W,'AlphaAimPoint','struct','(X=0,Y=0,Z=8)',V),(W,'AlphaAimFOV','float',65,'')]:
 run('var',bp,name=n,type=t,default=str(v),subtype=sub,category='Alpha | Hold Aim')
for n in ['AlphaAimHeld','AlphaAimAllowed']:run('var',P,name=n,type='bool',default='false',category='Alpha | Hold Aim')
for n in ['AlphaCameraHipPosition','AlphaAimCameraWorldPosition','AlphaAimViewWorldPosition','AlphaAimWorldOffset']:run('var',P,name=n,type='struct',default='(X=0,Y=0,Z=0)',subtype=V,category='Alpha | Hold Aim')
for n,v in [('AlphaAimInSeconds',.24),('AlphaAimOutSeconds',.16)]:run('var',W,name=n,type='float',default=str(v),category='Alpha | Hold Aim')
for n,v in [('AlphaAimBlendStartedAt',0),('AlphaAimBlendFrom',0),('AlphaAimBlendTarget',0)]:run('var',P,name=n,type='float',default=str(v),category='Alpha | Hold Aim')
for fn in ['CaptureAlphaAim','UpdateAlphaAim','ResetAlphaAim']:signature(P,fn)
def mul(g,a,b):return g.op('Multiply_DoubleDouble',a,b)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def NOT(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def both(g,a,b):return g.op('BooleanAND',a,b)
def setloc(g,obj,loc):g.do(SC,'K2_SetRelativeLocation',self=obj,NewLocation=loc,bSweep=False,bTeleport=True)
g=Graph(P,'CaptureAlphaAim')
if any(x['name']=='StabilizeAlphaViewCamera' for x in before[P]['graphs']):g.call('StabilizeAlphaViewCamera')
def capture():
 g.set('AlphaAimBaseFOV',g.get('FieldOfView',g.get('FirstPersonCamera'),CAM))
 g.set('AlphaPistolHipLocation',g.get('RelativeLocation',g.get('FirstPersonMesh'),SC));g.set('AlphaCameraHipPosition',g.get('RelativeLocation',g.get('FirstPersonCamera'),SC));g.set('AlphaAimCaptured',True)
g.if_(NOT(g,g.get('AlphaAimCaptured')),capture);g.build()
g=Graph(P,'ResetAlphaAim');g.set('AlphaAiming',False);g.set('AlphaAimAmount',0.);g.set('AlphaAimBlendTarget',0.);g.set('AlphaAimBlendFrom',0.);g.set('AlphaAimBlendStartedAt',g.now())
g.if_(g.get('AlphaAimCaptured'),lambda:(g.do(CAM,'SetFieldOfView',self=g.get('FirstPersonCamera'),InFieldOfView=g.get('AlphaAimBaseFOV')),setloc(g,g.get('FirstPersonMesh'),g.get('AlphaPistolHipLocation')),setloc(g,g.get('FirstPersonCamera'),g.get('AlphaCameraHipPosition'))));g.build()
g=Graph(P,'UpdateAlphaAim');g.call('CaptureAlphaAim');gun=g.get('Active Weapon Component');camera=g.get('FirstPersonCamera')
def update():
 pc=g.cast(g.pure(PAWN,'GetController'),cls(C));held=g.pure(PC,'IsInputKeyDown',self=pc,Key='RightMouseButton')
 allowed=both(g,g.get('AlphaRunActive'),both(g,g.op('EqualEqual_IntInt',g.get('FlowState',pc,cls(C)),1),g.op('Greater_DoubleDouble',g.get('Current HP'),0)))
 allowed=both(g,allowed,both(g,NOT(g,g.get('Reloading',gun,cls(W))),NOT(g,g.get('AlphaSprinting'))))
 allowed=both(g,allowed,NOT(g,g.get('SwitchingWeapon')))
 g.set('AlphaAimHeld',held);g.set('AlphaAimAllowed',allowed);g.set('AlphaAiming',both(g,g.get('AlphaAimAllowed'),g.get('AlphaAimHeld')))
 target=g.pure(MATH,'SelectFloat',A=1,B=0,bPickA=g.get('AlphaAiming'))
 duration=g.pure(MATH,'SelectFloat',A=g.get('AlphaAimInSeconds',gun,cls(W)),B=g.get('AlphaAimOutSeconds',gun,cls(W)),bPickA=g.get('AlphaAiming'))
 # Time-based progress is independent of key callbacks or duplicate updates in a frame.
 g.if_(g.op('NotEqual_DoubleDouble',target,g.get('AlphaAimBlendTarget')),lambda:(g.set('AlphaAimBlendFrom',g.get('AlphaAimAmount')),g.set('AlphaAimBlendStartedAt',g.now()),g.set('AlphaAimBlendTarget',target)))
 distance=g.pure(MATH,'Abs',A=g.op('Subtract_DoubleDouble',g.get('AlphaAimBlendTarget'),g.get('AlphaAimBlendFrom')))
 elapsed=g.op('Subtract_DoubleDouble',g.now(),g.get('AlphaAimBlendStartedAt'))
 progress=g.pure(MATH,'FClamp',Value=g.op('Divide_DoubleDouble',elapsed,g.pure(MATH,'FMax',A=g.op('Multiply_DoubleDouble',duration,distance),B=.0001)),Min=0,Max=1)
 g.set('AlphaAimAmount',g.pure(MATH,'Lerp',A=g.get('AlphaAimBlendFrom'),B=g.get('AlphaAimBlendTarget'),Alpha=progress))
 def rifle():
  g.set('AlphaAimView',g.get('AlphaRifleHands'));g.set('AlphaAimHipPosition',g.get('RelativeLocation',g.get('AlphaRifleHands'),SC))
 def pistol():
  g.set('AlphaAimView',g.get('FirstPersonMesh'));g.set('AlphaAimHipPosition',g.get('AlphaPistolHipLocation'));setloc(g,g.get('FirstPersonMesh'),g.get('AlphaPistolHipLocation'));setloc(g,camera,g.get('AlphaCameraHipPosition'))
 g.if_(g.get('AlphaRiflePresentation',gun,cls(W)),rifle,pistol)
 # Align the real mesh sight point to the camera axis. Translation is applied
 # to the complete hands-and-weapon assembly, preserving the grip and recoil.
 in_socket=g.pure(MATH,'TransformLocation',T=g.pure(SC,'GetRelativeTransform',self=gun),Location=g.get('AlphaAimPoint',gun,cls(W)))
 socket=g.pure(SC,'GetSocketTransform',self=g.get('AlphaAimView'),InSocketName=g.pure(SC,'GetAttachSocketName',self=gun),TransformSpace='RTS_Component')
 in_view=g.pure(MATH,'TransformLocation',T=socket,Location=in_socket)
 worldpoint=g.pure(MATH,'TransformLocation',T=g.pure(SC,'K2_GetComponentToWorld',self=g.get('AlphaAimView')),Location=in_view)
 localpoint=g.pure(MATH,'InverseTransformLocation',T=g.pure(SC,'K2_GetComponentToWorld',self=camera),Location=worldpoint)
 xyz=g.pure(MATH,'BreakVector',InVec=localpoint)
 axispoint=g.pure(MATH,'TransformLocation',T=g.pure(SC,'K2_GetComponentToWorld',self=camera),Location=g.pure(MATH,'MakeVector',X=xyz.out('X'),Y=0,Z=0))
 g.set('AlphaAimWorldOffset',g.op('Subtract_VectorVector',axispoint,worldpoint))
 g.set('AlphaAimCameraWorldPosition',g.pure(SC,'K2_GetComponentLocation',self=camera))
 g.set('AlphaAimViewWorldPosition',g.pure(SC,'K2_GetComponentLocation',self=g.get('AlphaAimView')))
 loc=g.op('Add_VectorVector',g.get('AlphaAimViewWorldPosition'),g.pure(MATH,'Multiply_VectorFloat',A=g.get('AlphaAimWorldOffset'),B=g.get('AlphaAimAmount')))
 g.do(SC,'K2_SetWorldLocation',self=g.get('AlphaAimView'),NewLocation=loc,bSweep=False,bTeleport=True)
 # The starter camera is a child of FirstPersonMesh; counter-translate it so
 # only the viewmodel moves. Rifle hands are independently camera-attached.
 g.if_(NOT(g,g.get('AlphaRiflePresentation',gun,cls(W))),lambda:g.do(SC,'K2_SetWorldLocation',self=camera,NewLocation=g.get('AlphaAimCameraWorldPosition'),bSweep=False,bTeleport=True))
 fov=g.pure(MATH,'Lerp',A=g.get('AlphaAimBaseFOV'),B=g.get('AlphaAimFOV',gun,cls(W)),Alpha=g.get('AlphaAimAmount'))
 g.do(CAM,'SetFieldOfView',self=camera,InFieldOfView=fov)
g.if_(g.valid(gun),update,lambda:g.call('ResetAlphaAim'))
g.node('comment',text='Hold Right Mouse Button to aim; release blends out. Reload, sprint, non-combat flow and death reject aiming. View translation never changes camera trace ownership, ammo accounting, fire mode or damage.',x=-400,y=-500,w=2500,h=150);g.build()
if first:
 append(W,'UpdateAlphaPresentation',lambda g:g.if_(g.get('AlphaViewShown'),lambda:g.call('UpdateAlphaAim',g.cast(g.pure(COMP,'GetOwner'),cls(P)),cls(P))))
 prefix(W,'StopAlphaPresentation',lambda g:g.call('ResetAlphaAim',g.cast(g.pure(COMP,'GetOwner'),cls(P)),cls(P)))
 prefix(P,'InitializeAlphaRun',lambda g:g.call('ResetAlphaAim'))
report=preserve(before) if first else {a:run('compile',a) for a in [P,W]}
for a in [P,W]:save(a)
(ROOT/'Saved/Presentation/aim-authoring.json').write_text(json.dumps(report,indent=2))
# Owned-but-stowed components are synchronized every tick. Only the assembly
# which was actually visible may reset the shared camera when it is holstered.
stop=inspect_graph(W,'StopAlphaPresentation')
if not any(n.get('function')=='WasAlphaAimVisible' for n in stop['nodes']):
 signature(W,'WasAlphaAimVisible',[],[param('Visible','bool')])
 g=Graph(W,'WasAlphaAimVisible');g.ret(Visible=g.get('AlphaViewShown'));g.build()
 reset=next(n for n in stop['nodes'] if n.get('function')=='ResetAlphaAim')
 incoming=[e for e in reset['edges'] if e['direction']=='in' and e['pin']=='execute']
 outgoing=[e for e in reset['edges'] if e['direction']=='out' and e['pin']=='then']
 g=Graph(W,'StopAlphaPresentation');g.tail=[Pin(e['node'],e['other_pin']) for e in incoming]
 visible=g.call('WasAlphaAimVisible').out('Visible');branch=g.exec(g.bind(g.node('branch'),{'Condition':visible}))
 g.links.append([branch.node,'then',reset['id'],'execute'])
 g.links.extend([[branch.node,'else',e['node'],e['other_pin']] for e in outgoing]);g.build(clear=False)
 save(W)
# Register RMB with the pawn input stack as well as polling its held state.
# Unbound mouse buttons may be consumed by the viewport before player input.
events=inspect_graph(P,'EventGraph')
if not any(n['node_class']=='K2Node_InputKey' and n['title']=='Right Mouse Button' for n in events['nodes']):
 g=Graph(P,'EventGraph');node=g.key('RightMouseButton');g.call('UpdateAlphaAim');g.tail=[Pin(node.node,'Released')];g.call('UpdateAlphaAim');g.build(clear=False);save(P)
